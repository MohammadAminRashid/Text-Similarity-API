import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import config
from app.api.posts import router
from app.db.connection import initialize


@asynccontextmanager
async def lifespan(app: FastAPI):
    dsn = os.environ[config.DB_URL_ENV]
    initialize(dsn)
    app.state.dsn = dsn
    yield


app = FastAPI(title=config.APP_TITLE, lifespan=lifespan)
app.include_router(router)