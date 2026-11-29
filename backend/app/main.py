"""AgriConnect FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.advisory import router as advisory_router
from app.api.market import router as market_router
from app.api.auth import router as auth_router
from app.api.farms import router as farms_router
from app.api.geo import router as geo_router
from app.api.health import router as health_router
from app.api.privacy import router as privacy_router
from app.api.schemes import router as schemes_router
from app.api.telegram import router as telegram_router
from app.api.weather import router as weather_router
from app.core.config import settings
from app.core.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager: validates critical environment settings on startup."""
    # Strict SECRET_KEY validation: fail startup immediately if missing or weak
    if not settings.SECRET_KEY or len(settings.SECRET_KEY.strip()) < 32:
        raise RuntimeError(
            "CRITICAL: SECRET_KEY environment variable is missing, empty, or too short (minimum 32 characters required). "
            "Application cannot start securely. Please configure SECRET_KEY in your local .env file."
        )
    if settings.TELEGRAM_BOT_ENABLED:
        if not settings.TELEGRAM_BOT_TOKEN.strip() or len(settings.TELEGRAM_WEBHOOK_SECRET.strip()) < 32:
            raise RuntimeError(
                "CRITICAL: TELEGRAM_BOT_ENABLED is true, but TELEGRAM_BOT_TOKEN or TELEGRAM_WEBHOOK_SECRET "
                "(minimum 32 characters) is missing."
            )
    # Ensure all registered tables are created in SQLite
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="2.1.2",
    description="AgriConnect API — Multilingual Agricultural Decision Support Platform",
    lifespan=lifespan,
)

# CORS configuration allowing local frontend development origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes under /api/v1
app.include_router(health_router, prefix=settings.API_V1_STR)
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(farms_router, prefix=settings.API_V1_STR)
app.include_router(weather_router, prefix=settings.API_V1_STR)
app.include_router(advisory_router, prefix=settings.API_V1_STR)
app.include_router(market_router, prefix=settings.API_V1_STR)
app.include_router(geo_router, prefix=settings.API_V1_STR)
app.include_router(privacy_router, prefix=settings.API_V1_STR)
app.include_router(schemes_router, prefix=settings.API_V1_STR)
app.include_router(telegram_router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    """Root info endpoint."""
    return {
        "message": "Welcome to AgriConnect API",
        "docs_url": "/docs",
        "health_check": f"{settings.API_V1_STR}/health",
    }
