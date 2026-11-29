"""Market Intelligence Service for AgriConnect M5A.

Responsibilities:
  1. Map crop_id -> Agmarknet commodity string.
  2. Rank mandis:
     - Tier 1: Verified APMC coordinate match -> compute Haversine distance and sort ascending (GEO_RANKED).
     - Tier 2: Unverified coordinates matching farm district -> DISTRICT_MATCH (distance_km=None).
     - Tier 3: State-level fallback -> STATE_LEVEL (distance_km=None).
     Never claim arbitrary first records are nearest.
  3. Compare current modal price against seasonal government benchmark (MSP / FRP / State Bulletin).
     Never claim transport, storage cost or profit calculation.

Invariants:
  - Never fabricates prices or recommendations.
  - Returns UNSUPPORTED when reference benchmark data is absent.
  - No ML, no regression, no price forecasting.
  - Irrigation prediction, disease diagnosis permanently excluded.
"""

import json
import logging
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Knowledge base paths
_KB_DIR = Path(__file__).resolve().parent.parent / "knowledge"
_COMMODITY_MAP_PATH = _KB_DIR / "agmarknet_commodity_map.json"
_REFERENCE_PRICES_PATH = _KB_DIR / "mandi_reference_prices.json"
_MANDIS_GEO_PATH = _KB_DIR / "karnataka_mandis_geo.json"

# Module-level caches (loaded once)
_commodity_map: Optional[Dict[str, str]] = None
_reference_prices: Optional[Dict[str, Any]] = None
_mandis_geo: Optional[Dict[str, Any]] = None


def _load_commodity_map() -> Dict[str, str]:
    global _commodity_map
    if _commodity_map is None:
        with open(_COMMODITY_MAP_PATH, "r", encoding="utf-8") as f:
            _commodity_map = json.load(f)
    return _commodity_map


def _load_reference_prices() -> Dict[str, Any]:
    global _reference_prices
    if _reference_prices is None:
        with open(_REFERENCE_PRICES_PATH, "r", encoding="utf-8") as f:
            _reference_prices = json.load(f)
    return _reference_prices


def _load_mandis_geo() -> Dict[str, Any]:
    global _mandis_geo
    if _mandis_geo is None:
        with open(_MANDIS_GEO_PATH, "r", encoding="utf-8") as f:
            _mandis_geo = json.load(f)
    return _mandis_geo


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two GPS coordinates in kilometers."""
    radius_km = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(radius_km * c, 1)


def normalize_mandi_name(name: str) -> str:
    """Normalize market name for deterministic dictionary lookup."""
    clean = re.sub(r"[^a-zA-Z0-9\s]", "", name).lower()
    clean = re.sub(r"\b(apmc|market|yard|subyard|main)\b", "", clean)
    return clean.strip()


def get_agmarknet_commodity(crop_id: str) -> Optional[str]:
    """Return Agmarknet commodity string for a catalog crop_id, or None if unmapped."""
    return _load_commodity_map().get(crop_id)


def get_current_season_name(month: int) -> str:
    """Return season name for a given month (1-12)."""
    if month in (6, 7, 8, 9, 10):
        return "Kharif"
    if month in (11, 12, 1, 2):
        return "Rabi"
    return "Summer"


def rank_mandis_by_proximity(
    records: List[Dict[str, Any]],
    farm_lat: Optional[float] = None,
    farm_lon: Optional[float] = None,
    farm_district: Optional[str] = None,
    max_results: int = 3,
) -> List[Dict[str, Any]]:
    """
    Ranks mandi records using verified APMC coordinates (Haversine) first,
    falling back to district match, then state-level.

    Invariants:
      1. Distance is calculated ONLY if mandi has verified APMC coordinates.
      2. If distance is calculated, proximity_status='GEO_RANKED'.
      3. If no verified coordinates but district matches farm, proximity_status='DISTRICT_MATCH' (distance_km=None).
      4. Otherwise, proximity_status='STATE_LEVEL' (distance_km=None).
      5. Mandis with GEO_RANKED are sorted strictly ascending by distance.
      6. Deduplicates multiple arrival quotes for the same APMC.
    """
    if not records:
        return []

    geo_db = _load_mandis_geo().get("mandis", {})
    normalized_farm_dist = (farm_district or "").strip().lower()

    # Filter only records that have a valid modal price
    valid_records = [r for r in records if r.get("modal_price_inr") is not None]
    if not valid_records:
        return []

    geo_ranked: List[Dict[str, Any]] = []
    district_matched: List[Dict[str, Any]] = []
    state_level: List[Dict[str, Any]] = []

    seen_markets: set = set()

    for r in valid_records:
        market_raw = r.get("market", "")
        norm_key = normalize_mandi_name(market_raw)
        mandi_dist = (r.get("district") or "").strip().lower()

        if norm_key in seen_markets:
            continue
        seen_markets.add(norm_key)

        entry = dict(r)

        # Check for verified coordinate match
        geo_entry = geo_db.get(norm_key)
        if geo_entry and farm_lat is not None and farm_lon is not None:
            dist_km = haversine_distance_km(
                farm_lat, farm_lon, geo_entry["latitude"], geo_entry["longitude"]
            )
            entry["distance_km"] = dist_km
            entry["proximity_status"] = "GEO_RANKED"
            entry["coordinate_provenance"] = geo_entry.get("coordinate_provenance", "verified_apmc_yard_osm")
            geo_ranked.append(entry)
        else:
            entry["distance_km"] = None
            entry["coordinate_provenance"] = None
            if normalized_farm_dist and mandi_dist == normalized_farm_dist:
                entry["proximity_status"] = "DISTRICT_MATCH"
                district_matched.append(entry)
            else:
                entry["proximity_status"] = "STATE_LEVEL"
                state_level.append(entry)

    # Sort verified coordinates strictly by distance
    geo_ranked.sort(key=lambda x: x["distance_km"])

    # Combine: GEO_RANKED first, then DISTRICT_MATCH, then STATE_LEVEL
    combined = geo_ranked + district_matched + state_level
    return combined[:max_results]


# Retain backward-compatible alias for existing tests
def filter_nearest_mandis(
    records: List[Dict[str, Any]],
    farm_district: str = "",
    max_results: int = 3,
) -> List[Dict[str, Any]]:
    return rank_mandis_by_proximity(
        records=records,
        farm_lat=None,
        farm_lon=None,
        farm_district=farm_district,
        max_results=max_results,
    )


def compute_sell_vs_store(
    crop_id: str,
    modal_price_inr: Optional[float],
    current_month: int,
) -> Dict[str, Any]:
    """
    Deterministic comparison: Current Modal Price vs. Seasonal Reference Benchmark.

    Safety Guardrails:
      - Does NOT calculate net profitability.
      - Discloses that storage rental, freight and shelf-life are omitted.
      - Never implies MSP is universally available across all private trades.
    """
    if modal_price_inr is None:
        return {
            "signal": "NO_PRICE_DATA",
            "benchmark_price_low_inr": None,
            "benchmark_price_high_inr": None,
            "seasonal_range_low_inr": None,
            "seasonal_range_high_inr": None,
            "benchmark_type": None,
            "benchmark_year": None,
            "reasoning_en": "No modal price reported from mandis today. Check local rates at your nearest APMC. Storage and transport costs are not evaluated.",
            "reasoning_kn": "ಇಂದು ಮಂಡಿಗಳಲ್ಲಿ ಮಾದರಿ ಬೆಲೆ ದಾಖಲಾಗಿಲ್ಲ. ಸ್ಥಳೀಯ APMC ನಲ್ಲಿ ನೇರ ದರ ವಿಚಾರಿಸಿ. ಸಾಗಣೆ ಮತ್ತು ದಾಸ್ತಾನು ವೆಚ್ಚಗಳನ್ನು ಲೆಕ್ಕಹಾಕಲಾಗಿಲ್ಲ.",
            "reference_source": None,
        }

    ref = _load_reference_prices()
    crop_ref = ref.get(crop_id)
    if not crop_ref:
        return {
            "signal": "UNSUPPORTED",
            "benchmark_price_low_inr": None,
            "benchmark_price_high_inr": None,
            "seasonal_range_low_inr": None,
            "seasonal_range_high_inr": None,
            "benchmark_type": None,
            "benchmark_year": None,
            "reasoning_en": f"No seasonal government price benchmark available for {crop_id}. Current price is displayed for reference only. Transport and storage costs are not evaluated.",
            "reasoning_kn": f"{crop_id} ಬೆಳೆಗೆ ಅಧಿಕೃತ ಋತುಮಾನ ಬೆಲೆ ಮಾರ್ಗಸೂಚಿ ಲಭ್ಯವಿಲ್ಲ. ಪ್ರಸ್ತುತ ಬೆಲೆಯನ್ನು ಮಾಹಿತಿಗಾಗಿ ಮಾತ್ರ ನೀಡಲಾಗಿದೆ. ಸಾಗಣೆ ಮತ್ತು ದಾಸ್ತಾನು ವೆಚ್ಚಗಳನ್ನು ಲೆಕ್ಕಹಾಕಲಾಗಿಲ್ಲ.",
            "reference_source": None,
        }

    season = get_current_season_name(current_month)
    season_data = crop_ref.get("seasons", {}).get(season, {})
    low = season_data.get("benchmark_low_inr")
    high = season_data.get("benchmark_high_inr")
    b_type = season_data.get("benchmark_type")
    b_year = season_data.get("benchmark_year")
    source = season_data.get("source")
    note = season_data.get("note", "")

    if low is None or high is None:
        return {
            "signal": "UNSUPPORTED",
            "benchmark_price_low_inr": None,
            "benchmark_price_high_inr": None,
            "seasonal_range_low_inr": None,
            "seasonal_range_high_inr": None,
            "benchmark_type": b_type,
            "benchmark_year": b_year,
            "reasoning_en": f"No active government price benchmark for {crop_id} in {season} season in Karnataka. {note}".strip(),
            "reasoning_kn": f"ಕರ್ನಾಟಕದಲ್ಲಿ {season} ಋತುವಿನಲ್ಲಿ ಈ ಬೆಳೆಗೆ ಸರ್ಕಾರಿ ಬೆಲೆ ಮಾರ್ಗಸೂಚಿ ಲಭ್ಯವಿಲ್ಲ.",
            "reference_source": source,
        }

    price_str = f"₹{modal_price_inr:,.0f}/q"
    range_str = f"₹{low:,.0f}–₹{high:,.0f}/q"

    # Type label for human explainability
    type_label = {
        "GOVERNMENT_MSP": "Government MSP benchmark",
        "GOVERNMENT_FRP": "Statutory FRP benchmark",
        "STATE_PRICE_BULLETIN": "State marketing board price bulletin",
    }.get(b_type or "", "Government reference benchmark")

    type_label_kn = {
        "GOVERNMENT_MSP": "ಸರ್ಕಾರದ ಬೆಂಬಲ ಬೆಲೆ (MSP)",
        "GOVERNMENT_FRP": "ಕಾನೂನುಬದ್ಧ FRP ದರ",
        "STATE_PRICE_BULLETIN": "ರಾಜ್ಯ ಮಾರುಕಟ್ಟೆ ಮಂಡಳಿ ಬೆಲೆ ವರದಿ",
    }.get(b_type or "", "ಸರ್ಕಾರಿ ಬೆಲೆ ಮಾರ್ಗಸೂಚಿ")

    if modal_price_inr > high:
        signal = "ABOVE_BENCHMARK"
        en = (
            f"Current modal price ({price_str}) is above the seasonal {type_label} ({range_str}, {b_year}). "
            "This reflects current open market trading above the reference baseline. "
            "Note: Storage rental, transport freight, and future price realization are NOT calculated."
        )
        kn = (
            f"ಪ್ರಸ್ತುತ ಮಂಡಿ ಬೆಲೆ ({price_str}) ಋತುಮಾನದ {type_label_kn} ({range_str}, {b_year}) ಗಿಂತ ಅಧಿಕವಾಗಿದೆ. "
            "ಸಾಗಣೆ ವೆಚ್ಚ, ಗೋದಾಮು ಬಾಡಿಗೆ ಮತ್ತು ಭವಿಷ್ಯದ ಬೆಲೆ ಲಾಭದಾಯಕತೆಯನ್ನು ಲೆಕ್ಕಹಾಕಲಾಗಿಲ್ಲ."
        )
    elif modal_price_inr < low:
        signal = "BELOW_BENCHMARK"
        en = (
            f"Current modal price ({price_str}) is below the seasonal {type_label} ({range_str}, {b_year}). "
            "Note: Storage rental, transport freight, and future price realization are NOT calculated."
        )
        kn = (
            f"ಪ್ರಸ್ತುತ ಮಂಡಿ ಬೆಲೆ ({price_str}) ಋತುಮಾನದ {type_label_kn} ({range_str}, {b_year}) ಗಿಂತ ಕಡಿಮೆಯಿದೆ. "
            "ಸಾಗಣೆ ವೆಚ್ಚ, ಗೋದಾಮು ಬಾಡಿಗೆ ಮತ್ತು ಭವಿಷ್ಯದ ಬೆಲೆ ಲಾಭದಾಯಕತೆಯನ್ನು ಲೆಕ್ಕಹಾಕಲಾಗಿಲ್ಲ."
        )
    else:
        signal = "NEAR_BENCHMARK"
        en = (
            f"Current modal price ({price_str}) is within the seasonal {type_label} range ({range_str}, {b_year}). "
            "Note: Storage rental, transport freight, and future price realization are NOT calculated."
        )
        kn = (
            f"ಪ್ರಸ್ತುತ ಮಂಡಿ ಬೆಲೆ ({price_str}) ಋತುಮಾನದ {type_label_kn} ವ್ಯಾಪ್ತಿಯಲ್ಲಿದೆ ({range_str}, {b_year}). "
            "ಸಾಗಣೆ ವೆಚ್ಚ, ಗೋದಾಮು ಬಾಡಿಗೆ ಮತ್ತು ಭವಿಷ್ಯದ ಬೆಲೆ ಲಾಭದಾಯಕತೆಯನ್ನು ಲೆಕ್ಕಹಾಕಲಾಗಿಲ್ಲ."
        )

    if note:
        en += f" Note: {note}"

    return {
        "signal": signal,
        "benchmark_price_low_inr": low,
        "benchmark_price_high_inr": high,
        "seasonal_range_low_inr": low,
        "seasonal_range_high_inr": high,
        "benchmark_type": b_type,
        "benchmark_year": b_year,
        "reasoning_en": en,
        "reasoning_kn": kn,
        "reference_source": source,
    }
