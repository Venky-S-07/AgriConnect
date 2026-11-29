"""Agrometeorological Weather-Risk Service for AgriConnect.

Implements deterministic, explainable agromet risk assessment based strictly on
meteorological inputs and published agrometeorological field practices.

Strict Invariants:
1. Deterministic rules only; zero ML models or unvalidated statistical heuristics.
2. Zero irrigation calculations or predictions.
3. Zero chemical or pesticide prescriptions: evaluates physical spray viability (wind drift
   and precipitation wash-off) only, never recommending specific chemicals, brands, or dosages.
4. Suppresses unsupported recommendations when meteorological inputs are insufficient
   (e.g., Tier 4 climatological normals or unavailable states).
5. Every advisory output includes explicit limitations and data provenance disclosure.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

THRESHOLDS_PATH = Path(__file__).resolve().parent.parent / "knowledge" / "agromet_thresholds.json"

_THRESHOLDS_CACHE: Optional[Dict[str, Any]] = None


def load_agromet_thresholds() -> Dict[str, Any]:
    """Load agromet thresholds configuration from JSON with caching."""
    global _THRESHOLDS_CACHE
    if _THRESHOLDS_CACHE is None:
        if not THRESHOLDS_PATH.exists():
            raise FileNotFoundError(f"Agromet thresholds not found at {THRESHOLDS_PATH}")
        with open(THRESHOLDS_PATH, "r", encoding="utf-8") as f:
            _THRESHOLDS_CACHE = json.load(f)
    return _THRESHOLDS_CACHE


def evaluate_spray_window(
    wind_speed_kmh: Optional[float],
    precip_prob_pct: Optional[float],
    precip_mm: Optional[float] = 0.0,
    weather_source: str = "live",
    is_stale: bool = False,
) -> Dict[str, Any]:
    """
    Evaluate operational spraying window feasibility based on physical wind drift
    and precipitation wash-off risk.

    Returns deterministic status: 'FAVORABLE' | 'CAUTION' | 'UNFAVORABLE' | 'UNSUPPORTED'
    """
    thresholds_data = load_agromet_thresholds()
    cfg = thresholds_data["spray_window"]
    wind_cfg = cfg["wind_thresholds_kmh"]
    rain_prob_cfg = cfg["precip_probability_pct"]
    rain_mm_cfg = cfg["precipitation_mm"]
    guidance = cfg["guidance"]
    disclaimer = cfg["safety_disclaimer"]

    # Invariant: Suppress spray evaluation if weather data is unavailable or based purely on normals
    if weather_source in ("climatological_normals", "unavailable") or wind_speed_kmh is None:
        return {
            "status": "UNSUPPORTED",
            "wind_speed_kmh": wind_speed_kmh,
            "precip_probability_pct": precip_prob_pct,
            "precip_mm": precip_mm,
            "recommendation_en": guidance["unsupported"]["en"],
            "recommendation_kn": guidance["unsupported"]["kn"],
            "safety_disclaimer_en": disclaimer["en"],
            "safety_disclaimer_kn": disclaimer["kn"],
            "data_source": weather_source,
            "is_stale": is_stale,
            "factors": {
                "wind_status": "UNKNOWN",
                "rain_status": "UNKNOWN",
            },
            "limitations_en": "Live wind and precipitation observation missing. Spraying conditions cannot be confirmed.",
            "limitations_kn": "ಗಾಳಿ ಮತ್ತು ಮಳೆಯ ಲೈವ್ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲದ್ದರಿಂದ ಸಿಂಪರಣಾ ಸ್ಥಿತಿಯನ್ನು ದೃಢೀಕರಿಸಲಾಗುವುದಿಲ್ಲ.",
        }

    # Evaluate Wind Drift Factor
    if wind_speed_kmh <= wind_cfg["favorable_max"]:
        wind_status = "FAVORABLE"
    elif wind_speed_kmh <= wind_cfg["caution_max"]:
        wind_status = "CAUTION"
    else:
        wind_status = "UNFAVORABLE"

    # Evaluate Precipitation Wash-off Factor
    p_prob = precip_prob_pct if precip_prob_pct is not None else 0.0
    p_mm = precip_mm if precip_mm is not None else 0.0

    if p_prob <= rain_prob_cfg["favorable_max"] and p_mm <= rain_mm_cfg["favorable_max"]:
        rain_status = "FAVORABLE"
    elif p_prob <= rain_prob_cfg["caution_max"] and p_mm <= rain_mm_cfg["caution_max"]:
        rain_status = "CAUTION"
    else:
        rain_status = "UNFAVORABLE"

    # Combine Factors deterministically
    if wind_status == "UNFAVORABLE" and rain_status == "UNFAVORABLE":
        overall_status = "UNFAVORABLE"
        guide_key = "unfavorable_both"
    elif wind_status == "UNFAVORABLE":
        overall_status = "UNFAVORABLE"
        guide_key = "unfavorable_wind"
    elif rain_status == "UNFAVORABLE":
        overall_status = "UNFAVORABLE"
        guide_key = "unfavorable_rain"
    elif wind_status == "CAUTION" and rain_status == "CAUTION":
        overall_status = "CAUTION"
        guide_key = "caution_both"
    elif wind_status == "CAUTION":
        overall_status = "CAUTION"
        guide_key = "caution_wind"
    elif rain_status == "CAUTION":
        overall_status = "CAUTION"
        guide_key = "caution_rain"
    else:
        overall_status = "FAVORABLE"
        guide_key = "favorable"

    rec_en = guidance[guide_key]["en"]
    rec_kn = guidance[guide_key]["kn"]

    # Append stale data warning if applicable
    if is_stale:
        stale_note_en = " [Note: Weather data is from cache; convective gusts or showers may develop rapidly.]"
        stale_note_kn = " [ಗಮನಿಸಿ: ಹವಾಮಾನ ಮಾಹಿತಿ ಹಳೆಯದಾಗಿದೆ; ಸ್ಥಳೀಯವಾಗಿ ಗಾಳಿ-ಮಳೆ ಬದಲಾಗಬಹುದು.]"
        rec_en += stale_note_en
        rec_kn += stale_note_kn

    return {
        "status": overall_status,
        "wind_speed_kmh": round(wind_speed_kmh, 1),
        "precip_probability_pct": round(p_prob, 1) if precip_prob_pct is not None else None,
        "precip_mm": round(p_mm, 1),
        "recommendation_en": rec_en,
        "recommendation_kn": rec_kn,
        "safety_disclaimer_en": disclaimer["en"],
        "safety_disclaimer_kn": disclaimer["kn"],
        "data_source": weather_source,
        "is_stale": is_stale,
        "factors": {
            "wind_status": wind_status,
            "rain_status": rain_status,
        },
        "limitations_en": "Evaluates physical drift and wash-off feasibility only. Does not account for product-specific rainfastness or target canopy density.",
        "limitations_kn": "ಕೇವಲ ಗಾಳಿ ಮತ್ತು ಮಳೆಯ ಭೌತಿಕ ಸಾಧ್ಯತೆಯನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ. ನಿರ್ದಿಷ್ಟ ಔಷಧದ ಸಾಮರ್ಥ್ಯವನ್ನು ಇದು ನಿರ್ಧರಿಸುವುದಿಲ್ಲ.",
    }


def evaluate_temperature_stress(
    t_min_c: Optional[float],
    t_max_c: Optional[float],
    crop_id: Optional[str] = None,
    current_stage: Optional[str] = None,
    weather_source: str = "live",
) -> Dict[str, Any]:
    """
    Evaluate crop thermal comfort versus heat stress and cold/chilling stress.

    Returns deterministic status: 'NORMAL' | 'HEAT_STRESS_WARNING' | 'COLD_STRESS_WARNING' | 'UNSUPPORTED'
    """
    thresholds_data = load_agromet_thresholds()
    crops_cfg = thresholds_data.get("crop_thermal_thresholds", {})

    if weather_source in ("climatological_normals", "unavailable") or (t_min_c is None and t_max_c is None):
        return {
            "status": "UNSUPPORTED",
            "crop_id": crop_id,
            "current_stage": current_stage,
            "observed_temp_max_c": t_max_c,
            "observed_temp_min_c": t_min_c,
            "stress_note_en": "Current temperature metrics are unavailable; thermal stress cannot be evaluated.",
            "stress_note_kn": "ಪ್ರಸ್ತುತ ತಾಪಮಾನದ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲದ್ದರಿಂದ ಉಷ್ಣತೆಯ ಒತ್ತಡವನ್ನು ಲೆಕ್ಕಹಾಕಲಾಗುವುದಿಲ್ಲ.",
            "is_sensitive_stage": False,
            "limitations_en": "Thermal evaluation requires live or short-term temperature data.",
            "limitations_kn": "ಉಷ್ಣತೆಯ ಮೌಲ್ಯಮಾಪನಕ್ಕೆ ನೇರ ತಾಪಮಾನದ ಮಾಹಿತಿ ಅಗತ್ಯವಿದೆ.",
        }

    # Resolve crop threshold configuration
    is_provisional = False
    if crop_id and crop_id in crops_cfg:
        crop_thresh = crops_cfg[crop_id]
    else:
        crop_thresh = crops_cfg.get("default_crop", {
            "optimal_temp_min_c": 15.0,
            "optimal_temp_max_c": 35.0,
            "heat_stress_threshold_c": 38.0,
            "cold_stress_threshold_c": 10.0,
            "sensitive_stages": ["FLOWERING", "YIELD_FORMATION"],
            "heat_stress_note": {
                "en": "Temperatures exceed 38°C. Crops may experience high transpiration stress.",
                "kn": "ತಾಪಮಾನ 38°C ಮೀರಿದೆ. ಬೆಳೆಗಳು ತೇವಾಂಶದ ಒತ್ತಡ ಅನುಭವಿಸಬಹುದು."
            },
            "cold_stress_note": {
                "en": "Temperatures fall below 10°C. Cold conditions may slow vegetative growth.",
                "kn": "ತಾಪಮಾನ 10°C ಗಿಂತ ಕಡಿಮೆಯಾಗಿದೆ. ಬೆಳವಣಿಗೆ ನಿಧಾನವಾಗಬಹುದು."
            }
        })
        is_provisional = (crop_id is not None)

    heat_threshold = float(crop_thresh["heat_stress_threshold_c"])
    cold_threshold = float(crop_thresh["cold_stress_threshold_c"])
    sensitive_stages = crop_thresh.get("sensitive_stages", [])

    is_stage_sensitive = bool(current_stage and current_stage.upper() in [s.upper() for s in sensitive_stages])

    status = "NORMAL"
    note_en = f"Temperatures ({t_min_c}°C to {t_max_c}°C) are within the acceptable development band."
    note_kn = f"ತಾಪಮಾನವು ({t_min_c}°C ನಿಂದ {t_max_c}°C) ಬೆಳೆಗೆ ಸಹನೀಯ ಮಟ್ಟದಲ್ಲಿದೆ."

    if t_max_c is not None and t_max_c >= heat_threshold:
        status = "HEAT_STRESS_WARNING"
        note_en = crop_thresh["heat_stress_note"]["en"]
        note_kn = crop_thresh["heat_stress_note"]["kn"]
        if is_stage_sensitive:
            note_en += f" High vulnerability during {current_stage} stage."
            note_kn += f" {current_stage} ಹಂತದಲ್ಲಿ ಹಾನಿಯ ಅಪಾಯ ಹೆಚ್ಚು."
    elif t_min_c is not None and t_min_c <= cold_threshold:
        status = "COLD_STRESS_WARNING"
        note_en = crop_thresh["cold_stress_note"]["en"]
        note_kn = crop_thresh["cold_stress_note"]["kn"]
        if is_stage_sensitive:
            note_en += f" Sensitive developmental stage ({current_stage}) may be delayed."
            note_kn += f" ಸೂಕ್ಷ್ಮ ಹಂತ ({current_stage}) ಆಗಿರುವುದರಿಂದ ಬೆಳವಣಿಗೆ ತಡವಾಗಬಹುದು."

    limitations_en = (
        "Thermal thresholds reflect 2m ambient air temperature. Microclimatic canopy temperature may differ by ±2°C."
    )
    if is_provisional:
        limitations_en += f" Specific thermal boundaries for crop '{crop_id}' are uncatalogued; generalized agricultural bounds applied."

    return {
        "status": status,
        "crop_id": crop_id,
        "current_stage": current_stage,
        "observed_temp_max_c": t_max_c,
        "observed_temp_min_c": t_min_c,
        "optimal_temp_min_c": float(crop_thresh["optimal_temp_min_c"]),
        "optimal_temp_max_c": float(crop_thresh["optimal_temp_max_c"]),
        "heat_stress_threshold_c": heat_threshold,
        "cold_stress_threshold_c": cold_threshold,
        "is_sensitive_stage": is_stage_sensitive,
        "is_provisional": is_provisional,
        "stress_note_en": note_en,
        "stress_note_kn": note_kn,
        "limitations_en": limitations_en,
        "limitations_kn": "ತಾಪಮಾನವು 2 ಮೀಟರ್ ಎತ್ತರದ ಹವೆಯನ್ನು ಆಧರಿಸಿದೆ. ಬೆಳೆಯ ಮೇಲ್ಮೈ ತಾಪಮಾನವು ±2°C ಬದಲಾಗಬಹುದು.",
    }


def evaluate_heavy_rain_risk(
    forecast_precip_mm: Optional[float],
    precip_prob_pct: Optional[float],
    weather_source: str = "live",
) -> Dict[str, Any]:
    """
    Evaluate heavy rainfall risk to alert for plot waterlogging and drainage management.
    """
    thresholds_data = load_agromet_thresholds()
    cfg = thresholds_data["heavy_rain_alert"]
    threshold_mm = float(cfg["threshold_precip_mm"])
    threshold_prob = float(cfg["threshold_precip_prob_pct"])

    if weather_source in ("climatological_normals", "unavailable") or (forecast_precip_mm is None and precip_prob_pct is None):
        return {
            "active": False,
            "status": "UNSUPPORTED",
            "forecast_precip_mm": forecast_precip_mm,
            "precip_probability_pct": precip_prob_pct,
            "warning_en": "Precipitation forecast unavailable.",
            "warning_kn": "ಮಳೆಯ ಮುನ್ಸೂಚನೆ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ.",
            "limitations_en": "Forecast precipitation metrics unavailable.",
            "limitations_kn": "ಮಳೆಯ ಮುನ್ಸೂಚನೆ ಲಭ್ಯವಿಲ್ಲ.",
        }

    p_mm = forecast_precip_mm if forecast_precip_mm is not None else 0.0
    p_prob = precip_prob_pct if precip_prob_pct is not None else 0.0

    is_active = (p_mm >= threshold_mm) or (p_prob >= threshold_prob and p_mm >= 5.0)

    if is_active:
        return {
            "active": True,
            "status": "ACTIVE_ALERT",
            "forecast_precip_mm": round(p_mm, 1),
            "precip_probability_pct": round(p_prob, 1),
            "threshold_precip_mm": threshold_mm,
            "warning_en": cfg["warning"]["en"],
            "warning_kn": cfg["warning"]["kn"],
            "limitations_en": "Forecast covers 24-hour regional probability. Local convective cloudbursts may vary.",
            "limitations_kn": "ಇದು 24 ಗಂಟೆಗಳ ಪ್ರಾದೇಶಿಕ ಮುನ್ಸೂಚನೆ. ಸ್ಥಳೀಯವಾಗಿ ಮಳೆಯ ಪ್ರಮಾಣದಲ್ಲಿ ವ್ಯತ್ಯಾಸವಿರಬಹುದು.",
        }

    return {
        "active": False,
        "status": "NO_ALERT",
        "forecast_precip_mm": round(p_mm, 1),
        "precip_probability_pct": round(p_prob, 1),
        "threshold_precip_mm": threshold_mm,
        "warning_en": "No heavy rainfall forecasted for the next 24 hours.",
        "warning_kn": "ಮುಂದಿನ 24 ಗಂಟೆಗಳಲ್ಲಿ ಭಾರಿ ಮಳೆಯ ಸಂಭವವಿಲ್ಲ.",
        "limitations_en": "Normal weather conditions indicated.",
        "limitations_kn": "ಸಾಮಾನ್ಯ ಹವಾಮಾನ ಮುನ್ಸೂಚನೆ.",
    }


def generate_agromet_advisory(
    farm: Dict[str, Any],
    active_crop: Optional[Dict[str, Any]],
    weather_data: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Assemble unified Agrometeorological Risk Advisory for a farm parcel.
    """
    weather_source = weather_data.get("provenance", {}).get("data_source", "live")
    is_stale = bool(weather_data.get("provenance", {}).get("is_stale", False))

    current = weather_data.get("current") or {}
    wind_speed = current.get("wind_speed_kmh")
    current_precip = current.get("precipitation_mm", 0.0)

    # Daily forecast metrics for temperature and rain risks
    daily_list = (weather_data.get("forecast") or {}).get("daily") or []
    first_day = daily_list[0] if daily_list else {}

    t_max = first_day.get("temp_max_c") or current.get("temperature_c")
    t_min = first_day.get("temp_min_c")
    forecast_precip_mm = first_day.get("precipitation_sum_mm", current_precip)
    precip_prob = first_day.get("precipitation_probability_pct")

    # Evaluate spray window
    spray_eval = evaluate_spray_window(
        wind_speed_kmh=wind_speed,
        precip_prob_pct=precip_prob,
        precip_mm=current_precip,
        weather_source=weather_source,
        is_stale=is_stale,
    )

    # Evaluate crop thermal stress
    crop_id = active_crop.get("crop_id") if active_crop else None
    current_stage = active_crop.get("current_stage") if active_crop else None

    stress_eval = evaluate_temperature_stress(
        t_min_c=t_min,
        t_max_c=t_max,
        crop_id=crop_id,
        current_stage=current_stage,
        weather_source=weather_source,
    )

    # Evaluate heavy rain alert
    heavy_rain_eval = evaluate_heavy_rain_risk(
        forecast_precip_mm=forecast_precip_mm,
        precip_prob_pct=precip_prob,
        weather_source=weather_source,
    )

    thresholds_meta = load_agromet_thresholds().get("rule_metadata", {})

    return {
        "farm_id": farm.get("id"),
        "farm_name": farm.get("name", "Farm Parcel"),
        "active_crop": active_crop,
        "weather_summary": {
            "data_source": weather_source,
            "temp_max_c": t_max,
            "temp_min_c": t_min,
            "wind_speed_kmh": wind_speed,
            "precipitation_mm": current_precip,
            "precipitation_probability_pct": precip_prob,
            "is_stale": is_stale,
        },
        "agromet_risks": {
            "spray_window": spray_eval,
            "temperature_stress": stress_eval,
            "heavy_rain_alert": heavy_rain_eval,
        },
        "limitations_en": thresholds_meta.get("limitations", "Advisories are operational decision aids based on regional forecasts. Inspect local canopy microclimate before taking field actions."),
        "limitations_kn": "ಈ ಸಲಹೆಗಳು ಪ್ರಾದೇಶಿಕ ಹವಾಮಾನ ಮುನ್ಸೂಚನೆಯನ್ನು ಆಧರಿಸಿವೆ. ಹೊಲದ ಸ್ಥಳೀಯ ಪರಿಸ್ಥಿತಿಯನ್ನು ಪರಿಶೀಲಿಸಿ ನಿರ್ಧಾರಗಳನ್ನು ತೆಗೆದುಕೊಳ್ಳಿ.",
        "rule_source": thresholds_meta.get("source", "IMD Agromet Advisory Services (AAS)"),
    }
