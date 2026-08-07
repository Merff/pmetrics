# pmetrics

Небольшое приложение на Python + FastAPI.

## Стек

- Python 3.14, зависимости и venv — через `uv` (`uv add`, `uv run`, `uv sync`), не `pip`/`poetry`.
- FastAPI (`fastapi[standard]`), точка входа `main:app`.
- Запуск для разработки: `uv run fastapi dev main.py`.

## Структура проекта

```
app/
  main.py           # сборка приложения: FastAPI(), include_router, lifespan, middleware
  routers/          # APIRouter по доменам/ресурсам, один модуль на ресурс
  models/           # Pydantic-схемы запросов/ответов, один модуль на ресурс
```

Точка входа — `app.main:app` (см. `[tool.fastapi]` в `pyproject.toml`). Новый ресурс = новый файл в `routers/` + `models/`, подключаемый через `app.include_router(...)` в `app/main.py`.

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
