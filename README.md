# pmetrics

A small FastAPI service for collecting and querying time-bucketed client metric counters.

Clients POST minute-level counters (requests, landing views, etc.) keyed by timestamp, client UUID and pool ID;
values are upserted (summed on conflict) into Postgres.

The API also exposes a `GET /metric_counters/` endpoint that aggregates
stored counters into named charts grouped into minute/hour/day/week buckets depending on the requested time range.

## Stack

- **Python 3.14**, dependencies and virtualenv managed with [`uv`](https://docs.astral.sh/uv/)
- **FastAPI** (`fastapi[standard]`) — entry point `app.main:app`
- **SQLAlchemy 2.0** (async, `asyncpg`) for the ORM, with separate **Pydantic** schemas for
  request/response models
- **Alembic** for database migrations
- **PostgreSQL** as the database
- **pytest** + `httpx.AsyncClient` for tests
- **ruff** for linting/formatting, **mypy** for type checking

## Project layout

```
app/
  main.py           # FastAPI app assembly: routers, lifespan
  config.py         # Settings (pydantic-settings), reads .env
  db.py             # async engine, async_sessionmaker, Base, get_session dependency
  routers/          # APIRouter per resource
  models/           # SQLAlchemy ORM models
  schemas/          # Pydantic request/response schemas
alembic/            # database migrations
tests/              # pytest test suite
```

## Setup

1. Install [`uv`](https://docs.astral.sh/uv/getting-started/installation/) if you don't have it.
2. Install dependencies:

   ```bash
   uv sync
   ```

3. Have a local PostgreSQL instance running, and create the database(s) you'll use.
4. Copy the env file examples and fill in your connection strings:

   ```bash
   cp .env.example .env
   cp .env.test.example .env.test
   ```

   `.env` — `DATABASE_URL` used by the app itself.
   `.env.test` — `DATABASE_URL_TEST` used by the test suite.

5. Apply database migrations:

   ```bash
   uv run alembic upgrade head
   ```

## Running the dev server

```bash
uv run fastapi dev app/main.py
```

The API will be available at `http://127.0.0.1:8000`, with interactive docs at
`http://127.0.0.1:8000/docs`.

## Tests

Requires `DATABASE_URL_TEST` in `.env.test` pointing at a reachable Postgres database (tables are
created/dropped automatically per test).

```bash
uv run pytest
```

## Linting, formatting and type checking

```bash
uv run ruff check .      # lint
uv run ruff format .     # format
uv run mypy .            # type check
```

## Migrations

Migrations live in `alembic/`. To create a new migration after changing the ORM models:

```bash
uv run alembic revision --autogenerate -m "description"
uv run alembic upgrade head
```
