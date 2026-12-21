"""FastAPI application factory."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health

API_PREFIX = "/v1"

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # The loop class shows whether the Windows selector policy reached the running
    # server (technical design §12); only the class name is logged.
    logger.info("Event loop: %s", type(asyncio.get_running_loop()).__name__)
    yield


def create_app() -> FastAPI:
    """Build the application with every router mounted under the API version prefix."""
    app = FastAPI(title="VoiceTodo API", lifespan=lifespan)
    app.include_router(health.router, prefix=API_PREFIX)
    return app
