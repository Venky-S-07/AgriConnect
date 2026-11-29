"""Crop Suitability Recommender Service for AgriConnect.

Implements deterministic, rule-based crop recommendation matching a farm parcel's
soil texture, water availability tier, and agro-climatic season against verified
ICAR agronomic guidelines.

Strict Invariants:
1. Zero ML models or statistical heuristics; purely deterministic rule evaluation.
2. Zero irrigation predictions or watering quantity calculations.
3. Every recommendation explains its explicit reasoning and exclusions (unfavorable soils,
   insufficient water, or wrong season).
4. Bilingual English and Kannada support for all outputs.
5. Discloses all agronomic limitations and regional applicability.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

SUITABILITY_PATH = Path(__file__).resolve().parent.parent / "knowledge" / "crop_suitability.json"

_SUITABILITY_CACHE: Optional[Dict[str, Any]] = None


def load_crop_suitability_matrix() -> Dict[str, Any]:
    """Load crop suitability matrix from JSON with caching."""
    global _SUITABILITY_CACHE
    if _SUITABILITY_CACHE is None:
        if not SUITABILITY_PATH.exists():
            raise FileNotFoundError(f"Crop suitability matrix not found at {SUITABILITY_PATH}")
        with open(SUITABILITY_PATH, "r", encoding="utf-8") as f:
            _SUITABILITY_CACHE = json.load(f)
    return _SUITABILITY_CACHE


def get_season_for_month(month: Optional[int] = None) -> str:
    """
    Resolve agro-climatic season from calendar month (1-12).
    Standard Indian Agro-Climatic Seasons:
    - Kharif (Southwest Monsoon): June to September (6-9), extending into early October (10)
    - Rabi (Post-Monsoon / Winter): October to February (10-12, 1-2)
    - Summer (Zaid / Pre-Monsoon): March to May (3-5)
    """
    if month is None:
        month = datetime.now(timezone.utc).month

    if month in (6, 7, 8, 9):
        return "kharif"
    elif month in (10, 11, 12, 1, 2):
        return "rabi"
    elif month in (3, 4, 5):
        return "summer"
    return "kharif"


def evaluate_single_crop_suitability(
    crop_def: Dict[str, Any],
    soil_type: str,
    water_availability: str,
    season: str,
    water_hierarchy: Dict[str, int],
) -> Dict[str, Any]:
    """
    Deterministically evaluate a single crop's suitability for given farm conditions.
    """
    crop_id = crop_def["crop_id"]
    name_en = crop_def["name_en"]
    name_kn = crop_def["name_kn"]
    suitable_seasons = [s.lower() for s in crop_def.get("suitable_seasons", [])]
    optimal_soils = crop_def.get("optimal_soils", [])
    tolerated_soils = crop_def.get("tolerated_soils", [])
    unfavorable_soils = crop_def.get("unfavorable_soils", [])
    min_water_tier = crop_def.get("min_water_tier", "Scarce")
    optimal_water_tiers = crop_def.get("optimal_water_tiers", [])
    reasons = crop_def.get("reasons", {})

    farm_water_rank = water_hierarchy.get(water_availability, 1)
    min_water_rank = water_hierarchy.get(min_water_tier, 1)

    # 1. Season check
    season_match = season.lower() in suitable_seasons

    # 2. Soil check
    is_optimal_soil = soil_type in optimal_soils
    is_tolerated_soil = soil_type in tolerated_soils
    is_unfavorable_soil = soil_type in unfavorable_soils
    is_unverified_soil = not (is_optimal_soil or is_tolerated_soil or is_unfavorable_soil)

    # 3. Water check
    farm_water_rank = water_hierarchy.get(water_availability, 1)
    min_water_rank = water_hierarchy.get(min_water_tier, 1)
    water_sufficient = farm_water_rank >= min_water_rank
    is_optimal_water = water_availability in optimal_water_tiers

    # Classification logic: Unverified Soil -> Season -> Unfavorable Soil -> Water -> Suitability
    if is_unverified_soil:
        suitability = "NOT_RECOMMENDED"
        reason_en = f"{name_en} has unverified soil performance in {soil_type}."
        reason_kn = f"{name_kn} ಬೆಳೆಗೆ {soil_type} ಮಣ್ಣಿನಲ್ಲಿ ಸೂಕ್ತತೆ ದೃಢಪಟ್ಟಿಲ್ಲ."
        if not season_match:
            reason_en += f" Additionally, {season.capitalize()} season is out of cycle for {name_en}."
            reason_kn += f" ಅಲ್ಲದೆ, ಪ್ರಸ್ತುತ ಹಂಗಾಮು ({season}) {name_kn} ಬೆಳೆಗೆ ಪ್ರಶಸ್ತವಲ್ಲ."
    elif not season_match:
        suitability = "NOT_RECOMMENDED"
        exclusion_reason = reasons.get("unfavorable_season", {})
        reason_en = exclusion_reason.get("en", f"The current season ({season.capitalize()}) is out of cycle for {name_en}.")
        reason_kn = exclusion_reason.get("kn", f"ಪ್ರಸ್ತುತ ಹಂಗಾಮು ({season}) {name_kn} ಬೆಳೆಗೆ ಪ್ರಶಸ್ತವಲ್ಲ.")
    elif is_unfavorable_soil:
        suitability = "NOT_RECOMMENDED"
        exclusion_reason = reasons.get("unfavorable_soil", {})
        reason_en = exclusion_reason.get("en", f"{soil_type} is unfavorable for {name_en}.")
        reason_kn = exclusion_reason.get("kn", f"{soil_type} {name_kn} ಬೆಳೆಗೆ ಸೂಕ್ತವಲ್ಲ.")
    elif not water_sufficient:
        suitability = "NOT_RECOMMENDED"
        exclusion_reason = reasons.get("unfavorable_water", {})
        reason_en = exclusion_reason.get("en", f"Water availability '{water_availability}' is below the minimum required tier for {name_en}.")
        reason_kn = exclusion_reason.get("kn", f"ನೀರಿನ ಲಭ್ಯತೆ '{water_availability}' {name_kn} ಬೆಳೆಯ ಕನಿಷ್ಠ ಅಗತ್ಯಕ್ಕಿಂತ ಕಡಿಮೆಯಿದೆ.")
    elif is_optimal_soil and is_optimal_water:
        suitability = "HIGHLY_SUITABLE"
        rec_reason = reasons.get("highly_suitable", {})
        reason_en = rec_reason.get("en", f"{name_en} is highly recommended for {soil_type} with {water_availability} water in {season.capitalize()} season.")
        reason_kn = rec_reason.get("kn", f"{name_kn} ಬೆಳೆಯು {soil_type} ಮತ್ತು {water_availability} ನೀರಿನ ಲಭ್ಯತೆಗೆ ಅತ್ಯಂತ ಸೂಕ್ತವಾಗಿದೆ.")
    elif is_optimal_soil or is_tolerated_soil:
        suitability = "MODERATELY_SUITABLE"
        rec_reason = reasons.get("moderately_suitable", {})
        reason_en = rec_reason.get("en", f"{name_en} is suitable with supplementary management for {soil_type} in {season.capitalize()} season.")
        reason_kn = rec_reason.get("kn", f"{name_kn} ಬೆಳೆಯು {soil_type} ಮಣ್ಣಿನಲ್ಲಿ ಪೂರಕ ನಿರ್ವಹಣೆಯೊಂದಿಗೆ ಸಾಧಾರಣವಾಗಿ ಸೂಕ್ತವಾಗಿದೆ.")
    else:
        # Fallback if any unclassified condition
        suitability = "NOT_RECOMMENDED"
        reason_en = f"{name_en} has unverified soil performance in {soil_type}."
        reason_kn = f"{name_kn} ಬೆಳೆಗೆ {soil_type} ಮಣ್ಣಿನಲ್ಲಿ ಸೂಕ್ತತೆ ದೃಢಪಟ್ಟಿಲ್ಲ."

    return {
        "crop_id": crop_id,
        "name_en": name_en,
        "name_kn": name_kn,
        "suitability": suitability,
        "reason_en": reason_en,
        "reason_kn": reason_kn,
        "criteria": {
            "season_match": season_match,
            "soil_suitability": "OPTIMAL" if is_optimal_soil else ("TOLERATED" if is_tolerated_soil else ("UNFAVORABLE" if is_unfavorable_soil else "UNVERIFIED")),
            "water_sufficient": water_sufficient,
        },
    }


def recommend_crops(
    soil_type: Optional[str],
    water_availability: Optional[str],
    month: Optional[int] = None,
    season: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate deterministic crop suitability recommendations for a farm parcel.

    Sorts crops: HIGHLY_SUITABLE first, then MODERATELY_SUITABLE, then NOT_RECOMMENDED.
    """
    matrix = load_crop_suitability_matrix()
    rule_meta = matrix.get("rule_metadata", {})
    crops_catalog = matrix.get("crops", [])
    water_hierarchy = matrix.get("water_hierarchy", {
        "Scarce": 1,
        "Limited": 2,
        "Adequate": 3,
        "Abundant": 4,
    })

    # Validate inputs
    clean_soil = (soil_type or "").strip()
    clean_water = (water_availability or "").strip()

    if not clean_soil or not clean_water:
        return {
            "current_season": get_season_for_month(month),
            "soil_type": clean_soil,
            "water_availability": clean_water,
            "recommendations": [],
            "disclaimer_en": "Missing soil texture or water availability. Cannot determine crop suitability without parcel parameters.",
            "disclaimer_kn": "ಮಣ್ಣಿನ ವಿಧ ಅಥವಾ ನೀರಿನ ಲಭ್ಯತೆಯ ಮಾಹಿತಿ ಇಲ್ಲದ್ದರಿಂದ ಬೆಳೆ ಶಿಫಾರಸು ನೀಡಲು ಸಾಧ್ಯವಿಲ್ಲ.",
            "limitations_en": rule_meta.get("limitations", ""),
            "limitations_kn": "ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರದಲ್ಲಿ ಮಣ್ಣು ಮತ್ತು ನೀರಿನ ಪರೀಕ್ಷೆ ನಡೆಸಿ ಬೆಳೆ ನಿರ್ಧರಿಸಿ.",
            "rule_source": rule_meta.get("source", "ICAR Agronomic Package of Practices"),
        }

    # Resolve season
    resolved_season = (season.lower() if season else get_season_for_month(month))
    season_info = matrix.get("seasons", {}).get(resolved_season, {
        "name_en": resolved_season.capitalize(),
        "name_kn": resolved_season,
    })

    results: List[Dict[str, Any]] = []
    for crop_def in crops_catalog:
        eval_result = evaluate_single_crop_suitability(
            crop_def=crop_def,
            soil_type=clean_soil,
            water_availability=clean_water,
            season=resolved_season,
            water_hierarchy=water_hierarchy,
        )
        results.append(eval_result)

    # Sort results deterministically: HIGHLY_SUITABLE -> MODERATELY_SUITABLE -> NOT_RECOMMENDED, then by name
    priority_map = {
        "HIGHLY_SUITABLE": 1,
        "MODERATELY_SUITABLE": 2,
        "NOT_RECOMMENDED": 3,
    }
    results.sort(key=lambda x: (priority_map.get(x["suitability"], 4), x["name_en"]))

    # Check if soil type is recognized in regional catalog
    all_catalog_soils = {
        s for c in crops_catalog for k in ("optimal_soils", "tolerated_soils", "unfavorable_soils") for s in c.get(k, [])
    }
    is_soil_catalogued = clean_soil in all_catalog_soils

    if not is_soil_catalogued:
        disclaimer_en = (
            f"Soil type '{clean_soil}' is unrecognized in the regional agronomic catalog. "
            f"Soil performance is unverified, and all crop recommendations are constrained accordingly. "
            f"Consult your local Raitha Samparka Kendra (RSK) or KVK for site-specific guidance."
        )
        disclaimer_kn = (
            f"'{clean_soil}' ಮಣ್ಣಿನ ವಿಧವು ಪ್ರಾದೇಶಿಕ ಕೃಷಿ ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ. "
            f"ಮಣ್ಣಿನ ಕಾರ್ಯಕ್ಷಮತೆ ದೃಢಪಟ್ಟಿಲ್ಲವಾದ್ದರಿಂದ ಬೆಳೆ ಶಿಫಾರಸುಗಳನ್ನು ನಿರ್ಬಂಧಿಸಲಾಗಿದೆ. "
            f"ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರದಲ್ಲಿ ಮಣ್ಣು ಪರೀಕ್ಷೆ ನಡೆಸಿ ಸಲಹೆ ಪಡೆಯಿರಿ."
        )
    else:
        disclaimer_en = "Recommendations are based on regional ICAR agronomic suitability matrices. Local microclimates, drainage, and market access should be verified."
        disclaimer_kn = "ಈ ಶಿಫಾರಸುಗಳು ಪ್ರಾದೇಶಿಕ ಕೃಷಿ ಸಂಶೋಧನಾ ಮಾರ್ಗಸೂಚಿಗಳನ್ನು ಆಧರಿಸಿವೆ. ಸ್ಥಳೀಯ ಹವಾಗುಣ, ಬಸಿಗಾಲುವೆ ಮತ್ತು ಮಾರುಕಟ್ಟೆ ಅವಕಾಶಗಳನ್ನು ಗಮನಿಸಿ ಬೆಳೆ ಆಯ್ಕೆ ಮಾಡಿ."

    return {
        "current_season": resolved_season,
        "season_name_en": season_info.get("name_en"),
        "season_name_kn": season_info.get("name_kn"),
        "soil_type": clean_soil,
        "water_availability": clean_water,
        "recommendations": results,
        "disclaimer_en": disclaimer_en,
        "disclaimer_kn": disclaimer_kn,
        "limitations_en": rule_meta.get("limitations", ""),
        "limitations_kn": "ಸ್ಥಳೀಯ ಕೃಷಿ ಅಧಿಕಾರಿಗಳು ಅಥವಾ ಕೆವಿಕೆ ತಜ್ಞರೊಂದಿಗೆ ಸಮಾಲೋಚಿಸಿ ಅಂತಿಮ ನಿರ್ಧಾರ ಕೈಗೊಳ್ಳಿ.",
        "rule_source": rule_meta.get("source", "ICAR Agronomic Package of Practices"),
    }
