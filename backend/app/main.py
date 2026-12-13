"""FastAPI application entrypoint for DPDP Self-Check."""
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import init_db
from app.core.logging import logger
from app.api import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan for startup and shutdown events."""
    logger.info("Starting DPDP Self-Check backend service...")
    await init_db()
    logger.info("Database initialized.")
    yield
    logger.info("Shutting down DPDP Self-Check backend service...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Evidence-driven DPDP compliance self-check tool API.",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Safely logs unhandled exceptions without leaking stack trace to users."""
    logger.error(f"Unhandled error processing {request.method} {request.url.path}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected server error occurred. Please try again later.",
        },
    )


# Register API router
app.include_router(api_router)

# Mount static samples directory for local testing and compliance evaluation
samples_dir = Path(__file__).resolve().parent.parent.parent / "samples"
if samples_dir.exists():
    app.mount("/samples", StaticFiles(directory=str(samples_dir)), name="samples")


@app.get("/", tags=["Root"])
async def root():
    return {
        "name": settings.PROJECT_NAME,
        "version": "1.0.0",
        "health_check": "/api/health",
        "docs": "/docs",
    }
