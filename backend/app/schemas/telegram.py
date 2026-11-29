"""Pydantic v2 schemas for Milestone 5B Telegram Bot Adapter."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class TelegramLinkTokenOut(BaseModel):
    """Response returned once to an authenticated farmer when initiating Telegram linking."""
    deep_link_url: Optional[str] = None
    link_command: str
    expires_in_seconds: int
    expires_at_utc: datetime


class TelegramLinkStatusOut(BaseModel):
    """Non-secret Telegram account link status for the authenticated farmer."""
    linked: bool
    linked_at: Optional[datetime] = None
    selected_farm_id: Optional[int] = None
    selected_farm_name: Optional[str] = None


class TelegramUnlinkOut(BaseModel):
    """Response returned when unlinking Telegram from an AgriConnect account."""
    status: str
    message: str


# --- Telegram Bot API Inbound Update Schemas ---

class TelegramUser(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: int
    is_bot: bool = False
    language_code: Optional[str] = None


class TelegramChat(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: int
    type: str


class TelegramMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    message_id: int
    from_user: Optional[TelegramUser] = Field(default=None, alias="from")
    chat: TelegramChat
    text: Optional[str] = None


class TelegramCallbackQuery(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    from_user: TelegramUser = Field(alias="from")
    message: Optional[TelegramMessage] = None
    data: Optional[str] = None


class TelegramUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    update_id: int
    message: Optional[TelegramMessage] = None
    callback_query: Optional[TelegramCallbackQuery] = None
