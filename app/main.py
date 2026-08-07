from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import engine
from app.routers import items, metric_counters, root


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

app.include_router(root.router)
app.include_router(items.router)
app.include_router(metric_counters.router)
