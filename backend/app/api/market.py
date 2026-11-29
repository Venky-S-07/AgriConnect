"""M5A Market Intelligence API Router.

Endpoints:
  GET /api/v1/farms/{farm_id}/market-prices

Security:
  - JWT authentication via require_active_consent (existing dependency).
  - Tenant ownership: 404 if farm does not belong to the authenticated farmer.
  - DPDP consent: 403 if consent is withdrawn (enforced by require_active_consent).

Invariants:
  - Never fabricates prices. Returns data_provenance='unavailable' on upstream failure.
  - Ranks mandis using verified APMC coordinates (Haversine), falling back to district match, then state-level.
  - Geocoding failure falls back gracefully to state-level results without breaking the endpoint.
  - No irrigation prediction, disease diagnosis, ML forecasting.
  - Mandatory attribution to Agmarknet / data.gov.in in every response.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.clients.agmarknet import ATTRIBUTION, fetch_mandi_prices
from app.clients.nominatim import nominatim_client
from app.core.database import get_db
from app.core.security import require_active_consent
from app.knowledge.catalog import get_crop_by_id
from app.models import CropOnFarm, Farm, Farmer
from app.schemas.market import MandiRecord, MarketPriceResponse, SellVsStoreResult
from app.services.market import (
    compute_sell_vs_store,
    get_agmarknet_commodity,
    get_current_season_name,
    rank_mandis_by_proximity,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Market Intelligence"])

DISCLAIMER_EN = (
    "Prices sourced from Agmarknet via data.gov.in. Provided for decision support only. "
    "Current prices are compared against published government seasonal benchmarks (MSP, FRP, or state price bulletins). "
    "Transport freight, storage rental fees, and future price fluctuations are NOT evaluated. "
    "MSP is a government procurement benchmark and is not guaranteed across all private transactions. "
    "Verify with your local APMC before selling. Not for legal use."
)
DISCLAIMER_KN = (
    "ಬೆಲೆಗಳನ್ನು data.gov.in ಮೂಲಕ Agmarknet ನಿಂದ ಪಡೆಯಲಾಗಿದೆ. ಪ್ರಸ್ತುತ ದರಗಳನ್ನು ಸರ್ಕಾರಿ ಋತುಮಾನ ಮಾರ್ಗಸೂಚಿಗಳೊಂದಿಗೆ (MSP, FRP ಅಥವಾ ಮಾರುಕಟ್ಟೆ ವರದಿ) "
    "ಹೋಲಿಸಲಾಗಿದೆ. ಸಾಗಣೆ ವೆಚ್ಚ, ಗೋದಾಮು ಬಾಡಿಗೆ ಮತ್ತು ಭವಿಷ್ಯದ ಬೆಲೆ ವ್ಯತ್ಯಾಸಗಳನ್ನು ಲೆಕ್ಕಹಾಕಲಾಗಿಲ್ಲ. "
    "ಮಾರಾಟಕ್ಕೂ ಮೊದಲು ನಿಮ್ಮ ಸ್ಥಳೀಯ APMC ನಲ್ಲಿ ದೃಢೀಕರಿಸಿ. ಕಾನೂನು ಉದ್ದೇಶಗಳಿಗೆ ಬಳಸಬಾರದು."
)


@router.get("/farms/{farm_id}/market-prices", response_model=MarketPriceResponse)
async def get_farm_market_prices(
    farm_id: int,
    crop_id: Optional[str] = Query(
        default=None,
        description="Override active crop. Defaults to the farm's current active crop.",
    ),
    current_farmer: Farmer = Depends(require_active_consent),
    db: Session = Depends(get_db),
) -> MarketPriceResponse:
    """
    Return APMC mandi prices ranked by proximity and a transparent comparison against
    seasonal government reference benchmarks for the farm's active crop.

    Strict Invariants:
    - Zero irrigation predictions or watering recommendations.
    - Zero pesticide/chemical recommendations.
    - Verified APMC coordinates used for Haversine distance; unmatched mandis have distance_km=null.
    - Geocoding failure gracefully degrades to state-level results without throwing 500.
    - Returns 'unavailable' provenance on upstream API failure (never 500).
    - Attribution to Directorate of Marketing & Inspection, GoI included in every response.
    """
    # 1. Tenant isolation: farm must belong to authenticated farmer
    farm = (
        db.query(Farm)
        .filter(Farm.id == farm_id, Farm.farmer_id == current_farmer.id)
        .first()
    )
    if not farm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farm parcel not found or access denied.",
        )

    # 2. Resolve crop: use query param override or active crop
    resolved_crop_id = crop_id
    if not resolved_crop_id:
        active_crop = (
            db.query(CropOnFarm)
            .filter(CropOnFarm.farm_id == farm.id, CropOnFarm.is_active == True)
            .first()
        )
        if active_crop:
            resolved_crop_id = active_crop.crop_id

    # 3. Catalog lookup
    crop_meta = get_crop_by_id(resolved_crop_id) if resolved_crop_id else None
    effective_crop_id = resolved_crop_id or "unknown"
    crop_name_en = crop_meta["name_en"] if crop_meta else effective_crop_id.capitalize()
    crop_name_kn = crop_meta.get("name_kn", crop_name_en) if crop_meta else crop_name_en

    # 4. Current season
    now_utc = datetime.now(timezone.utc)
    current_month = now_utc.month
    season = get_current_season_name(current_month)

    # 5. Geocoded district lookup using existing cached M3 Nominatim client
    farm_district: Optional[str] = None
    if farm.latitude is not None and farm.longitude is not None:
        try:
            rev_res = await nominatim_client.reverse_geocode(farm.latitude, farm.longitude)
            if rev_res.resolved and rev_res.district:
                farm_district = rev_res.district
        except Exception as e:
            logger.warning(
                "Reverse geocode lookup failed for farm %d (%s, %s): %s; continuing without district match.",
                farm.id, farm.latitude, farm.longitude, e,
            )

    # 6. Commodity mapping -> fetch prices
    commodity = get_agmarknet_commodity(effective_crop_id) if resolved_crop_id else None
    if commodity:
        raw_records, provenance = await fetch_mandi_prices(
            commodity=commodity,
            state="Karnataka",
        )
    else:
        raw_records, provenance = [], "unavailable"

    # 7. Rank mandis using verified coordinates, district match, then state level
    ranked = rank_mandis_by_proximity(
        records=raw_records,
        farm_lat=farm.latitude,
        farm_lon=farm.longitude,
        farm_district=farm_district,
        max_results=3,
    )

    # 8. Determine modal price for benchmark comparison (from closest/first ranked mandi)
    modal_price: Optional[float] = ranked[0]["modal_price_inr"] if ranked else None

    # 9. Price date from records
    price_date: Optional[str] = ranked[0].get("arrival_date") if ranked else None

    # 10. Current Price vs Seasonal Benchmark comparison
    svs = compute_sell_vs_store(
        crop_id=effective_crop_id,
        modal_price_inr=modal_price,
        current_month=current_month,
    )

    mandi_records = [MandiRecord(**r) for r in ranked]
    sell_vs_store = SellVsStoreResult(
        signal=svs["signal"],
        modal_price_inr=modal_price,
        benchmark_price_low_inr=svs.get("benchmark_price_low_inr"),
        benchmark_price_high_inr=svs.get("benchmark_price_high_inr"),
        seasonal_range_low_inr=svs.get("seasonal_range_low_inr"),
        seasonal_range_high_inr=svs.get("seasonal_range_high_inr"),
        benchmark_type=svs.get("benchmark_type"),
        benchmark_year=svs.get("benchmark_year"),
        reasoning_en=svs["reasoning_en"],
        reasoning_kn=svs["reasoning_kn"],
        reference_source=svs["reference_source"],
    )

    return MarketPriceResponse(
        farm_id=farm.id,
        farm_name=farm.name,
        crop_id=effective_crop_id,
        crop_name_en=crop_name_en,
        crop_name_kn=crop_name_kn,
        current_season=season,
        data_provenance=provenance,
        price_date=price_date,
        farm_district=farm_district,
        nearest_mandis=mandi_records,
        sell_vs_store=sell_vs_store,
        disclaimer_en=DISCLAIMER_EN,
        disclaimer_kn=DISCLAIMER_KN,
        attribution=ATTRIBUTION,
        generated_at_utc=now_utc.isoformat(),
    )
