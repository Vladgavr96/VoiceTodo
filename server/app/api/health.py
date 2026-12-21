"""Liveness route: the process is up and serving requests (docs/operations.md "Наблюдаемость")."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class HealthResponse(BaseModel):
    """Liveness answer; deliberately carries no versions or environment details."""

    status: Literal["ok"]


@router.get(
    "/health",
    operation_id="get_health",
    summary="Check that the API process is alive",
    response_model=HealthResponse,
)
async def get_health() -> HealthResponse:
    return HealthResponse(status="ok")
