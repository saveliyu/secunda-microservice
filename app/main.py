import structlog
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import setup_logging
from app.middleware.logging import log_middleware

setup_logging()


from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, status, Depends
from app.api import routers
from app.api.dependencies import verify_api_key
from app.broker.broker import rabbit_broker
from app.db.session import db_helper

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("FastAPI started")
    await rabbit_broker.start()

    yield

    await db_helper.dispose()
    await rabbit_broker.stop()
    logger.info("FastAPI closed")


app = FastAPI(dependencies=[Depends(verify_api_key)], lifespan=lifespan)
app.add_middleware(BaseHTTPMiddleware, dispatch=log_middleware)
app.include_router(routers.router)
