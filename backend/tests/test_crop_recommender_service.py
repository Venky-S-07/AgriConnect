"""Unit and Logic Tests for Crop Suitability Recommender Service."""

import pytest
from app.services.recommender import (
    get_season_for_month,
    recommend_crops,
    load_crop_suitability_matrix,
)


def test_crop_suitability_matrix_metadata():
    """Verify that crop suitability matrix contains required metadata, rules, and 10 crops."""
    data = load_crop_suitability_matrix()
    assert "rule_metadata" in data
    meta = data["rule_metadata"]
    assert "source" in meta
    assert "units" in meta
    assert "applicability" in meta
    assert "limitations" in meta
    assert "crops" in data
    assert len(data["crops"]) == 10
    assert "seasons" in data
    assert "water_hierarchy" in data


def test_get_season_for_month():
    """Verify standard Indian agro-climatic calendar mapping."""
    # Kharif: June - September (6-9)
    assert get_season_for_month(6) == "kharif"
    assert get_season_for_month(7) == "kharif"
    assert get_season_for_month(8) == "kharif"
    assert get_season_for_month(9) == "kharif"

    # Rabi: October - February (10-12, 1-2)
    assert get_season_for_month(10) == "rabi"
    assert get_season_for_month(11) == "rabi"
    assert get_season_for_month(12) == "rabi"
    assert get_season_for_month(1) == "rabi"
    assert get_season_for_month(2) == "rabi"

    # Summer: March - May (3-5)
    assert get_season_for_month(3) == "summer"
    assert get_season_for_month(4) == "summer"
    assert get_season_for_month(5) == "summer"


def test_recommend_crops_red_soil_limited_water_kharif():
    """Red Soil + Limited Water in Kharif season: Ragi and Groundnut must be highly suitable."""
    res = recommend_crops(
        soil_type="Red Soil",
        water_availability="Limited",
        season="kharif",
    )
    assert res["current_season"] == "kharif"
    recs = res["recommendations"]
    assert len(recs) == 10

    # Ragi check
    ragi = next(r for r in recs if r["crop_id"] == "ragi")
    assert ragi["suitability"] == "HIGHLY_SUITABLE"
    assert "Red Soil" in ragi["reason_en"]
    assert ragi["reason_kn"]

    # Groundnut check
    groundnut = next(r for r in recs if r["crop_id"] == "groundnut")
    assert groundnut["suitability"] == "HIGHLY_SUITABLE"

    # Paddy check: Paddy requires Abundant water -> must be NOT_RECOMMENDED
    paddy = next(r for r in recs if r["crop_id"] == "paddy")
    assert paddy["suitability"] == "NOT_RECOMMENDED"
    assert "water" in paddy["reason_en"].lower() or "abundant" in paddy["reason_en"].lower()

    # Wheat check: Wheat is out of season in Kharif -> must be NOT_RECOMMENDED
    wheat = next(r for r in recs if r["crop_id"] == "wheat")
    assert wheat["suitability"] == "NOT_RECOMMENDED"
    assert "season" in wheat["reason_en"].lower() or "kharif" in wheat["reason_en"].lower()


def test_recommend_crops_black_soil_adequate_water_kharif():
    """Black Soil + Adequate Water in Kharif season: Cotton must be highly suitable; Groundnut unfavorable."""
    res = recommend_crops(
        soil_type="Black Soil",
        water_availability="Adequate",
        season="kharif",
    )
    recs = res["recommendations"]

    # Cotton check
    cotton = next(r for r in recs if r["crop_id"] == "cotton")
    assert cotton["suitability"] == "HIGHLY_SUITABLE"
    assert "Black" in cotton["reason_en"]

    # Groundnut check: Heavy Black Soil is unfavorable for groundnut pegging -> NOT_RECOMMENDED
    groundnut = next(r for r in recs if r["crop_id"] == "groundnut")
    assert groundnut["suitability"] == "NOT_RECOMMENDED"
    assert "soil" in groundnut["reason_en"].lower() or "clay" in groundnut["reason_en"].lower() or "black" in groundnut["reason_en"].lower()


def test_recommend_crops_rabi_season_wheat_and_bengal_gram():
    """In Rabi season with Loam soil: Wheat and Bengal Gram are suitable; Cotton is out of season."""
    res = recommend_crops(
        soil_type="Loam",
        water_availability="Adequate",
        season="rabi",
    )
    recs = res["recommendations"]

    wheat = next(r for r in recs if r["crop_id"] == "wheat")
    assert wheat["suitability"] == "HIGHLY_SUITABLE"

    bengal_gram = next(r for r in recs if r["crop_id"] == "bengal_gram")
    assert bengal_gram["suitability"] == "HIGHLY_SUITABLE"

    # Cotton is not a Rabi crop
    cotton = next(r for r in recs if r["crop_id"] == "cotton")
    assert cotton["suitability"] == "NOT_RECOMMENDED"
    assert "season" in cotton["reason_en"].lower()


def test_recommend_crops_clay_soil_paddy_vs_tomato():
    """Clay soil with abundant water is suitable for Paddy, but unfavorable for Tomato due to wilt risk."""
    res = recommend_crops(
        soil_type="Clay",
        water_availability="Abundant",
        season="kharif",
    )
    recs = res["recommendations"]

    paddy = next(r for r in recs if r["crop_id"] == "paddy")
    assert paddy["suitability"] == "HIGHLY_SUITABLE"

    tomato = next(r for r in recs if r["crop_id"] == "tomato")
    assert tomato["suitability"] == "NOT_RECOMMENDED"
    assert "clay" in tomato["reason_en"].lower() or "drainage" in tomato["reason_en"].lower()


def test_recommend_crops_sorting_order():
    """Verify results are strictly sorted: HIGHLY_SUITABLE first, then MODERATELY_SUITABLE, then NOT_RECOMMENDED."""
    res = recommend_crops(
        soil_type="Red Soil",
        water_availability="Adequate",
        season="kharif",
    )
    recs = res["recommendations"]
    suitabilities = [r["suitability"] for r in recs]

    seen_moderate = False
    seen_not_rec = False
    for s in suitabilities:
        if s == "MODERATELY_SUITABLE":
            seen_moderate = True
        elif s == "NOT_RECOMMENDED":
            seen_not_rec = True
        elif s == "HIGHLY_SUITABLE":
            assert not seen_moderate, "HIGHLY_SUITABLE appeared after MODERATELY_SUITABLE"
            assert not seen_not_rec, "HIGHLY_SUITABLE appeared after NOT_RECOMMENDED"


def test_recommend_crops_missing_inputs_returns_safe_empty_result():
    """Missing or empty soil/water inputs suppress recommendations with a clear disclaimer."""
    res_no_soil = recommend_crops(soil_type="", water_availability="Adequate")
    assert res_no_soil["recommendations"] == []
    assert "Missing soil" in res_no_soil["disclaimer_en"]
    assert res_no_soil["disclaimer_kn"]

    res_no_water = recommend_crops(soil_type="Red Soil", water_availability=None)
    assert res_no_water["recommendations"] == []


def test_recommend_crops_bilingual_reasoning_and_metadata():
    """Every recommendation item must provide English and Kannada reasons and citation metadata."""
    res = recommend_crops(
        soil_type="Red Soil",
        water_availability="Limited",
        season="kharif",
    )
    assert res["rule_source"]
    assert res["limitations_en"]
    assert res["limitations_kn"]

    for rec in res["recommendations"]:
        assert rec["name_en"]
        assert rec["name_kn"]
        assert rec["reason_en"]
        assert rec["reason_kn"]
        assert rec["suitability"] in ("HIGHLY_SUITABLE", "MODERATELY_SUITABLE", "NOT_RECOMMENDED")
