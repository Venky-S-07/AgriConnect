"""Unit tests for Market Intelligence service, geographic ranking, and seasonal benchmarks."""

import pytest
from app.services.market import (
    compute_sell_vs_store,
    filter_nearest_mandis,
    get_agmarknet_commodity,
    get_current_season_name,
    haversine_distance_km,
    normalize_mandi_name,
    rank_mandis_by_proximity,
)


def test_commodity_mapping():
    # Verify all 10 catalog crops are mapped correctly
    expected_crops = [
        ("tomato", "Tomato"),
        ("ragi", "Ragi"),
        ("maize", "Maize"),
        ("paddy", "Paddy"),
        ("groundnut", "Groundnut"),
        ("cotton", "Cotton"),
        ("onion", "Onion"),
        ("wheat", "Wheat"),
        ("bengal_gram", "Gram"),
        ("sugarcane", "Sugarcane"),
    ]
    for crop_id, commodity in expected_crops:
        assert get_agmarknet_commodity(crop_id) == commodity

    # Unmapped crop
    assert get_agmarknet_commodity("dragonfruit") is None


def test_season_determination():
    assert get_current_season_name(7) == "Kharif"
    assert get_current_season_name(10) == "Kharif"
    assert get_current_season_name(12) == "Rabi"
    assert get_current_season_name(1) == "Rabi"
    assert get_current_season_name(4) == "Summer"


def test_haversine_distance_calculation():
    # Bangalore (13.0243, 77.5457) to Kolar (13.1367, 78.1292) ~ 64.4 km
    dist = haversine_distance_km(13.0243, 77.5457, 13.1367, 78.1292)
    assert 60.0 < dist < 70.0


def test_normalize_mandi_name():
    assert normalize_mandi_name("Kolar APMC Market Yard") == "kolar"
    assert normalize_mandi_name("Yeshwanthpur (Main)") == "yeshwanthpur"
    assert normalize_mandi_name("Hubli-Amargol APMC") == "hubliamargol"


def test_rank_mandis_by_proximity_geo_ranked():
    # Farm near Kolar (13.1332, 78.1254)
    records = [
        {"market": "Mandya", "district": "Mandya", "modal_price_inr": 1500.0},
        {"market": "Kolar", "district": "Kolar", "modal_price_inr": 1600.0},
        {"market": "Yeshwanthpur", "district": "Bangalore Urban", "modal_price_inr": 1700.0},
    ]
    ranked = rank_mandis_by_proximity(
        records,
        farm_lat=13.1332,
        farm_lon=78.1254,
        farm_district="Kolar",
        max_results=3,
    )
    assert len(ranked) == 3
    # Kolar has verified coordinates and is < 1 km away
    assert ranked[0]["market"] == "Kolar"
    assert ranked[0]["proximity_status"] == "GEO_RANKED"
    assert ranked[0]["distance_km"] is not None
    assert ranked[0]["distance_km"] < 2.0
    assert ranked[0]["coordinate_provenance"] == "verified_apmc_yard_osm"

    # Yeshwanthpur (~64 km) should come before Mandya (~150 km)
    assert ranked[1]["market"] == "Yeshwanthpur"
    assert ranked[1]["proximity_status"] == "GEO_RANKED"
    assert ranked[1]["distance_km"] < ranked[2]["distance_km"]


def test_rank_mandis_unverified_coordinates_fallback():
    # Mandis without verified coordinates
    records = [
        {"market": "Srinivaspur", "district": "Kolar", "modal_price_inr": 1400.0},
        {"market": "Channapatna", "district": "Ramanagara", "modal_price_inr": 1500.0},
    ]
    # Farm in Kolar
    ranked = rank_mandis_by_proximity(
        records,
        farm_lat=13.1332,
        farm_lon=78.1254,
        farm_district="Kolar",
        max_results=3,
    )
    assert len(ranked) == 2
    # Srinivaspur matches Kolar district -> DISTRICT_MATCH, distance_km=None
    assert ranked[0]["market"] == "Srinivaspur"
    assert ranked[0]["proximity_status"] == "DISTRICT_MATCH"
    assert ranked[0]["distance_km"] is None

    # Channapatna in different district -> STATE_LEVEL, distance_km=None
    assert ranked[1]["market"] == "Channapatna"
    assert ranked[1]["proximity_status"] == "STATE_LEVEL"
    assert ranked[1]["distance_km"] is None


def test_compute_sell_vs_store_signals():
    # Tomato in July (Kharif, low: 400, high: 1200, STATE_PRICE_BULLETIN)
    # Above
    res_above = compute_sell_vs_store("tomato", 1500.0, current_month=7)
    assert res_above["signal"] == "ABOVE_BENCHMARK"
    assert res_above["benchmark_price_low_inr"] == 400.0
    assert res_above["benchmark_price_high_inr"] == 1200.0
    assert res_above["benchmark_type"] == "STATE_PRICE_BULLETIN"
    assert "NOT calculated" in res_above["reasoning_en"]

    # Near / Within
    res_within = compute_sell_vs_store("tomato", 800.0, current_month=7)
    assert res_within["signal"] == "NEAR_BENCHMARK"

    # Below
    res_below = compute_sell_vs_store("tomato", 300.0, current_month=7)
    assert res_below["signal"] == "BELOW_BENCHMARK"

    # Missing price
    res_no_price = compute_sell_vs_store("tomato", None, current_month=7)
    assert res_no_price["signal"] == "NO_PRICE_DATA"

    # Unmapped crop
    res_unsupported = compute_sell_vs_store("dragonfruit", 1000.0, current_month=7)
    assert res_unsupported["signal"] == "UNSUPPORTED"


def test_ragi_msp_benchmark_metadata():
    # Ragi in Kharif is GOVERNMENT_MSP 2023-24
    res = compute_sell_vs_store("ragi", 3500.0, current_month=7)
    assert res["signal"] == "NEAR_BENCHMARK"
    assert res["benchmark_type"] == "GOVERNMENT_MSP"
    assert res["benchmark_year"] == "2023-24"
    assert res["benchmark_price_high_inr"] == 3846.0


def test_sugarcane_frp_benchmark_metadata():
    # Sugarcane is GOVERNMENT_FRP 2023-24
    res = compute_sell_vs_store("sugarcane", 315.0, current_month=11)
    assert res["signal"] == "NEAR_BENCHMARK"
    assert res["benchmark_type"] == "GOVERNMENT_FRP"
    assert res["benchmark_year"] == "2023-24"
    assert res["benchmark_price_high_inr"] == 315.0
