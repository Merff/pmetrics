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
