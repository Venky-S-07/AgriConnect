"""Unit and integration tests for Milestone 5B Telegram Bot Adapter."""

from datetime import date, datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.telegram import get_telegram_bot_client
from app.api.weather import get_weather_client
from app.bot.adapter import hash_link_token, rate_limiter, update_deduplicator
from app.bot.messages import BOT_MESSAGES
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import create_access_token
from app.main import app
from app.models import CropOnFarm, Farm, Farmer, TelegramLink, TelegramLinkToken
from app.schemas.geo import GeoReverseResponse
from app.schemas.weather import (
    CurrentWeather,
    DailyForecastItem,
    ForecastContainer,
    ManualAssessmentItem,
    WeatherProvenance,
    WeatherResponse,
)

WEBHOOK_SECRET = "test_telegram_webhook_secret_32_characters_minimum"


class FakeBotClient:
    """In-memory mock for TelegramBotClient — never calls api.telegram.org."""

    def __init__(self):
        self.sent_messages = []
        self.callback_answers = []

    async def send_message(self, chat_id: int, text: str, reply_markup=None) -> bool:
        self.sent_messages.append({"chat_id": chat_id, "text": text, "reply_markup": reply_markup})
        return True

    async def answer_callback_query(self, callback_query_id: str, text=None) -> bool:
        self.callback_answers.append({"id": callback_query_id, "text": text})
        return True


def _make_weather_response(farm_id: int, farm_name: str, source: str = "live") -> WeatherResponse:
    now = datetime.now(timezone.utc)
    if source == "unavailable":
        return WeatherResponse(
            farm_id=farm_id,
            farm_name=farm_name,
            latitude=12.9716,
            longitude=77.5946,
            provenance=WeatherProvenance(
                data_source="unavailable",
                fetched_at_utc=now,
                is_stale=True,
                warning_code="ALL_TIERS_UNAVAILABLE",
            ),
            current=None,
            forecast=None,
            manual_assessment=ManualAssessmentItem(
                steps=["Observe local wind before spraying.", "Check local rain gauge."]
            ),
        )
    return WeatherResponse(
        farm_id=farm_id,
        farm_name=farm_name,
        latitude=12.9716,
        longitude=77.5946,
        provenance=WeatherProvenance(
            data_source=source,
            fetched_at_utc=now,
            is_stale=(source == "stale_cache"),
        ),
        current=CurrentWeather(
            temperature_c=29.5,
            relative_humidity_pct=62.0,
            precipitation_mm=0.0,
            wind_speed_kmh=8.0,
        ),
        forecast=ForecastContainer(
            daily=[
                DailyForecastItem(
                    date=date.today().isoformat(),
                    temp_max_c=31.0,
                    temp_min_c=20.0,
                    precipitation_sum_mm=1.0,
                    precipitation_probability_pct=20.0,
                    forecast_horizon_days=1,
                    forecast_period="short_range",
                )
            ]
        ),
    )


def _tg_message_update(
    update_id: int,
    user_id: int,
    text: str,
    chat_id: int = None,
    chat_type: str = "private",
    is_bot: bool = False,
    lang: str = "en",
):
    return {
        "update_id": update_id,
        "message": {
            "message_id": update_id,
            "from": {"id": user_id, "is_bot": is_bot, "language_code": lang},
            "chat": {"id": chat_id if chat_id is not None else user_id, "type": chat_type},
            "text": text,
        },
    }


@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def bot_env(monkeypatch, db_session: Session):
    update_deduplicator.reset()
    rate_limiter.reset()

    fake_bot = FakeBotClient()
    fake_weather = MagicMock()
    fake_weather.get_weather = AsyncMock(
        side_effect=lambda **kw: _make_weather_response(kw["farm_id"], kw["farm_name"], "live")
    )

    monkeypatch.setattr(settings, "TELEGRAM_BOT_ENABLED", True)
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "000000:TEST_BOT_TOKEN_NEVER_CALLED")
    monkeypatch.setattr(settings, "TELEGRAM_BOT_USERNAME", "AgriConnectTestBot")
    monkeypatch.setattr(settings, "TELEGRAM_WEBHOOK_SECRET", WEBHOOK_SECRET)

    app.dependency_overrides[get_telegram_bot_client] = lambda: fake_bot
    app.dependency_overrides[get_weather_client] = lambda: fake_weather

    # Clean up prior test farmers
    for phone in ("9700000001", "9700000002", "9700000003"):
        existing = db_session.query(Farmer).filter(Farmer.phone_number == phone).first()
        if existing:
            db_session.delete(existing)
    db_session.commit()

    f1 = Farmer(
        phone_number="9700000001",
        full_name="Farmer Kavitha",
        preferred_lang="en",
        dpdp_consent=True,
        dpdp_consent_purpose="Advisory",
        dpdp_policy_version="v1.0-dev",
    )
    f2 = Farmer(
        phone_number="9700000002",
        full_name="Farmer Ramesh",
        preferred_lang="kn",
        dpdp_consent=True,
        dpdp_consent_purpose="Advisory",
        dpdp_policy_version="v1.0-dev",
    )
    db_session.add_all([f1, f2])
    db_session.commit()
    db_session.refresh(f1)
    db_session.refresh(f2)

    farm1 = Farm(
        farmer_id=f1.id,
        name="North Plot",
        latitude=12.9716,
        longitude=77.5946,
        area_acres=2.5,
        water_source="Borewell",
        water_availability="Adequate",
        irrigation_type="Drip",
        soil_type="Red Soil",
    )
    farm2 = Farm(
        farmer_id=f2.id,
        name="Ramesh Plot",
        latitude=12.5218,
        longitude=76.8951,
        area_acres=3.0,
        water_source="Canal",
        water_availability="Adequate",
        irrigation_type="Furrow",
        soil_type="Black Soil",
    )
    db_session.add_all([farm1, farm2])
    db_session.commit()
    db_session.refresh(farm1)
    db_session.refresh(farm2)

    db_session.add(
        CropOnFarm(
            farm_id=farm1.id,
            crop_id="tomato",
            sowing_date=date.today() - timedelta(days=20),
            current_stage="VEGETATIVE",
            is_active=True,
        )
    )
    db_session.commit()

    yield {
        "client": TestClient(app),
        "db": db_session,
        "bot": fake_bot,
        "weather": fake_weather,
        "f1": f1,
        "f2": f2,
        "farm1": farm1,
        "farm2": farm2,
        "headers": {"X-Telegram-Bot-Api-Secret-Token": WEBHOOK_SECRET},
    }

    app.dependency_overrides.clear()
    for phone in ("9700000001", "9700000002", "9700000003"):
        existing = db_session.query(Farmer).filter(Farmer.phone_number == phone).first()
        if existing:
            db_session.delete(existing)
    db_session.commit()


def test_bot_messages_en_kn_key_parity():
    en_keys = set(BOT_MESSAGES["en"].keys())
    kn_keys = set(BOT_MESSAGES["kn"].keys())
    assert en_keys == kn_keys
    assert len(en_keys) >= 20


def test_webhook_authentication_and_private_chat_only(bot_env):
    client: TestClient = bot_env["client"]
    bot: FakeBotClient = bot_env["bot"]

    # Missing or wrong secret -> 401
    r1 = client.post("/api/v1/telegram/webhook", json=_tg_message_update(1, 5001, "/help"))
    assert r1.status_code == 401

    r2 = client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(2, 5001, "/help"),
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong_secret"},
    )
    assert r2.status_code == 401

    # Group chat ignored without sending message
    r3 = client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(3, 5001, "/help", chat_type="group"),
        headers=bot_env["headers"],
    )
    assert r3.status_code == 200
    assert len(bot.sent_messages) == 0

    # Bot-generated message ignored without sending message
    r4 = client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(4, 5002, "/help", is_bot=True),
        headers=bot_env["headers"],
    )
    assert r4.status_code == 200
    assert len(bot.sent_messages) == 0


def test_unlinked_and_invalid_linking_attempts(bot_env):
    client: TestClient = bot_env["client"]
    bot: FakeBotClient = bot_env["bot"]
    db: Session = bot_env["db"]
    f1: Farmer = bot_env["f1"]

    # Unlinked user calling /weather receives link instructions
    r = client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(10, 6001, "/weather"),
        headers=bot_env["headers"],
    )
    assert r.status_code == 200
    assert "not linked" in bot.sent_messages[-1]["text"].lower()

    # Phone number alone cannot link
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(11, 6001, "/start 9700000001"),
        headers=bot_env["headers"],
    )
    assert "invalid" in bot.sent_messages[-1]["text"].lower()
    assert db.query(TelegramLink).filter(TelegramLink.telegram_user_id == 6001).first() is None

    # Expired token fails
    raw_expired = "expired_token_sample"
    db.add(
        TelegramLinkToken(
            farmer_id=f1.id,
            token_hash=hash_link_token(raw_expired),
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        )
    )
    db.commit()
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(12, 6001, f"/start {raw_expired}"),
        headers=bot_env["headers"],
    )
    assert "invalid" in bot.sent_messages[-1]["text"].lower()


def test_secure_linking_hash_single_use_and_unlink(bot_env):
    client: TestClient = bot_env["client"]
    bot: FakeBotClient = bot_env["bot"]
    db: Session = bot_env["db"]
    f1: Farmer = bot_env["f1"]
    f2: Farmer = bot_env["f2"]

    jwt1 = create_access_token(f1.id)
    auth1 = {"Authorization": f"Bearer {jwt1}"}

    # Generate link token as authenticated farmer
    res = client.post("/api/v1/telegram/link-token", headers=auth1)
    assert res.status_code == 200
    body = res.json()
    raw_token = body["link_command"].split(" ", 1)[1]
    assert body["deep_link_url"].endswith(raw_token)

    # DB stores only SHA-256 hash, never plaintext
    token_row = db.query(TelegramLinkToken).filter(TelegramLinkToken.farmer_id == f1.id).first()
    assert token_row is not None
    assert token_row.token_hash != raw_token
    assert token_row.token_hash == hash_link_token(raw_token)

    # Link via /start <token>
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(20, 7001, f"/start {raw_token}"),
        headers=bot_env["headers"],
    )
    assert "linked successfully" in bot.sent_messages[-1]["text"].lower()

    # Status API reflects linked state without exposing secrets
    status_res = client.get("/api/v1/telegram/status", headers=auth1)
    assert status_res.status_code == 200
    assert status_res.json()["linked"] is True
    assert "token" not in str(status_res.json()).lower()

    # Single-use replay by another Telegram user fails
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(21, 7002, f"/start {raw_token}"),
        headers=bot_env["headers"],
    )
    assert "invalid" in bot.sent_messages[-1]["text"].lower()

    # Account takeover attempt: f2 token sent from already-linked tg_user 7001 is rejected
    jwt2 = create_access_token(f2.id)
    res2 = client.post("/api/v1/telegram/link-token", headers={"Authorization": f"Bearer {jwt2}"})
    tok2 = res2.json()["link_command"].split(" ", 1)[1]
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(22, 7001, f"/start {tok2}"),
        headers=bot_env["headers"],
    )
    assert "/unlink" in bot.sent_messages[-1]["text"].lower()

    # Failed linking must NOT consume f2's valid token; legitimate tg_user 7003 can still use it
    tok2_row = db.query(TelegramLinkToken).filter(TelegramLinkToken.token_hash == hash_link_token(tok2)).first()
    assert tok2_row is not None and tok2_row.used_at is None
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(220, 7003, f"/start {tok2}"),
        headers=bot_env["headers"],
    )
    db.refresh(tok2_row)
    assert tok2_row.used_at is not None
    assert db.query(TelegramLink).filter(TelegramLink.telegram_user_id == 7003, TelegramLink.farmer_id == f2.id).first() is not None

    # Unlink via /unlink
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(23, 7001, "/unlink"),
        headers=bot_env["headers"],
    )
    assert "unlinked" in bot.sent_messages[-1]["text"].lower()
    assert db.query(TelegramLink).filter(TelegramLink.telegram_user_id == 7001).first() is None


def test_dpdp_consent_withdrawal_blocks_commands_and_upstream_calls(bot_env):
    client: TestClient = bot_env["client"]
    bot: FakeBotClient = bot_env["bot"]
    db: Session = bot_env["db"]
    f1: Farmer = bot_env["f1"]

    jwt1 = create_access_token(f1.id)
    auth1 = {"Authorization": f"Bearer {jwt1}"}
    tok = client.post("/api/v1/telegram/link-token", headers=auth1).json()["link_command"].split(" ", 1)[1]
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(30, 7101, f"/start {tok}"),
        headers=bot_env["headers"],
    )

    # Withdraw consent via existing API
    c_res = client.patch("/api/v1/auth/consent", json={"dpdp_consent": False}, headers=auth1)
    assert c_res.status_code == 200

    # Linking new token blocked while consent withdrawn
    lt_res = client.post("/api/v1/telegram/link-token", headers=auth1)
    assert lt_res.status_code == 403

    # /status, /weather, /advisory, /prices, /farms all blocked without calling upstream clients
    bot_env["weather"].get_weather.reset_mock()
    with patch("app.api.market.nominatim_client.reverse_geocode", new_callable=AsyncMock) as mock_geo, patch(
        "app.api.market.fetch_mandi_prices", new_callable=AsyncMock
    ) as mock_mkt:
        client.post(
            "/api/v1/telegram/webhook",
            json=_tg_message_update(309, 7101, "/status"),
            headers=bot_env["headers"],
        )
        status_text = bot.sent_messages[-1]["text"]
        assert "withdrawn" in status_text.lower()
        assert "North Plot" not in status_text
        assert "tomato" not in status_text.lower()

        for idx, cmd in enumerate(("/weather", "/advisory", "/prices", "/farms"), start=31):
            client.post(
                "/api/v1/telegram/webhook",
                json=_tg_message_update(idx, 7101, cmd),
                headers=bot_env["headers"],
            )
            assert "withdrawn" in bot.sent_messages[-1]["text"].lower()
        assert bot_env["weather"].get_weather.call_count == 0
        assert mock_geo.call_count == 0
        assert mock_mkt.call_count == 0


def test_multifarm_selection_and_tenant_isolation(bot_env):
    client: TestClient = bot_env["client"]
    bot: FakeBotClient = bot_env["bot"]
    db: Session = bot_env["db"]
    f1: Farmer = bot_env["f1"]
    farm2: Farm = bot_env["farm2"]

    # Add second farm for f1
    second_farm = Farm(
        farmer_id=f1.id,
        name="South Orchard",
        latitude=12.90,
        longitude=77.50,
        area_acres=1.5,
        water_source="Rainfed",
        water_availability="Limited",
        irrigation_type="None (Rainfed)",
        soil_type="Loam",
    )
    db.add(second_farm)
    db.commit()
    db.refresh(second_farm)

    jwt1 = create_access_token(f1.id)
    tok = client.post(
        "/api/v1/telegram/link-token",
        headers={"Authorization": f"Bearer {jwt1}"},
    ).json()["link_command"].split(" ", 1)[1]
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(40, 7201, f"/start {tok}"),
        headers=bot_env["headers"],
    )

    # With 2 farms and none selected, /weather prompts selection
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(41, 7201, "/weather"),
        headers=bot_env["headers"],
    )
    assert "multiple farms" in bot.sent_messages[-1]["text"].lower()

    # Cross-tenant selection attempt for f2's farm2.id is rejected
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(42, 7201, f"/farm {farm2.id}"),
        headers=bot_env["headers"],
    )
    assert "not found" in bot.sent_messages[-1]["text"].lower()

    # Valid /farm 2 selects South Orchard
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(43, 7201, "/farm 2"),
        headers=bot_env["headers"],
    )
    assert "south orchard" in bot.sent_messages[-1]["text"].lower()


def test_commands_localization_and_upstream_behavior(bot_env):
    client: TestClient = bot_env["client"]
    bot: FakeBotClient = bot_env["bot"]
    f1: Farmer = bot_env["f1"]

    jwt1 = create_access_token(f1.id)
    tok = client.post(
        "/api/v1/telegram/link-token",
        headers={"Authorization": f"Bearer {jwt1}"},
    ).json()["link_command"].split(" ", 1)[1]
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(50, 7301, f"/start {tok}"),
        headers=bot_env["headers"],
    )

    # /status, /weather, /advisory
    for idx, cmd in enumerate(("/status", "/weather", "/advisory"), start=51):
        client.post(
            "/api/v1/telegram/webhook",
            json=_tg_message_update(idx, 7301, cmd),
            headers=bot_env["headers"],
        )
    assert "North Plot" in bot.sent_messages[-2]["text"]
    assert "Spray [" in bot.sent_messages[-1]["text"]

    # /prices with mocked nominatim & agmarknet
    mock_records = [
        {
            "market": "Bengaluru",
            "district": "Bengaluru",
            "state": "Karnataka",
            "commodity": "Tomato",
            "variety": "Local",
            "min_price_inr": 1000.0,
            "max_price_inr": 1400.0,
            "modal_price_inr": 1200.0,
            "arrival_date": "25/11/2026",
        }
    ]
    with patch(
        "app.api.market.nominatim_client.reverse_geocode",
        new_callable=AsyncMock,
        return_value=GeoReverseResponse(
            resolved=True,
            reason_code="SUCCESS",
            latitude=12.9716,
            longitude=77.5946,
            district="Bengaluru",
            state="Karnataka",
            source="nominatim",
        ),
    ), patch(
        "app.api.market.fetch_mandi_prices",
        new_callable=AsyncMock,
        return_value=(mock_records, "live"),
    ):
        client.post(
            "/api/v1/telegram/webhook",
            json=_tg_message_update(54, 7301, "/prices"),
            headers=bot_env["headers"],
        )
    prices_text = bot.sent_messages[-1]["text"]
    assert "Bengaluru" in prices_text
    assert "Agmarknet" in prices_text
    assert "STATE_PRICE_BULLETIN" in prices_text

    # Upstream weather unavailable -> manual guidance returned safely
    bot_env["weather"].get_weather = AsyncMock(
        side_effect=lambda **kw: _make_weather_response(kw["farm_id"], kw["farm_name"], "unavailable")
    )
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(55, 7301, "/weather"),
        headers=bot_env["headers"],
    )
    assert "unavailable" in bot.sent_messages[-1]["text"].lower()

    # /lang kn switches farmer.preferred_lang and subsequent output to Kannada
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(56, 7301, "/lang kn"),
        headers=bot_env["headers"],
    )
    assert "ಕನ್ನಡ" in bot.sent_messages[-1]["text"]
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(57, 7301, "/status"),
        headers=bot_env["headers"],
    )
    assert "AgriConnect ಸ್ಥಿತಿ" in bot.sent_messages[-1]["text"]


def test_dedup_rate_limit_and_account_deletion_cascade(bot_env):
    client: TestClient = bot_env["client"]
    bot: FakeBotClient = bot_env["bot"]
    db: Session = bot_env["db"]
    f1: Farmer = bot_env["f1"]

    # Duplicate update_id processed once
    u = _tg_message_update(60, 7401, "/help")
    client.post("/api/v1/telegram/webhook", json=u, headers=bot_env["headers"])
    client.post("/api/v1/telegram/webhook", json=u, headers=bot_env["headers"])
    assert len(bot.sent_messages) == 1

    # Rate limit triggers on excessive commands
    for i in range(61, 61 + settings.TELEGRAM_RATE_LIMIT_PER_MINUTE + 1):
        client.post(
            "/api/v1/telegram/webhook",
            json=_tg_message_update(i, 7402, "/help"),
            headers=bot_env["headers"],
        )
    assert "too many requests" in bot.sent_messages[-1]["text"].lower()

    # Link and then delete farmer account -> cascades TelegramLink & TelegramLinkToken
    jwt1 = create_access_token(f1.id)
    auth1 = {"Authorization": f"Bearer {jwt1}"}
    tok = client.post("/api/v1/telegram/link-token", headers=auth1).json()["link_command"].split(" ", 1)[1]
    client.post(
        "/api/v1/telegram/webhook",
        json=_tg_message_update(99, 7403, f"/start {tok}"),
        headers=bot_env["headers"],
    )
    assert db.query(TelegramLink).filter(TelegramLink.farmer_id == f1.id).first() is not None

    # Privacy export never exposes Telegram secrets or token hashes
    exp = client.get("/api/v1/privacy/export", headers=auth1)
    assert exp.status_code == 200
    exp_str = str(exp.json()).lower()
    assert "token_hash" not in exp_str
    assert "test_bot_token" not in exp_str

    del_res = client.delete("/api/v1/privacy/delete-account", headers=auth1)
    assert del_res.status_code == 200
    assert db.query(TelegramLink).filter(TelegramLink.farmer_id == f1.id).first() is None
    assert db.query(TelegramLinkToken).filter(TelegramLinkToken.farmer_id == f1.id).first() is None


def test_farm_deletion_nulls_selected_farm_and_secrets_never_logged(bot_env, caplog):
    client: TestClient = bot_env["client"]
    bot: FakeBotClient = bot_env["bot"]
    db: Session = bot_env["db"]
    f1: Farmer = bot_env["f1"]
    farm1: Farm = bot_env["farm1"]

    jwt1 = create_access_token(f1.id)
    auth1 = {"Authorization": f"Bearer {jwt1}"}

    with caplog.at_level("DEBUG"):
        tok = client.post("/api/v1/telegram/link-token", headers=auth1).json()["link_command"].split(" ", 1)[1]
        client.post(
            "/api/v1/telegram/webhook",
            json=_tg_message_update(101, 7501, f"/start {tok}"),
            headers=bot_env["headers"],
        )
        link = db.query(TelegramLink).filter(TelegramLink.farmer_id == f1.id).first()
        assert link is not None
        assert link.selected_farm_id == farm1.id

        # Delete selected farm -> selected_farm_id becomes NULL, TelegramLink stays intact
        del_farm = client.delete(f"/api/v1/farms/{farm1.id}", headers=auth1)
        assert del_farm.status_code == 200
        db.refresh(link)
        assert link.selected_farm_id is None

        client.post(
            "/api/v1/telegram/webhook",
            json=_tg_message_update(102, 7501, "/status"),
            headers=bot_env["headers"],
        )
        assert "Selected Farm: None" in bot.sent_messages[-1]["text"]

    # Secrets and raw link token must never appear in logs
    log_text = caplog.text
    assert settings.TELEGRAM_BOT_TOKEN not in log_text
    assert WEBHOOK_SECRET not in log_text
    assert tok not in log_text
