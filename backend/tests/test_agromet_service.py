"""Unit and Integration Tests for Agromet Weather-Risk Service."""

import pytest
from app.services.agromet import (
    evaluate_spray_window,
    evaluate_temperature_stress,
    evaluate_heavy_rain_risk,
    generate_agromet_advisory,
    load_agromet_thresholds,
)


def test_agromet_thresholds_schema_and_metadata():
    """Verify that knowledge base thresholds contain mandatory metadata, units, and limitations."""
    data = load_agromet_thresholds()
    assert "rule_metadata" in data
    meta = data["rule_metadata"]
    assert "source" in meta
    assert "units" in meta
    assert "applicability" in meta
    assert "limitations" in meta
    assert "no chemical products" in meta["limitations"].lower()
    assert "spray_window" in data
    assert "heavy_rain_alert" in data
    assert "crop_thermal_thresholds" in data


# --- Spray Window Tests ---

def test_spray_window_favorable():
    """Light winds and low rain risk produce FAVORABLE status."""
    res = evaluate_spray_window(
        wind_speed_kmh=10.0,
        precip_prob_pct=10.0,
        precip_mm=0.0,
        weather_source="live",
    )
    assert res["status"] == "FAVORABLE"
    assert "Favorable" in res["recommendation_en"]
    assert res["safety_disclaimer_en"]
    assert "Does NOT recommend any chemical" in res["safety_disclaimer_en"]
    assert res["factors"]["wind_status"] == "FAVORABLE"
    assert res["factors"]["rain_status"] == "FAVORABLE"


def test_spray_window_boundary_favorable():
    """Exact boundary conditions for favorable spray window."""
    res = evaluate_spray_window(
        wind_speed_kmh=15.0,
        precip_prob_pct=30.0,
        precip_mm=0.0,
        weather_source="live",
    )
    assert res["status"] == "FAVORABLE"


def test_spray_window_caution_wind():
    """Moderate wind (15-25 km/h) triggers CAUTION status."""
    res = evaluate_spray_window(
        wind_speed_kmh=18.5,
        precip_prob_pct=10.0,
        precip_mm=0.0,
        weather_source="live",
    )
    assert res["status"] == "CAUTION"
    assert res["factors"]["wind_status"] == "CAUTION"
    assert "drift" in res["recommendation_en"].lower()


def test_spray_window_caution_rain():
    """Moderate rain probability (30-60%) triggers CAUTION status."""
    res = evaluate_spray_window(
        wind_speed_kmh=10.0,
        precip_prob_pct=45.0,
        precip_mm=0.0,
        weather_source="live",
    )
    assert res["status"] == "CAUTION"
    assert res["factors"]["rain_status"] == "CAUTION"
    assert "wash-off" in res["recommendation_en"].lower()


def test_spray_window_unfavorable_high_wind():
    """High wind (>25 km/h) triggers UNFAVORABLE status."""
    res = evaluate_spray_window(
        wind_speed_kmh=28.0,
        precip_prob_pct=5.0,
        precip_mm=0.0,
        weather_source="live",
    )
    assert res["status"] == "UNFAVORABLE"
    assert res["factors"]["wind_status"] == "UNFAVORABLE"
    assert "DO NOT SPRAY" in res["recommendation_en"]


def test_spray_window_unfavorable_high_rain():
    """High rain probability (>60%) or active rainfall triggers UNFAVORABLE status."""
    res = evaluate_spray_window(
        wind_speed_kmh=8.0,
        precip_prob_pct=75.0,
        precip_mm=3.5,
        weather_source="live",
    )
    assert res["status"] == "UNFAVORABLE"
    assert res["factors"]["rain_status"] == "UNFAVORABLE"
    assert "DO NOT SPRAY" in res["recommendation_en"]


def test_spray_window_unsupported_on_missing_or_normals_data():
    """Spray window is suppressed (UNSUPPORTED) when live weather is missing or based on normals."""
    res_none = evaluate_spray_window(wind_speed_kmh=None, precip_prob_pct=None)
    assert res_none["status"] == "UNSUPPORTED"
    assert "unavailable" in res_none["recommendation_en"].lower()

    res_normals = evaluate_spray_window(
        wind_speed_kmh=10.0,
        precip_prob_pct=10.0,
        weather_source="climatological_normals",
    )
    assert res_normals["status"] == "UNSUPPORTED"

    res_unavail = evaluate_spray_window(
        wind_speed_kmh=10.0,
        precip_prob_pct=10.0,
        weather_source="unavailable",
    )
    assert res_unavail["status"] == "UNSUPPORTED"


def test_spray_window_stale_cache_warning():
    """Stale cache triggers an explicit notice about rapidly changing conditions."""
    res = evaluate_spray_window(
        wind_speed_kmh=10.0,
        precip_prob_pct=10.0,
        weather_source="stale_cache",
        is_stale=True,
    )
    assert res["status"] == "FAVORABLE"
    assert res["is_stale"] is True
    assert "cache" in res["recommendation_en"].lower()
    assert "ಹಳೆಯದಾಗಿದೆ" in res["recommendation_kn"]


# --- Temperature Stress Tests ---

def test_temperature_stress_normal():
    """Temperatures in the optimal band return NORMAL status."""
    res = evaluate_temperature_stress(
        t_min_c=20.0,
        t_max_c=28.0,
        crop_id="tomato",
        current_stage="VEGETATIVE",
        weather_source="live",
    )
    assert res["status"] == "NORMAL"
    assert "acceptable" in res["stress_note_en"]


def test_temperature_stress_heat_warning_tomato():
    """Max temperature exceeding threshold triggers HEAT_STRESS_WARNING with crop-specific flower note."""
    res = evaluate_temperature_stress(
        t_min_c=24.0,
        t_max_c=36.5,
        crop_id="tomato",
        current_stage="FLOWERING",
        weather_source="live",
    )
    assert res["status"] == "HEAT_STRESS_WARNING"
    assert res["is_sensitive_stage"] is True
    assert "flower drop" in res["stress_note_en"]
    assert "ಹೂವುಗಳು ಉದುರುತ್ತವೆ" in res["stress_note_kn"]


def test_temperature_stress_cold_warning_tomato():
    """Min temperature below threshold triggers COLD_STRESS_WARNING."""
    res = evaluate_temperature_stress(
        t_min_c=9.0,
        t_max_c=24.0,
        crop_id="tomato",
        current_stage="VEGETATIVE",
        weather_source="live",
    )
    assert res["status"] == "COLD_STRESS_WARNING"
    assert "12°C" in res["stress_note_en"]


def test_temperature_stress_uncatalogued_crop_fallback():
    """Uncatalogued crop gracefully falls back to default crop baseline with provisional notice."""
    res = evaluate_temperature_stress(
        t_min_c=8.0,
        t_max_c=25.0,
        crop_id="dragonfruit",
        current_stage="SOWING",
        weather_source="live",
    )
    assert res["status"] == "COLD_STRESS_WARNING"
    assert res["is_provisional"] is True
    assert "uncatalogued" in res["limitations_en"].lower()


def test_temperature_stress_unsupported_on_unavailable():
    """Suppresses temperature stress when weather is unavailable."""
    res = evaluate_temperature_stress(
        t_min_c=None,
        t_max_c=None,
        crop_id="ragi",
        weather_source="unavailable",
    )
    assert res["status"] == "UNSUPPORTED"


# --- Heavy Rain Risk Tests ---

def test_heavy_rain_risk_active():
    """High forecast precipitation activates heavy rain alert."""
    res = evaluate_heavy_rain_risk(
        forecast_precip_mm=14.0,
        precip_prob_pct=70.0,
        weather_source="live",
    )
    assert res["active"] is True
    assert res["status"] == "ACTIVE_ALERT"
    assert "drainage" in res["warning_en"].lower()
    assert "ಬಸಿಗಾಲುವೆಗಳನ್ನು" in res["warning_kn"]


def test_heavy_rain_risk_inactive_under_normal_conditions():
    """Low precipitation forecast returns inactive alert."""
    res = evaluate_heavy_rain_risk(
        forecast_precip_mm=1.0,
        precip_prob_pct=20.0,
        weather_source="live",
    )
    assert res["active"] is False
    assert res["status"] == "NO_ALERT"


def test_heavy_rain_risk_unsupported_on_unavailable():
    """Suppresses heavy rain alert when forecast is unavailable."""
    res = evaluate_heavy_rain_risk(
        forecast_precip_mm=None,
        precip_prob_pct=None,
        weather_source="unavailable",
    )
    assert res["active"] is False
    assert res["status"] == "UNSUPPORTED"


# --- Unified Advisory Integration ---

def test_generate_agromet_advisory_assembly():
    """Verify unified advisory assembly combines farm, crop, and all risk assessments."""
    farm = {"id": 1, "name": "East Field"}
    active_crop = {"crop_id": "ragi", "current_stage": "FLOWERING"}
    weather = {
        "provenance": {"data_source": "live", "is_stale": False},
        "current": {"wind_speed_kmh": 12.0, "temperature_c": 28.0, "precipitation_mm": 0.0},
        "forecast": {
            "daily": [
                {
                    "temp_max_c": 31.0,
                    "temp_min_c": 20.0,
                    "precipitation_sum_mm": 0.0,
                    "precipitation_probability_pct": 10.0,
                }
            ]
        },
    }

    advisory = generate_agromet_advisory(farm, active_crop, weather)
    assert advisory["farm_id"] == 1
    assert advisory["farm_name"] == "East Field"
    assert advisory["active_crop"]["crop_id"] == "ragi"
    assert advisory["agromet_risks"]["spray_window"]["status"] == "FAVORABLE"
    assert advisory["agromet_risks"]["temperature_stress"]["status"] == "NORMAL"
    assert advisory["agromet_risks"]["heavy_rain_alert"]["active"] is False
    assert advisory["rule_source"]
    assert advisory["limitations_en"]
