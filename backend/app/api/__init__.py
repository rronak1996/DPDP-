"""API routers package."""
from fastapi import APIRouter
from app.api.health import router as health_router
from app.api.scans import router as scans_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router, tags=["Health"])
api_router.include_router(scans_router, prefix="/scans", tags=["Scans"])
api_router.include_router(scans_router, prefix="/scan", tags=["Scans"], include_in_schema=False)
