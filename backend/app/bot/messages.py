"""Bilingual (EN/KN) message catalog for the Telegram Bot Adapter."""

from typing import Dict

BOT_MESSAGES: Dict[str, Dict[str, str]] = {
    "en": {
        "welcome_unlinked": (
            "Welcome to AgriConnect.\n"
            "To link your Telegram account securely, sign in to the AgriConnect web app, "
            "open Telegram Link settings, and tap your link (or send /start <token>).\n"
            "Note: Accounts cannot be linked by phone number alone."
        ),
        "welcome_linked": (
            "Welcome back, {name}. Your AgriConnect account is linked.\n"
            "Use /weather, /advisory, /prices, /farms, or /help."
        ),
        "help": (
            "AgriConnect Telegram Commands:\n"
            "/start [token] - Link account or show status\n"
            "/status - Account, consent & selected farm\n"
            "/farms - List your farms\n"
            "/farm <n> - Select active farm\n"
            "/weather - Farm weather & provenance\n"
            "/advisory - Spray, heat & rain risks\n"
            "/prices [crop] - Nearby mandi prices\n"
            "/lang <en|kn> - Switch language\n"
            "/unlink - Unlink Telegram account\n"
            "/help - Show this help"
        ),
        "not_linked": (
            "Your Telegram account is not linked to AgriConnect.\n"
            "Generate a one-time link from the AgriConnect web app and send /start <token>."
        ),
        "link_success": "Account linked successfully for {name}. Use /farms or /help to begin.",
        "link_invalid_token": (
            "Invalid, expired, or already-used link token. "
            "Please generate a new link from the AgriConnect web app."
        ),
        "link_consent_required": (
            "Data-processing consent is inactive on your AgriConnect account. "
            "Please enable consent in the web app before linking."
        ),
        "link_conflict_telegram": (
            "This Telegram account is already linked to another AgriConnect account. "
            "Use /unlink first if you want to switch accounts."
        ),
        "link_conflict_farmer": (
            "That AgriConnect account is already linked to another Telegram account. "
            "Revoke the existing link from the AgriConnect web app first."
        ),
        "unlink_success": "Your Telegram account has been unlinked from AgriConnect.",
        "consent_withdrawn": (
            "Data processing consent has been withdrawn on your account. "
            "Farm, weather, advisory, and market data are blocked. "
            "Re-enable consent in AgriConnect web settings to resume."
        ),
        "no_farms": (
            "No farms found on your account. Please add a farm parcel in the AgriConnect web app."
        ),
        "select_farm_prompt": (
            "You have multiple farms. Select one with /farm <number> or tap a button below:\n{farm_lines}"
        ),
        "farm_selected": "Selected active farm: {farm_name}.",
        "farm_not_found": "Farm not found on your account. Use /farms to see your available farms.",
        "farm_usage": "Usage: /farm <number> (use /farms to list numbers).",
        "lang_updated": "Language updated to English.",
        "lang_usage": "Usage: /lang en or /lang kn",
        "rate_limited": "Too many requests. Please wait a moment before trying again.",
        "link_rate_limited": "Too many invalid link attempts. Please try again later.",
        "unknown_command": "Unknown command. Send /help to see available commands.",
        "service_error": "Unable to complete your request right now. Please try again shortly.",
        "status_header": "AgriConnect Status",
        "status_farmer": "Farmer: {name}",
        "status_consent_active": "DPDP Consent: Active",
        "status_consent_withdrawn": "DPDP Consent: Withdrawn",
        "status_lang": "Language: English (en)",
        "status_farm": "Selected Farm: {farm_name}",
        "status_farm_none": "Selected Farm: None (use /farms)",
        "status_crop": "Active Crop: {crop_name} ({stage})",
        "farms_header": "Your Farms:",
        "weather_header": "Weather: {farm_name}",
        "weather_source": "Source: {source}",
        "weather_stale_notice": "Notice: Using fallback/cached data ({source}).",
        "weather_unavailable": "Live and cached weather data are currently unavailable.",
        "advisory_header": "Agromet Advisory: {farm_name}",
        "advisory_crop": "Crop: {crop_name} ({stage})",
        "prices_header": "Mandi Prices: {farm_name} ({crop_name})",
        "prices_unavailable": "Live/cached mandi prices are currently unavailable.",
        "prices_none": "No mandi price records found for this crop.",
        "prices_benchmark": "Benchmark ({type}, {year}): {range_str}",
        "prices_distance_km": "{km} km",
        "prices_distance_unranked": "distance unverified ({status})",
        "select_farm_btn": "Select: {farm_name}",
    },
    "kn": {
        "welcome_unlinked": (
            "AgriConnect ಗೆ ಸುಸ್ವಾಗತ.\n"
            "ನಿಮ್ಮ Telegram ಖಾತೆಯನ್ನು ಸುರಕ್ಷಿತವಾಗಿ ಲಿಂಕ್ ಮಾಡಲು AgriConnect ವೆಬ್ ಆ್ಯಪ್‌ಗೆ ಲಾಗಿನ್ ಆಗಿ, "
            "Telegram ಲಿಂಕ್ ಸೆಟ್ಟಿಂಗ್‌ನಿಂದ ಲಿಂಕ್ ತೆರೆಯಿರಿ (ಅಥವಾ /start <token> ಕಳುಹಿಸಿ).\n"
            "ಗಮನಿಸಿ: ಫೋನ್ ಸಂಖ್ಯೆಯಿಂದ ಮಾತ್ರ ಖಾತೆ ಲಿಂಕ್ ಮಾಡಲು ಸಾಧ್ಯವಿಲ್ಲ."
        ),
        "welcome_linked": (
            "ಮತ್ತೆ ಸುಸ್ವಾಗತ, {name}. ನಿಮ್ಮ AgriConnect ಖಾತೆ ಲಿಂಕ್ ಆಗಿದೆ.\n"
            "/weather, /advisory, /prices, /farms, ಅಥವಾ /help ಬಳಸಿ."
        ),
        "help": (
            "AgriConnect Telegram ಆಜ್ಞೆಗಳು:\n"
            "/start [token] - ಖಾತೆ ಲಿಂಕ್ ಅಥವಾ ಸ್ಥಿತಿ\n"
            "/status - ಖಾತೆ, ಸಮ್ಮತಿ ಮತ್ತು ಆಯ್ದ ತೋಟ\n"
            "/farms - ನಿಮ್ಮ ತೋಟಗಳ ಪಟ್ಟಿ\n"
            "/farm <n> - ಸಕ್ರಿಯ ತೋಟ ಆಯ್ಕೆ\n"
            "/weather - ತೋಟದ ಹವಾಮಾನ\n"
            "/advisory - ಸಿಂಪಡಣೆ, ಉಷ್ಣ ಮತ್ತು ಮಳೆ ಸಲಹೆ\n"
            "/prices [crop] - ಸಮೀಪದ ಮಂಡಿ ಬೆಲೆಗಳು\n"
            "/lang <en|kn> - ಭಾಷೆ ಬದಲಿಸಿ\n"
            "/unlink - Telegram ಸಂಪರ್ಕ ಕಡಿತಗೊಳಿಸಿ\n"
            "/help - ಸಹಾಯ"
        ),
        "not_linked": (
            "ನಿಮ್ಮ Telegram ಖಾತೆ AgriConnect ಗೆ ಲಿಂಕ್ ಆಗಿಲ್ಲ.\n"
            "AgriConnect ವೆಬ್ ಆ್ಯಪ್‌ನಿಂದ ಲಿಂಕ್ ರಚಿಸಿ /start <token> ಕಳುಹಿಸಿ."
        ),
        "link_success": "{name} ಅವರ ಖಾತೆ ಯಶಸ್ವಿಯಾಗಿ ಲಿಂಕ್ ಆಗಿದೆ. ಪ್ರಾರಂಭಿಸಲು /farms ಅಥವಾ /help ಬಳಸಿ.",
        "link_invalid_token": (
            "ಅಮಾನ್ಯ, ಅವಧಿ ಮೀರಿದ ಅಥವಾ ಈಗಾಗಲೇ ಬಳಸಿದ ಲಿಂಕ್ ಟೋಕನ್. "
            "ದಯವಿಟ್ಟು ವೆಬ್ ಆ್ಯಪ್‌ನಿಂದ ಹೊಸ ಲಿಂಕ್ ರಚಿಸಿ."
        ),
        "link_consent_required": (
            "ನಿಮ್ಮ AgriConnect ಖಾತೆಯಲ್ಲಿ ಡೇಟಾ ಸಂಸ್ಕರಣೆ ಸಮ್ಮತಿ ನಿಷ್ಕ್ರಿಯವಾಗಿದೆ. "
            "ಲಿಂಕ್ ಮಾಡುವ ಮೊದಲು ವೆಬ್ ಆ್ಯಪ್‌ನಲ್ಲಿ ಸಮ್ಮತಿ ಸಕ್ರಿಯಗೊಳಿಸಿ."
        ),
        "link_conflict_telegram": (
            "ಈ Telegram ಖಾತೆ ಈಗಾಗಲೇ ಬೇರೆ AgriConnect ಖಾತೆಗೆ ಲಿಂಕ್ ಆಗಿದೆ. "
            "ಬದಲಾಯಿಸಲು ಮೊದಲು /unlink ಬಳಸಿ."
        ),
        "link_conflict_farmer": (
            "ಈ AgriConnect ಖಾತೆ ಈಗಾಗಲೇ ಬೇರೆ Telegram ಖಾತೆಗೆ ಲಿಂಕ್ ಆಗಿದೆ. "
            "ಮೊದಲು ವೆಬ್ ಆ್ಯಪ್‌ನಲ್ಲಿ ಸಂಪರ್ಕ ಕಡಿತಗೊಳಿಸಿ."
        ),
        "unlink_success": "ನಿಮ್ಮ Telegram ಖಾತೆಯನ್ನು AgriConnect ನಿಂದ ಕಡಿತಗೊಳಿಸಲಾಗಿದೆ.",
        "consent_withdrawn": (
            "ನಿಮ್ಮ ಖಾತೆಯಲ್ಲಿ ಡೇಟಾ ಸಂಸ್ಕರಣೆ ಸಮ್ಮತಿಯನ್ನು ಹಿಂಪಡೆಯಲಾಗಿದೆ. "
            "ತೋಟ, ಹವಾಮಾನ, ಸಲಹೆ ಮತ್ತು ಮಾರುಕಟ್ಟೆ ಮಾಹಿತಿ ನಿರ್ಬಂಧಿಸಲಾಗಿದೆ. "
            "ಮುಂದುವರಿಸಲು ವೆಬ್ ಸೆಟ್ಟಿಂಗ್‌ಗಳಲ್ಲಿ ಸಮ್ಮತಿ ಸಕ್ರಿಯಗೊಳಿಸಿ."
        ),
        "no_farms": (
            "ನಿಮ್ಮ ಖಾತೆಯಲ್ಲಿ ಯಾವುದೇ ತೋಟ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ವೆಬ್ ಆ್ಯಪ್‌ನಲ್ಲಿ ತೋಟ ಸೇರಿಸಿ."
        ),
        "select_farm_prompt": (
            "ನಿಮ್ಮ ಬಳಿ ಹಲವು ತೋಟಗಳಿವೆ. /farm <ಸಂಖ್ಯೆ> ಬಳಸಿ ಅಥವಾ ಕೆಳಗಿನ ಬಟನ್ ಒತ್ತಿ:\n{farm_lines}"
        ),
        "farm_selected": "ಸಕ್ರಿಯ ತೋಟ ಆಯ್ಕೆಯಾಗಿದೆ: {farm_name}.",
        "farm_not_found": "ನಿಮ್ಮ ಖಾತೆಯಲ್ಲಿ ತೋಟ ಕಂಡುಬಂದಿಲ್ಲ. ಪಟ್ಟಿಗಾಗಿ /farms ಬಳಸಿ.",
        "farm_usage": "ಬಳಕೆ: /farm <ಸಂಖ್ಯೆ> (ಪಟ್ಟಿಗಾಗಿ /farms ಬಳಸಿ).",
        "lang_updated": "ಭಾಷೆಯನ್ನು ಕನ್ನಡಕ್ಕೆ ಬದಲಾಯಿಸಲಾಗಿದೆ.",
        "lang_usage": "ಬಳಕೆ: /lang en ಅಥವಾ /lang kn",
        "rate_limited": "ಅತಿಯಾದ ವಿನಂತಿಗಳು. ದಯವಿಟ್ಟು ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "link_rate_limited": "ಅತಿಯಾದ ಅಮಾನ್ಯ ಲಿಂಕ್ ಪ್ರಯತ್ನಗಳು. ದಯವಿಟ್ಟು ನಂತರ ಪ್ರಯತ್ನಿಸಿ.",
        "unknown_command": "ತಿಳಿಯದ ಆಜ್ಞೆ. ಲಭ್ಯವಿರುವ ಆಜ್ಞೆಗಳಿಗಾಗಿ /help ಕಳುಹಿಸಿ.",
        "service_error": "ಈಗ ವಿನಂತಿಯನ್ನು ಪೂರ್ಣಗೊಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ನಂತರ ಪ್ರಯತ್ನಿಸಿ.",
        "status_header": "AgriConnect ಸ್ಥಿತಿ",
        "status_farmer": "ರೈತರು: {name}",
        "status_consent_active": "DPDP ಸಮ್ಮತಿ: ಸಕ್ರಿಯ",
        "status_consent_withdrawn": "DPDP ಸಮ್ಮತಿ: ಹಿಂಪಡೆಯಲಾಗಿದೆ",
        "status_lang": "ಭಾಷೆ: ಕನ್ನಡ (kn)",
        "status_farm": "ಆಯ್ದ ತೋಟ: {farm_name}",
        "status_farm_none": "ಆಯ್ದ ತೋಟ: ಇಲ್ಲ (/farms ಬಳಸಿ)",
        "status_crop": "ಸಕ್ರಿಯ ಬೆಳೆ: {crop_name} ({stage})",
        "farms_header": "ನಿಮ್ಮ ತೋಟಗಳು:",
        "weather_header": "ಹವಾಮಾನ: {farm_name}",
        "weather_source": "ಮೂಲ: {source}",
        "weather_stale_notice": "ಸೂಚನೆ: ಬದಲಿ/ಸಂಗ್ರಹಿಸಿದ ಡೇಟಾ ಬಳಸಲಾಗಿದೆ ({source}).",
        "weather_unavailable": "ಪ್ರಸ್ತುತ ಹವಾಮಾನ ಡೇಟಾ ಲಭ್ಯವಿಲ್ಲ.",
        "advisory_header": "ಕೃಷಿ ಹವಾಮಾನ ಸಲಹೆ: {farm_name}",
        "advisory_crop": "ಬೆಳೆ: {crop_name} ({stage})",
        "prices_header": "ಮಂಡಿ ಬೆಲೆಗಳು: {farm_name} ({crop_name})",
        "prices_unavailable": "ಪ್ರಸ್ತುತ ಮಂಡಿ ಬೆಲೆ ಡೇಟಾ ಲಭ್ಯವಿಲ್ಲ.",
        "prices_none": "ಈ ಬೆಳೆಗೆ ಮಂಡಿ ಬೆಲೆ ದಾಖಲೆಗಳು ಲಭ್ಯವಿಲ್ಲ.",
        "prices_benchmark": "ಮಾನದಂಡ ({type}, {year}): {range_str}",
        "prices_distance_km": "{km} ಕಿ.ಮೀ",
        "prices_distance_unranked": "ದೂರ ಪರಿಶೀಲಿಸಿಲ್ಲ ({status})",
        "select_farm_btn": "ಆಯ್ಕೆ: {farm_name}",
    },
}


def normalize_lang(lang: Optional[str] if False else str) -> str:
    return "en" if lang == "en" else "kn"


def t(lang: str, key: str, **kwargs) -> str:
    """Lookup and format localized bot text with English fallback."""
    code = normalize_lang(lang)
    template = BOT_MESSAGES[code].get(key) or BOT_MESSAGES["en"][key]
    return template.format(**kwargs) if kwargs else template
