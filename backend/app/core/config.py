"""AgriConnect application configuration."""

import os
from pathlib import Path
from typing import List

# Resolve base backend directory (AgriHUB/backend)
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_SQLITE_PATH = BACKEND_DIR / "agriconnect.db"

# Load local .env if present
env_path = BACKEND_DIR / ".env"
if env_path.exists():
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ.setdefault(key.strip(), val.strip())


class Settings:
    PROJECT_NAME: str = "AgriConnect"
    API_V1_STR: str = "/api/v1"
    
    # Always resolve SQLite database to backend/agriconnect.db regardless of launch CWD
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"
    )
    
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]

    # JWT Authentication Settings
    # Mandatory from environment; no insecure default fallback string!
    # Validated during startup lifespan in app/main.py
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Milestone 3 — External Connector & Cache Settings
    DEFAULT_TIMEZONE: str = "Asia/Kolkata"
    OPEN_METEO_BASE_URL: str = os.getenv(
        "OPEN_METEO_BASE_URL", "https://api.open-meteo.com/v1/forecast"
    )
    NOMINATIM_BASE_URL: str = os.getenv(
        "NOMINATIM_BASE_URL", "https://nominatim.openstreetmap.org"
    )
    NOMINATIM_USER_AGENT: str = os.getenv(
        "NOMINATIM_USER_AGENT",
        "AgriConnect/1.3.1 (https://github.com/Venky-S-07/AgriConnect; contact: dev@agriconnect.local)",
    )
    HTTP_CONNECT_TIMEOUT_SECONDS: float = float(
        os.getenv("HTTP_CONNECT_TIMEOUT_SECONDS", "5.0")
    )
    HTTP_READ_TIMEOUT_SECONDS: float = float(
        os.getenv("HTTP_READ_TIMEOUT_SECONDS", "10.0")
    )
    WEATHER_CACHE_TTL_SECONDS: int = int(
        os.getenv("WEATHER_CACHE_TTL_SECONDS", "10800")
    )  # 3 hours fresh TTL
    WEATHER_MAX_STALE_SECONDS: int = int(
        os.getenv("WEATHER_MAX_STALE_SECONDS", "86400")
    )  # 24 hours max stale retention
    GEO_CACHE_TTL_SECONDS: int = int(
        os.getenv("GEO_CACHE_TTL_SECONDS", "86400")
    )  # 24 hours place cache
    NOMINATIM_MIN_INTERVAL_SECONDS: float = float(
        os.getenv("NOMINATIM_MIN_INTERVAL_SECONDS", "1.0")
    )  # Max 1 request per second

    # Milestone 5 — Market Intelligence (Agmarknet via data.gov.in)
    AGMARKNET_API_KEY: str = os.getenv("AGMARKNET_API_KEY", "")
    MARKET_CACHE_TTL_SECONDS: int = int(
        os.getenv("MARKET_CACHE_TTL_SECONDS", "21600")
    )  # 6 hours fresh TTL
    MARKET_MAX_STALE_SECONDS: int = int(
        os.getenv("MARKET_MAX_STALE_SECONDS", "86400")
    )  # 24 hours max stale retention

    # Milestone 5B — Telegram Bot Adapter (disabled by default)
    TELEGRAM_BOT_ENABLED: bool = (
        os.getenv("TELEGRAM_BOT_ENABLED", "false").strip().lower() in ("1", "true", "yes")
    )
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_BOT_USERNAME: str = os.getenv("TELEGRAM_BOT_USERNAME", "")
    TELEGRAM_WEBHOOK_SECRET: str = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
    TELEGRAM_LINK_TOKEN_TTL_SECONDS: int = int(
        os.getenv("TELEGRAM_LINK_TOKEN_TTL_SECONDS", "600")
    )
    TELEGRAM_RATE_LIMIT_PER_MINUTE: int = int(
        os.getenv("TELEGRAM_RATE_LIMIT_PER_MINUTE", "20")
    )
    TELEGRAM_LINK_ATTEMPTS_PER_15M: int = int(
        os.getenv("TELEGRAM_LINK_ATTEMPTS_PER_15M", "5")
    )


settings = Settings()
