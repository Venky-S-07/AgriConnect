"""Async Telegram Bot API client using httpx (never logs bot tokens)."""

import logging
from typing import Any, Dict, Optional
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"


class TelegramBotClient:
    """Thin async client for outbound Telegram Bot API calls."""

    def _timeout(self) -> httpx.Timeout:
        return httpx.Timeout(
            connect=settings.HTTP_CONNECT_TIMEOUT_SECONDS,
            read=settings.HTTP_READ_TIMEOUT_SECONDS,
            write=settings.HTTP_READ_TIMEOUT_SECONDS,
            pool=settings.HTTP_CONNECT_TIMEOUT_SECONDS,
        )

    async def _post(self, method: str, payload: Dict[str, Any]) -> bool:
        token = settings.TELEGRAM_BOT_TOKEN.strip()
        if not token:
            logger.warning("Telegram Bot API skipped (%s): bot token not configured.", method)
            return False

        url = f"{TELEGRAM_API_BASE}/bot{token}/{method}"
        try:
            async with httpx.AsyncClient(timeout=self._timeout()) as client:
                resp = await client.post(url, json=payload)
            if resp.status_code >= 400:
                logger.warning("Telegram Bot API %s returned HTTP %s.", method, resp.status_code)
                return False
            return True
        except httpx.TimeoutException:
            logger.warning("Telegram Bot API %s timed out.", method)
            return False
        except httpx.HTTPError as exc:
            logger.warning("Telegram Bot API %s transport error: %s", method, type(exc).__name__)
            return False

    async def send_message(
        self,
        chat_id: int,
        text: str,
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Send a plain text message (with optional inline keyboard) to a private Telegram chat."""
        payload: Dict[str, Any] = {
            "chat_id": chat_id,
            "text": text[:4096],
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        return await self._post("sendMessage", payload)

    async def answer_callback_query(
        self,
        callback_query_id: str,
        text: Optional[str] = None,
    ) -> bool:
        """Acknowledge a Telegram inline button callback query."""
        payload: Dict[str, Any] = {"callback_query_id": callback_query_id}
        if text:
            payload["text"] = text[:200]
        return await self._post("answerCallbackQuery", payload)


telegram_bot_client = TelegramBotClient()
