"""Telegram response formatters reusing bilingual AgriConnect domain outputs."""

from typing import List, Optional, Tuple, Dict, Any

from app.bot.messages import normalize_lang, t
from app.models import CropOnFarm, Farm, Farmer
from app.schemas.advisory import FarmAdvisoryResponse
from app.schemas.market import MarketPriceResponse
from app.schemas.weather import WeatherResponse


def format_status(
    farmer: Farmer,
    selected_farm: Optional[Farm],
    active_crop_name: Optional[str],
    active_crop_stage: Optional[str],
) -> str:
    lang = normalize_lang(farmer.preferred_lang)
    lines = [
        t(lang, "status_header"),
        t(lang, "status_farmer", name=farmer.full_name),
        t(lang, "status_consent_active" if farmer.dpdp_consent else "status_consent_withdrawn"),
        t(lang, "status_lang"),
    ]
    if not farmer.dpdp_consent:
        lines.append("")
        lines.append(t(lang, "consent_withdrawn"))
        return "\n".join(lines)

    if selected_farm:
        lines.append(t(lang, "status_farm", farm_name=selected_farm.name))
        if active_crop_name and active_crop_stage:
            lines.append(t(lang, "status_crop", crop_name=active_crop_name, stage=active_crop_stage))
    else:
        lines.append(t(lang, "status_farm_none"))
    return "\n".join(lines)


def format_farms_list(
    farms: List[Farm],
    selected_farm_id: Optional[int],
    lang: str,
) -> Tuple[str, Dict[str, Any]]:
    code = normalize_lang(lang)
    lines = [t(code, "farms_header")]
    buttons = []
    for idx, farm in enumerate(farms, start=1):
        marker = " *" if farm.id == selected_farm_id else ""
        active_crops = [c.crop_id for c in farm.crops if c.is_active]
        crop_part = f" [{', '.join(active_crops)}]" if active_crops else ""
        lines.append(f"{idx}. {farm.name}{crop_part}{marker}")
        buttons.append(
            [{"text": t(code, "select_farm_btn", farm_name=farm.name), "callback_data": f"farm:{farm.id}"}]
        )
    lines.append("")
    lines.append(t(code, "farm_usage"))
    return "\n".join(lines), {"inline_keyboard": buttons}


def format_weather(weather: WeatherResponse, lang: str) -> str:
    code = normalize_lang(lang)
    src = weather.provenance.data_source
    lines = [
        t(code, "weather_header", farm_name=weather.farm_name),
        t(code, "weather_source", source=src),
    ]

    if weather.provenance.is_stale or src in ("stale_cache", "climatological_normals"):
        lines.append(t(code, "weather_stale_notice", source=src))

    if src == "unavailable":
        lines.append(t(code, "weather_unavailable"))
        if weather.manual_assessment and weather.manual_assessment.steps:
            for step in weather.manual_assessment.steps[:3]:
                lines.append(f"- {step}")
        return "\n".join(lines)

    if weather.current:
        c = weather.current
        if c.temperature_c is not None:
            lines.append(f"Temp: {c.temperature_c:.1f} C")
        if c.relative_humidity_pct is not None:
            lines.append(f"Humidity: {c.relative_humidity_pct:.0f}%")
        if c.wind_speed_kmh is not None:
            lines.append(f"Wind: {c.wind_speed_kmh:.1f} km/h")
        if c.precipitation_mm is not None:
            lines.append(f"Rain: {c.precipitation_mm:.1f} mm")

    if weather.climatological_normals and src == "climatological_normals":
        dn = weather.climatological_normals
        dname = dn.district_name_en if code == "en" else dn.district_name_kn
        lines.append(f"{dname}: {dn.mean_daily_min_temp_c:.1f}–{dn.mean_daily_max_temp_c:.1f} C")

    if weather.forecast and weather.forecast.daily:
        d0 = weather.forecast.daily[0]
        if d0.temp_min_c is not None and d0.temp_max_c is not None:
            lines.append(f"Today ({d0.date}): {d0.temp_min_c:.1f}–{d0.temp_max_c:.1f} C")

    return "\n".join(lines)


def format_advisory(advisory: FarmAdvisoryResponse, lang: str) -> str:
    code = normalize_lang(lang)
    lines = [t(code, "advisory_header", farm_name=advisory.farm_name)]
    if advisory.active_crop:
        cname = advisory.active_crop.crop_name_en if code == "en" else advisory.active_crop.crop_name_kn
        lines.append(t(code, "advisory_crop", crop_name=cname, stage=advisory.active_crop.current_stage))

    sw = advisory.agromet_risks.spray_window
    ts = advisory.agromet_risks.temperature_stress
    hr = advisory.agromet_risks.heavy_rain_alert

    sw_msg = sw.recommendation_en if code == "en" else sw.recommendation_kn
    ts_msg = ts.stress_note_en if code == "en" else ts.stress_note_kn
    hr_msg = hr.warning_en if code == "en" else hr.warning_kn
    disclaimer = sw.safety_disclaimer_en if code == "en" else sw.safety_disclaimer_kn

    lines.append(f"• Spray [{sw.status}]: {sw_msg}")
    lines.append(f"• Thermal [{ts.status}]: {ts_msg}")
    lines.append(f"• Rain [{hr.status}]: {hr_msg}")
    lines.append("")
    lines.append(disclaimer)
    return "\n".join(lines)


def format_market_prices(market: MarketPriceResponse, lang: str) -> str:
    code = normalize_lang(lang)
    crop_name = market.crop_name_en if code == "en" else market.crop_name_kn
    lines = [
        t(code, "prices_header", farm_name=market.farm_name, crop_name=crop_name),
        f"Source: {market.data_provenance}",
    ]

    if market.data_provenance == "unavailable":
        lines.append(t(code, "prices_unavailable"))
    elif not market.nearest_mandis:
        lines.append(t(code, "prices_none"))
    else:
        for m in market.nearest_mandis[:3]:
            dist = (
                t(code, "prices_distance_km", km=f"{m.distance_km:.1f}")
                if m.distance_km is not None
                else t(code, "prices_distance_unranked", status=m.proximity_status)
            )
            price_str = f"Rs {m.modal_price_inr:.0f}/q" if m.modal_price_inr is not None else "N/A"
            lines.append(f"• {m.market} ({m.district}, {dist}): {price_str}")

    svs = market.sell_vs_store
    if svs.benchmark_price_low_inr is not None and svs.benchmark_type:
        if (
            svs.benchmark_price_high_inr is not None
            and svs.benchmark_price_high_inr != svs.benchmark_price_low_inr
        ):
            range_str = f"Rs {svs.benchmark_price_low_inr:.0f}–{svs.benchmark_price_high_inr:.0f}/q"
        else:
            range_str = f"Rs {svs.benchmark_price_low_inr:.0f}/q"
        lines.append(
            t(
                code,
                "prices_benchmark",
                type=svs.benchmark_type,
                year=svs.benchmark_year or "-",
                range_str=range_str,
            )
        )

    reasoning = svs.reasoning_en if code == "en" else svs.reasoning_kn
    disclaimer = market.disclaimer_en if code == "en" else market.disclaimer_kn
    lines.append(reasoning)
    lines.append("")
    lines.append(market.attribution)
    lines.append(disclaimer)
    return "\n".join(lines)
