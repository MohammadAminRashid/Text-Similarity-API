import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import config
from app.api.analyses import router as analyses_router
from app.api.posts import router as posts_router
from app.db.connection import initialize
from app.services.analysis import recover_analyses


@asynccontextmanager
async def lifespan(app: FastAPI):
    dsn = os.environ[config.DB_URL_ENV]
    initialize(dsn)
    recover_analyses(dsn)
    app.state.dsn = dsn
    yield


app = FastAPI(title=config.APP_TITLE, lifespan=lifespan)
app.include_router(posts_router)
app.include_router(analyses_router)