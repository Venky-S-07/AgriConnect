"""Core Milestone 5B Telegram Bot Adapter logic."""

from collections import deque
from datetime import datetime, timedelta, timezone
import hashlib
import logging
import secrets
from threading import Lock
from typing import Deque, Dict, Optional, Tuple
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.advisory import get_farm_agromet_advisory
from app.api.market import get_farm_market_prices
from app.api.weather import get_farm_weather
from app.bot.formatter import (
    format_advisory,
    format_farms_list,
    format_market_prices,
    format_status,
    format_weather,
)
from app.bot.messages import normalize_lang, t
from app.clients.open_meteo import OpenMeteoClient
from app.clients.telegram import TelegramBotClient
from app.core.config import settings
from app.knowledge.catalog import get_crop_by_id
from app.models import CropOnFarm, Farm, Farmer, TelegramLink, TelegramLinkToken
from app.schemas.telegram import TelegramUpdate

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def hash_link_token(raw_token: str) -> str:
    """Compute SHA-256 hex digest of a raw link token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_link_token_for_farmer(farmer: Farmer, db: Session) -> Tuple[str, datetime]:
    """Generate a single-use, short-lived link token and persist only its SHA-256 hash."""
    now = _utc_now()
    ttl = max(60, settings.TELEGRAM_LINK_TOKEN_TTL_SECONDS)
    expires_at = now + timedelta(seconds=ttl)

    # Invalidate prior unused tokens for this farmer
    (
        db.query(TelegramLinkToken)
        .filter(TelegramLinkToken.farmer_id == farmer.id, TelegramLinkToken.used_at.is_(None))
        .update({"used_at": now})
    )

    raw_token = secrets.token_urlsafe(24)
    record = TelegramLinkToken(
        farmer_id=farmer.id,
        token_hash=hash_link_token(raw_token),
        expires_at=expires_at,
    )
    db.add(record)
    db.commit()
    return raw_token, expires_at


class UpdateDeduplicator:
    """Bounded in-memory deduplicator for Telegram update_id values."""

    def __init__(self, max_size: int = 2048):
        self._max_size = max_size
        self._seen: Dict[int, float] = {}
        self._order: Deque[int] = deque()
        self._lock = Lock()

    def is_duplicate(self, update_id: int) -> bool:
        with self._lock:
            if update_id in self._seen:
                return True
            self._seen[update_id] = datetime.now(timezone.utc).timestamp()
            self._order.append(update_id)
            while len(self._order) > self._max_size:
                oldest = self._order.popleft()
                self._seen.pop(oldest, None)
            return False

    def reset(self) -> None:
        with self._lock:
            self._seen.clear()
            self._order.clear()


class SlidingWindowRateLimiter:
    """Simple thread-safe sliding-window rate limiter."""

    def __init__(self):
        self._buckets: Dict[str, Deque[float]] = {}
        self._lock = Lock()

    def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        now = datetime.now(timezone.utc).timestamp()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


update_deduplicator = UpdateDeduplicator()
rate_limiter = SlidingWindowRateLimiter()


def _get_owned_farms(farmer_id: int, db: Session) -> list[Farm]:
    return (
        db.query(Farm)
        .filter(Farm.farmer_id == farmer_id)
        .order_by(Farm.id.asc())
        .all()
    )


def _resolve_selected_farm(
    link: TelegramLink,
    farmer: Farmer,
    db: Session,
) -> Tuple[Optional[Farm], list[Farm]]:
    """
    Resolve active farm for a linked farmer with strict server-side ownership check.
    Auto-selects only when the farmer owns exactly one farm.
    """
    farms = _get_owned_farms(farmer.id, db)
    if not farms:
        if link.selected_farm_id is not None:
            link.selected_farm_id = None
            db.commit()
        return None, farms

    if link.selected_farm_id is not None:
        for farm in farms:
            if farm.id == link.selected_farm_id:
                return farm, farms
        link.selected_farm_id = None
        db.commit()

    if len(farms) == 1:
        link.selected_farm_id = farms[0].id
        db.commit()
        return farms[0], farms

    return None, farms


def _active_crop_summary(farm: Farm, lang: str, db: Session) -> Tuple[Optional[str], Optional[str]]:
    active_crop = (
        db.query(CropOnFarm)
        .filter(CropOnFarm.farm_id == farm.id, CropOnFarm.is_active == True)
        .first()
    )
    if not active_crop:
        return None, None
    crop_meta = get_crop_by_id(active_crop.crop_id)
    if crop_meta:
        name = crop_meta.get("name_en" if lang == "en" else "name_kn", active_crop.crop_id)
    else:
        name = active_crop.crop_id
    return name, active_crop.current_stage


async def _handle_start_command(
    arg: Optional[str],
    tg_user_id: int,
    chat_id: int,
    tg_lang_code: Optional[str],
    db: Session,
    bot_client: TelegramBotClient,
) -> None:
    existing_link = (
        db.query(TelegramLink).filter(TelegramLink.telegram_user_id == tg_user_id).first()
    )
    default_lang = "en" if (tg_lang_code or "").startswith("en") else "kn"

    if not arg:
        if existing_link:
            farmer = db.query(Farmer).filter(Farmer.id == existing_link.farmer_id).first()
            if farmer:
                lang = normalize_lang(farmer.preferred_lang)
                await bot_client.send_message(chat_id, t(lang, "welcome_linked", name=farmer.full_name))
                return
        await bot_client.send_message(chat_id, t(default_lang, "welcome_unlinked"))
        return

    # Rate limit token-linking attempts to prevent brute-force guessing
    if not rate_limiter.allow(
        f"link:{tg_user_id}",
        settings.TELEGRAM_LINK_ATTEMPTS_PER_15M,
        900,
    ):
        await bot_client.send_message(chat_id, t(default_lang, "link_rate_limited"))
        return

    token_hash = hash_link_token(arg.strip())
    token_row = (
        db.query(TelegramLinkToken)
        .filter(TelegramLinkToken.token_hash == token_hash)
        .first()
    )
    now = _utc_now()
    if (
        not token_row
        or token_row.used_at is not None
        or _as_utc(token_row.expires_at) <= now
    ):
        await bot_client.send_message(chat_id, t(default_lang, "link_invalid_token"))
        return

    farmer = db.query(Farmer).filter(Farmer.id == token_row.farmer_id).first()
    if not farmer:
        await bot_client.send_message(chat_id, t(default_lang, "link_invalid_token"))
        return

    lang = normalize_lang(farmer.preferred_lang)
    if not farmer.dpdp_consent:
        await bot_client.send_message(chat_id, t(lang, "link_consent_required"))
        return

    # Prevent account takeover: reject if Telegram user is bound to another farmer
    if existing_link and existing_link.farmer_id != farmer.id:
        await bot_client.send_message(chat_id, t(lang, "link_conflict_telegram"))
        return

    # Reject if farmer is already bound to a different Telegram user
    farmer_existing_link = (
        db.query(TelegramLink).filter(TelegramLink.farmer_id == farmer.id).first()
    )
    if farmer_existing_link and farmer_existing_link.telegram_user_id != tg_user_id:
        await bot_client.send_message(chat_id, t(lang, "link_conflict_farmer"))
        return

    # Consume token atomically and create/refresh link
    token_row.used_at = now
    if existing_link:
        existing_link.telegram_chat_id = chat_id
        link = existing_link
    else:
        farms = _get_owned_farms(farmer.id, db)
        initial_farm_id = farms[0].id if len(farms) == 1 else None
        link = TelegramLink(
            farmer_id=farmer.id,
            telegram_user_id=tg_user_id,
            telegram_chat_id=chat_id,
            selected_farm_id=initial_farm_id,
            linked_at=now,
        )
        db.add(link)
    db.commit()

    await bot_client.send_message(chat_id, t(lang, "link_success", name=farmer.full_name))


async def _handle_farm_selection(
    selector: str,
    link: TelegramLink,
    farmer: Farmer,
    chat_id: int,
    db: Session,
    bot_client: TelegramBotClient,
) -> None:
    lang = normalize_lang(farmer.preferred_lang)
    farms = _get_owned_farms(farmer.id, db)
    if not farms:
        await bot_client.send_message(chat_id, t(lang, "no_farms"))
        return

    try:
        num = int(selector.strip())
    except ValueError:
        await bot_client.send_message(chat_id, t(lang, "farm_usage"))
        return

    chosen: Optional[Farm] = None
    if 1 <= num <= len(farms):
        chosen = farms[num - 1]
    else:
        for f in farms:
            if f.id == num:
                chosen = f
                break

    if not chosen:
        await bot_client.send_message(chat_id, t(lang, "farm_not_found"))
        return

    link.selected_farm_id = chosen.id
    db.commit()
    await bot_client.send_message(chat_id, t(lang, "farm_selected", farm_name=chosen.name))


async def handle_telegram_update(
    update: TelegramUpdate,
    db: Session,
    bot_client: TelegramBotClient,
    weather_client: OpenMeteoClient,
) -> None:
    """Process a validated Telegram Update safely in private chat only."""
    # Extract message or callback_query; enforce private chat and non-bot sender
    if update.callback_query:
        cq = update.callback_query
        if cq.from_user.is_bot or not cq.message or cq.message.chat.type != "private":
            return
        tg_user_id = cq.from_user.id
        chat_id = cq.message.chat.id
        tg_lang_code = cq.from_user.language_code
        raw_text = None
        callback_data = cq.data or ""
        callback_id: Optional[str] = cq.id
    elif update.message:
        msg = update.message
        if not msg.from_user or msg.from_user.is_bot or msg.chat.type != "private":
            return
        tg_user_id = msg.from_user.id
        chat_id = msg.chat.id
        tg_lang_code = msg.from_user.language_code
        raw_text = (msg.text or "").strip()
        callback_data = ""
        callback_id = None
    else:
        return

    if not rate_limiter.allow(
        f"cmd:{tg_user_id}",
        settings.TELEGRAM_RATE_LIMIT_PER_MINUTE,
        60,
    ):
        fallback_lang = "en" if (tg_lang_code or "").startswith("en") else "kn"
        if callback_id:
            await bot_client.answer_callback_query(callback_id)
        await bot_client.send_message(chat_id, t(fallback_lang, "rate_limited"))
        return

    # Handle callback buttons
    if callback_data:
        if callback_id:
            await bot_client.answer_callback_query(callback_id)
        link = db.query(TelegramLink).filter(TelegramLink.telegram_user_id == tg_user_id).first()
        if not link:
            lang = "en" if (tg_lang_code or "").startswith("en") else "kn"
            await bot_client.send_message(chat_id, t(lang, "not_linked"))
            return
        farmer = db.query(Farmer).filter(Farmer.id == link.farmer_id).first()
        if not farmer:
            return
        lang = normalize_lang(farmer.preferred_lang)
        if callback_data.startswith("farm:"):
            if not farmer.dpdp_consent:
                await bot_client.send_message(chat_id, t(lang, "consent_withdrawn"))
                return
            farm_id_str = callback_data.split(":", 1)[1]
            try:
                target_id = int(farm_id_str)
            except ValueError:
                await bot_client.send_message(chat_id, t(lang, "farm_not_found"))
                return
            farm = (
                db.query(Farm)
                .filter(Farm.id == target_id, Farm.farmer_id == farmer.id)
                .first()
            )
            if not farm:
                await bot_client.send_message(chat_id, t(lang, "farm_not_found"))
                return
            link.selected_farm_id = farm.id
            db.commit()
            await bot_client.send_message(chat_id, t(lang, "farm_selected", farm_name=farm.name))
        return

    if not raw_text:
        return

    parts = raw_text.split(maxsplit=1)
    cmd = parts[0].split("@", 1)[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd == "/start":
        await _handle_start_command(arg, tg_user_id, chat_id, tg_lang_code, db, bot_client)
        return

    link = db.query(TelegramLink).filter(TelegramLink.telegram_user_id == tg_user_id).first()
    farmer = db.query(Farmer).filter(Farmer.id == link.farmer_id).first() if link else None
    lang = (
        normalize_lang(farmer.preferred_lang)
        if farmer
        else ("en" if (tg_lang_code or "").startswith("en") else "kn")
    )

    if cmd == "/help":
        await bot_client.send_message(chat_id, t(lang, "help"))
        return

    if not link or not farmer:
        await bot_client.send_message(chat_id, t(lang, "not_linked"))
        return

    if cmd == "/unlink":
        db.delete(link)
        db.commit()
        await bot_client.send_message(chat_id, t(lang, "unlink_success"))
        return

    if cmd == "/lang":
        target = arg.lower() if arg else ("en" if lang == "kn" else "kn")
        if target not in ("en", "kn"):
            await bot_client.send_message(chat_id, t(lang, "lang_usage"))
            return
        farmer.preferred_lang = target
        db.commit()
        await bot_client.send_message(chat_id, t(target, "lang_updated"))
        return

    if cmd == "/status":
        selected_farm = None
        crop_name = None
        crop_stage = None
        if farmer.dpdp_consent:
            selected_farm, _ = _resolve_selected_farm(link, farmer, db)
            if selected_farm:
                crop_name, crop_stage = _active_crop_summary(selected_farm, lang, db)
        await bot_client.send_message(
            chat_id,
            format_status(farmer, selected_farm, crop_name, crop_stage),
        )
        return

    # Strict DPDP Consent Guard for all farm/weather/advisory/market commands
    if not farmer.dpdp_consent:
        await bot_client.send_message(chat_id, t(lang, "consent_withdrawn"))
        return

    if cmd == "/farms":
        farms = _get_owned_farms(farmer.id, db)
        if not farms:
            await bot_client.send_message(chat_id, t(lang, "no_farms"))
            return
        selected_farm, _ = _resolve_selected_farm(link, farmer, db)
        text, markup = format_farms_list(
            farms,
            selected_farm.id if selected_farm else link.selected_farm_id,
            lang,
        )
        await bot_client.send_message(chat_id, text, reply_markup=markup)
        return

    if cmd == "/farm":
        if not arg:
            await bot_client.send_message(chat_id, t(lang, "farm_usage"))
            return
        await _handle_farm_selection(arg, link, farmer, chat_id, db, bot_client)
        return

    if cmd in ("/weather", "/advisory", "/prices"):
        farm, farms = _resolve_selected_farm(link, farmer, db)
        if not farms:
            await bot_client.send_message(chat_id, t(lang, "no_farms"))
            return
        if not farm:
            farm_lines = "\n".join(f"{i}. {f.name}" for i, f in enumerate(farms, start=1))
            _, markup = format_farms_list(farms, None, lang)
            await bot_client.send_message(
                chat_id,
                t(lang, "select_farm_prompt", farm_lines=farm_lines),
                reply_markup=markup,
            )
            return

        try:
            if cmd == "/weather":
                weather = await get_farm_weather(
                    farm_id=farm.id,
                    current_farmer=farmer,
                    db=db,
                    weather_client=weather_client,
                )
                await bot_client.send_message(chat_id, format_weather(weather, lang))
            elif cmd == "/advisory":
                advisory = await get_farm_agromet_advisory(
                    farm_id=farm.id,
                    current_farmer=farmer,
                    db=db,
                    weather_client=weather_client,
                )
                await bot_client.send_message(chat_id, format_advisory(advisory, lang))
            else:
                crop_override = arg.lower() if arg else None
                market = await get_farm_market_prices(
                    farm_id=farm.id,
                    crop_id=crop_override,
                    current_farmer=farmer,
                    db=db,
                )
                await bot_client.send_message(chat_id, format_market_prices(market, lang))
        except HTTPException:
            await bot_client.send_message(chat_id, t(lang, "service_error"))
        except Exception as exc:
            logger.warning("Telegram command %s failed for farmer_id=%s: %s", cmd, farmer.id, type(exc).__name__)
            await bot_client.send_message(chat_id, t(lang, "service_error"))
        return

    await bot_client.send_message(chat_id, t(lang, "unknown_command"))
