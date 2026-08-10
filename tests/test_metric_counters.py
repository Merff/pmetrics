import datetime
import uuid

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.metric_counter import MetricCounter

CLIENT_UUID = "11111111-1111-1111-1111-111111111111"
TS = 1700000000


async def test_insert_counters_creates_row(client: AsyncClient, session: AsyncSession) -> None:
    payload = {
        str(TS): {
            CLIENT_UUID: {
                "1": {"requests": 5, "landing": 2},
            },
        },
    }

    response = await client.post("/metric_counters/", json=payload)

    assert response.status_code == 200
    assert response.json() == {"inserted": 1}

    result = await session.execute(select(MetricCounter))
    row = result.scalar_one()
    assert row.client_uuid == uuid.UUID(CLIENT_UUID)
    assert row.pool_id == 1
    assert row.minute_ts == datetime.datetime.fromtimestamp(TS)
    assert row.requests == 5
    assert row.landing == 2
    assert row.api_register_total == 0


async def test_insert_counters_creates_row_per_client_and_pool(
    client: AsyncClient, session: AsyncSession
) -> None:
    other_client_uuid = "22222222-2222-2222-2222-222222222222"
    payload = {
        str(TS): {
            CLIENT_UUID: {
                "1": {"requests": 1},
                "2": {"requests": 2},
            },
            other_client_uuid: {
                "1": {"requests": 3},
            },
        },
    }

    response = await client.post("/metric_counters/", json=payload)

    assert response.status_code == 200
    assert response.json() == {"inserted": 3}

    result = await session.execute(select(MetricCounter))
    rows = {(str(row.client_uuid), row.pool_id): row.requests for row in result.scalars()}
    assert rows == {
        (CLIENT_UUID, 1): 1,
        (CLIENT_UUID, 2): 2,
        (other_client_uuid, 1): 3,
    }


async def test_insert_counters_increments_existing_row(
    client: AsyncClient, session: AsyncSession
) -> None:
    payload = {str(TS): {CLIENT_UUID: {"1": {"requests": 5, "landing": 2}}}}
    await client.post("/metric_counters/", json=payload)

    second_payload = {str(TS): {CLIENT_UUID: {"1": {"requests": 10, "api_register_scam": 1}}}}
    response = await client.post("/metric_counters/", json=second_payload)

    assert response.status_code == 200
    assert response.json() == {"inserted": 1}

    result = await session.execute(select(MetricCounter))
    row = result.scalar_one()
    assert row.requests == 15
    assert row.landing == 2
    assert row.api_register_scam == 1


async def test_insert_counters_empty_payload(client: AsyncClient, session: AsyncSession) -> None:
    response = await client.post("/metric_counters/", json={})

    assert response.status_code == 200
    assert response.json() == {"inserted": 0}

    result = await session.execute(select(MetricCounter))
    assert result.scalars().all() == []


def _minute_floor(ts: int) -> datetime.datetime:
    return datetime.datetime.fromtimestamp(ts).replace(second=0, microsecond=0)


async def test_show_counters_requires_client_uuid(client: AsyncClient) -> None:
    response = await client.get("/metric_counters/", params={"chart_title": "landing_shown"})

    assert response.status_code == 400


async def test_show_counters_rejects_unknown_chart_title(client: AsyncClient) -> None:
    response = await client.get(
        "/metric_counters/",
        params={"client_uuid": CLIENT_UUID, "chart_title": "not_a_real_chart"},
    )

    assert response.status_code == 404


async def test_show_counters_aggregates_by_minute(client: AsyncClient) -> None:
    payload = {
        str(TS): {CLIENT_UUID: {"1": {"landing": 3}}},
        str(TS + 60): {CLIENT_UUID: {"1": {"landing": 5}}},
    }
    await client.post("/metric_counters/", json=payload)

    time_from = datetime.datetime.fromtimestamp(TS)
    time_to = datetime.datetime.fromtimestamp(TS + 60)

    response = await client.get(
        "/metric_counters/",
        params={
            "client_uuid": CLIENT_UUID,
            "chart_title": "landing_shown",
            "time_from": time_from.isoformat(),
            "time_to": time_to.isoformat(),
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["group_by"] == "minute"
    assert body["data"] == [
        {"time_period": _minute_floor(TS).isoformat(), "count": 3},
        {"time_period": _minute_floor(TS + 60).isoformat(), "count": 5},
    ]


async def test_show_counters_scopes_by_client_uuid(client: AsyncClient) -> None:
    other_client_uuid = "22222222-2222-2222-2222-222222222222"
    payload = {
        str(TS): {
            CLIENT_UUID: {"1": {"landing": 3}},
            other_client_uuid: {"1": {"landing": 100}},
        },
    }
    await client.post("/metric_counters/", json=payload)

    time_from = time_to = datetime.datetime.fromtimestamp(TS)

    response = await client.get(
        "/metric_counters/",
        params={
            "client_uuid": CLIENT_UUID,
            "chart_title": "landing_shown",
            "time_from": time_from.isoformat(),
            "time_to": time_to.isoformat(),
        },
    )

    assert response.status_code == 200
    assert response.json()["data"] == [{"time_period": _minute_floor(TS).isoformat(), "count": 3}]


async def test_show_counters_computes_register_returns(client: AsyncClient) -> None:
    payload = {
        str(TS): {
            CLIENT_UUID: {
                "1": {
                    "api_register_total": 10,
                    "api_register_captcha_requested": 2,
                    "api_register_scam": 1,
                    "api_register_landing_token_expire": 1,
                },
            },
        },
    }
    await client.post("/metric_counters/", json=payload)

    time_from = time_to = datetime.datetime.fromtimestamp(TS)

    response = await client.get(
        "/metric_counters/",
        params={
            "client_uuid": CLIENT_UUID,
            "chart_title": "register_returns",
            "time_from": time_from.isoformat(),
            "time_to": time_to.isoformat(),
        },
    )

    assert response.status_code == 200
    assert response.json()["data"] == [{"time_period": _minute_floor(TS).isoformat(), "count": 6}]


async def test_show_counters_groups_by_hour_for_wider_range(client: AsyncClient) -> None:
    payload = {
        str(TS): {CLIENT_UUID: {"1": {"landing": 1}}},
        str(TS + 3 * 3600): {CLIENT_UUID: {"1": {"landing": 2}}},
    }
    await client.post("/metric_counters/", json=payload)

    time_from = datetime.datetime.fromtimestamp(TS)
    time_to = datetime.datetime.fromtimestamp(TS + 3 * 3600)

    response = await client.get(
        "/metric_counters/",
        params={
            "client_uuid": CLIENT_UUID,
            "chart_title": "landing_shown",
            "time_from": time_from.isoformat(),
            "time_to": time_to.isoformat(),
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["group_by"] == "hour"
    assert [point["count"] for point in body["data"]] == [1, 2]


async def test_show_counters_defaults_to_last_hour(client: AsyncClient) -> None:
    now = datetime.datetime.now().replace(second=0, microsecond=0)
    payload = {str(int(now.timestamp())): {CLIENT_UUID: {"1": {"landing": 4}}}}
    await client.post("/metric_counters/", json=payload)

    response = await client.get(
        "/metric_counters/",
        params={"client_uuid": CLIENT_UUID, "chart_title": "landing_shown"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["group_by"] == "minute"
    assert body["data"] == [{"time_period": now.isoformat(), "count": 4}]
