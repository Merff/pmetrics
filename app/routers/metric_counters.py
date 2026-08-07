import datetime
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models.metric_counter import MetricCounter
from app.schemas.metric_counter import MetricCountersInserted, MetricCountersPayload

router = APIRouter(prefix="/metric_counters", tags=["metric_counters"])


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
