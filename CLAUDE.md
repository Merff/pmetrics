# pmetrics

Небольшое приложение на Python + FastAPI.

## Стек

- Python 3.14, зависимости и venv — через `uv` (`uv add`, `uv run`, `uv sync`), не `pip`/`poetry`.
- FastAPI (`fastapi[standard]`), точка входа `app.main:app`.
- SQLAlchemy 2.0 (async, `asyncpg`) + отдельные Pydantic-схемы (не SQLModel) — см. ниже.
- Запуск для разработки: `uv run fastapi dev app/main.py`.
- Локальная БД — Postgres, поднят локально (не в докере). Строка подключения — в `.env` (см. `.env.example`), не в коде.

## Структура проекта

```
app/
  main.py           # сборка приложения: FastAPI(), include_router, lifespan, middleware
  config.py         # Settings (pydantic-settings), читает .env
  db.py             # async engine, async_sessionmaker, Base, get_session-зависимость
  routers/          # APIRouter по доменам/ресурсам, один модуль на ресурс
  models/           # SQLAlchemy ORM-модели (DeclarativeBase), один модуль на ресурс/таблицу
  schemas/          # Pydantic-схемы запросов/ответов, один модуль на ресурс
```

Точка входа — `app.main:app` (см. `[tool.fastapi]` в `pyproject.toml`). Новый ресурс = ORM-модель в `models/` + Pydantic-схемы в `schemas/` + роутер в `routers/`, подключаемый через `app.include_router(...)` в `app/main.py`. Пример полного цикла — `models/item.py` + `schemas/item.py` + `routers/items.py`.

## Работа с БД

- ORM-модели (`models/`) и Pydantic-схемы (`schemas/`) — разные классы, не смешивать. У схем ответа `model_config = ConfigDict(from_attributes=True)`, чтобы строить их прямо из ORM-объектов.
- Сессия — только через `Depends(get_session)` из `app/db.py`, не создавать сессии вручную внутри функций.
- Таблицы создаются в `lifespan` через `Base.metadata.create_all` — годится, пока схема простая и без миграций. Если понадобятся миграции с историей изменений — переходить на Alembic, отдельным шагом, не раньше, чем понадобится.
- Секреты/строка подключения — только в `.env` (в `.gitignore`), в `Settings` — не хардкодить.

## Идиомы FastAPI, которых нужно придерживаться

- Path-операции — `async def`, если внутри есть I/O (запросы к БД, HTTP, файлы). Чисто синхронную CPU-логику можно оставлять `def` — FastAPI сам уводит её в threadpool.
- Схемы запросов/ответов — только через Pydantic (`BaseModel`), не голые `dict`. У каждой path-операции указывать `response_model` (или явную return-аннотацию, которую FastAPI использует как response model).
- Внедрение зависимостей — через `Depends(...)`, а не через глобальные объекты/импорты состояния внутри функций (БД-сессии, текущий пользователь, конфиг и т.д.).
- Ошибки — через `HTTPException` (или кастомные exception handlers), не через возврат словарей вида `{"error": ...}` с 200 OK.
- Конфигурация — через `pydantic-settings` (`BaseSettings`), не через `os.environ` россыпью по коду.
- Долгоживущие ресурсы (пул соединений к БД и т.п.) — через `lifespan`-контекстменеджер приложения, а не `@app.on_event`.
- Везде — полные тайпхинты (это уже требование самого FastAPI/Pydantic для валидации и документации).

## Тесты

- `pytest` + `httpx.AsyncClient(transport=ASGITransport(app=app))` (или `TestClient` для синхронных случаев).

## Общие принципы (см. системный промпт)

- Минимум абстракций: пока приложение маленькое, не создавать слои (repository/service/DI-контейнеры), которые не нужны прямо сейчас.
- Не добавлять код "про запас" и заглушки под гипотетическое будущее.
