"""Milestone 5B Telegram Bot API & Webhook Router."""

import hmac
import logging
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.api.weather import get_weather_client
from app.bot.adapter import (
    create_link_token_for_farmer,
    handle_telegram_update,
    update_deduplicator,
)
from app.clients.open_meteo import OpenMeteoClient
from app.clients.telegram import TelegramBotClient, telegram_bot_client
from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_farmer, require_active_consent
from app.models import Farm, Farmer, TelegramLink, TelegramLinkToken
from app.schemas.telegram import (
    TelegramLinkStatusOut,
    TelegramLinkTokenOut,
    TelegramUnlinkOut,
    TelegramUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/telegram", tags=["Telegram Bot"])


def get_telegram_bot_client() -> TelegramBotClient:
    """Dependency provider for TelegramBotClient."""
    return telegram_bot_client


@router.post("/link-token", response_model=TelegramLinkTokenOut)
def create_telegram_link_token(
    current_farmer: Farmer = Depends(require_active_consent),
    db: Session = Depends(get_db),
) -> TelegramLinkTokenOut:
    """
    Generate a single-use, short-lived Telegram link token for the authenticated farmer.
    Requires active DPDP consent. Only the SHA-256 hash is stored in the database.
    """
    raw_token, expires_at = create_link_token_for_farmer(current_farmer, db)
    bot_username = settings.TELEGRAM_BOT_USERNAME.strip().lstrip("@")
    deep_link_url = f"https://t.me/{bot_username}?start={raw_token}" if bot_username else None
    ttl = max(60, settings.TELEGRAM_LINK_TOKEN_TTL_SECONDS)

    return TelegramLinkTokenOut(
        deep_link_url=deep_link_url,
        link_command=f"/start {raw_token}",
        expires_in_seconds=ttl,
        expires_at_utc=expires_at,
    )


@router.get("/status", response_model=TelegramLinkStatusOut)
def get_telegram_link_status(
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db),
) -> TelegramLinkStatusOut:
    """Return non-secret Telegram link status for the authenticated farmer."""
    link = db.query(TelegramLink).filter(TelegramLink.farmer_id == current_farmer.id).first()
    if not link:
        return TelegramLinkStatusOut(linked=False)

    farm_name: Optional[str] = None
    if link.selected_farm_id is not None:
        farm = (
            db.query(Farm)
            .filter(Farm.id == link.selected_farm_id, Farm.farmer_id == current_farmer.id)
            .first()
        )
        if farm:
            farm_name = farm.name

    return TelegramLinkStatusOut(
        linked=True,
        linked_at=link.linked_at,
        selected_farm_id=link.selected_farm_id,
        selected_farm_name=farm_name,
    )


@router.delete("/link", response_model=TelegramUnlinkOut)
def revoke_telegram_link(
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db),
) -> TelegramUnlinkOut:
    """Revoke any active Telegram link and invalidate unused link tokens."""
    (
        db.query(TelegramLink)
        .filter(TelegramLink.farmer_id == current_farmer.id)
        .delete(synchronize_session=False)
    )
    (
        db.query(TelegramLinkToken)
        .filter(TelegramLinkToken.farmer_id == current_farmer.id)
        .delete(synchronize_session=False)
    )
    db.commit()
    return TelegramUnlinkOut(
        status="success",
        message="Telegram link revoked.",
    )


@router.post("/webhook")
async def telegram_webhook(
    update: TelegramUpdate,
    x_telegram_bot_api_secret_token: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
    bot_client: TelegramBotClient = Depends(get_telegram_bot_client),
    weather_client: OpenMeteoClient = Depends(get_weather_client),
):
    """
    Receive Telegram Bot API updates via webhook.
    Enforces constant-time secret verification, private chat only, update deduplication, and rate limiting.
    """
    if not settings.TELEGRAM_BOT_ENABLED or not settings.TELEGRAM_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Telegram webhook is disabled or not configured.",
        )

    provided = x_telegram_bot_api_secret_token or ""
    if not hmac.compare_digest(provided, settings.TELEGRAM_WEBHOOK_SECRET):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook secret token.",
        )

    if update_deduplicator.is_duplicate(update.update_id):
        return {"ok": True}

    await handle_telegram_update(
        update=update,
        db=db,
        bot_client=bot_client,
        weather_client=weather_client,
    )
    return {"ok": True}
