"""Health check endpoint."""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class HealthResponse(BaseModel):
    status: str = "ok"


@router.get("/health", response_model=HealthResponse)
async def check_health() -> HealthResponse:
    """Liveness check returning basic service operational status."""
    return HealthResponse(status="ok")
