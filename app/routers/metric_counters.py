import datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from app.db import get_session
from app.models.metric_counter import MetricCounter
from app.schemas.metric_counter import (
    MetricCountersDataPoint,
    MetricCountersInserted,
    MetricCountersMeta,
    MetricCountersPayload,
    MetricCountersShow,
)

router = APIRouter(prefix="/metric_counters", tags=["metric_counters"])

_LANDING_NO_RETURN = (
    func.sum(MetricCounter.landing)
    - func.sum(MetricCounter.api_register_total)
    + func.sum(MetricCounter.api_register_captcha_requested)
    + func.sum(MetricCounter.api_register_scam)
    + func.sum(MetricCounter.api_register_landing_token_expire)
)
_CAPTCHA_ABANDONED = (
    func.sum(MetricCounter.api_register_captcha_requested)
    - func.sum(MetricCounter.api_register_token_allow_with_captcha)
    - func.sum(MetricCounter.api_register_token_block_captcha)
)

CHART_AGGREGATES: dict[str, ColumnElement[int]] = {
    "landing_shown": func.sum(MetricCounter.landing),
    "register_attempts": func.sum(MetricCounter.api_register_total),
    "register_returns": (
        func.sum(MetricCounter.api_register_total)
        - func.sum(MetricCounter.api_register_captcha_requested)
        - func.sum(MetricCounter.api_register_scam)
        - func.sum(MetricCounter.api_register_landing_token_expire)
    ),
    "landing_no_return": _LANDING_NO_RETURN,
    "captcha_abandoned": _CAPTCHA_ABANDONED,
    "simple_bot_estimate": _LANDING_NO_RETURN + _CAPTCHA_ABANDONED,
    "direct_api_abuse": (
        func.sum(MetricCounter.api_register_scam) + func.sum(MetricCounter.api_analyze_scam)
    ),
    "browser_signals_block": (
        func.sum(MetricCounter.api_register_token_block_signals)
        + func.sum(MetricCounter.api_analyze_block_token_signals)
        + func.sum(MetricCounter.api_analyze_block_token_behavior)
    ),
}


def _group_by_period(time_from: datetime.datetime, time_to: datetime.datetime) -> str:
    diff_in_hours = (time_to - time_from).total_seconds() / 3600

    if diff_in_hours <= 1:
        return "minute"
    if diff_in_hours <= 48:
        return "hour"
    if diff_in_hours <= 1440:
        return "day"
    return "week"


@router.post("/", response_model=MetricCountersInserted)
async def insert_counters(
    payload: MetricCountersPayload, session: AsyncSession = Depends(get_session)
) -> MetricCountersInserted:
    records = [
        {
            "client_uuid": uuid.UUID(client_uuid),
            "pool_id": int(pool_id),
            "minute_ts": datetime.datetime.fromtimestamp(int(ts)),
            **metrics,
        }
        for ts, clients in payload.items()
        for client_uuid, pools in clients.items()
        for pool_id, metrics in pools.items()
    ]

    if records:
        metric_columns = {
            key
            for record in records
            for key in record
            if key not in ("client_uuid", "pool_id", "minute_ts")
        }
        stmt = insert(MetricCounter).values(records)
        stmt = stmt.on_conflict_do_update(
            index_elements=["client_uuid", "pool_id", "minute_ts"],
            set_={
                column: getattr(MetricCounter, column) + getattr(stmt.excluded, column)
                for column in metric_columns
            },
        )
        await session.execute(stmt)
        await session.commit()

    return MetricCountersInserted(inserted=len(records))


@router.get("/", response_model=MetricCountersShow)
async def show_counters(
    chart_title: str | None = Query(default=None),
    client_uuid: uuid.UUID | None = Query(default=None),
    time_from: datetime.datetime | None = Query(default=None),
    time_to: datetime.datetime | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> MetricCountersShow:
    if client_uuid is None:
        raise HTTPException(status_code=400, detail="client_uuid blank")

    aggregate = CHART_AGGREGATES.get(chart_title or "")
    if aggregate is None:
        raise HTTPException(status_code=404, detail=f"unknown chart_title: {chart_title}")

    current_time = datetime.datetime.now().replace(second=0, microsecond=0)
    time_from = time_from or current_time - datetime.timedelta(hours=1)
    time_to = time_to or current_time
    group_by = _group_by_period(time_from, time_to)

    time_period = func.date_trunc(group_by, MetricCounter.minute_ts).label("time_period")
    stmt = (
        select(time_period, aggregate.label("count"))
        .where(MetricCounter.client_uuid == client_uuid)
        .where(MetricCounter.minute_ts.between(time_from, time_to))
        .group_by(time_period)
        .order_by(time_period)
    )
    result = await session.execute(stmt)
    data = [MetricCountersDataPoint(time_period=row.time_period, count=row.count) for row in result]

    return MetricCountersShow(
        meta=MetricCountersMeta(group_by=group_by, time_from=time_from, time_to=time_to),
        data=data,
    )
