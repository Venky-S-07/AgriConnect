"""Agrometeorological Advisory and Crop Suitability API Router.

Endpoints:
- GET /api/v1/farms/{farm_id}/advisory
- GET /api/v1/farms/{farm_id}/crop-suitability
- GET /api/v1/farms/{farm_id}/crop-recommendations (alias)
"""

from datetime import date, datetime, timezone
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.weather import get_weather_client
from app.clients.open_meteo import OpenMeteoClient
from app.core.database import get_db
from app.core.security import require_active_consent
from app.knowledge.catalog import get_crop_by_id
from app.models import CropOnFarm, Farm, Farmer
from app.schemas.advisory import (
    AdvisoryActiveCrop,
    CropSuitabilityResponse,
    FarmAdvisoryResponse,
)
from app.schemas.weather import ActiveCropContext
from app.services.agromet import generate_agromet_advisory
from app.services.recommender import recommend_crops

router = APIRouter(tags=["Advisory & Recommender"])


@router.get("/farms/{farm_id}/advisory", response_model=FarmAdvisoryResponse)
async def get_farm_agromet_advisory(
    farm_id: int,
    current_farmer: Farmer = Depends(require_active_consent),
    db: Session = Depends(get_db),
    weather_client: OpenMeteoClient = Depends(get_weather_client),
) -> FarmAdvisoryResponse:
    """
    Retrieve deterministic agrometeorological weather-risk advisory for a farm parcel.

    Evaluates:
    - Operational spray window (wind drift and precipitation wash-off risks).
    - Crop thermal stress (heat and cold tolerance bounds).
    - Heavy rainfall alert (drainage protection and chemical wash-off suspension).

    Strict Invariants:
    - Zero irrigation predictions or watering recommendations.
    - Zero pesticide/chemical recommendations, product names, or dosages.
    - Suppresses evaluations ('UNSUPPORTED') when weather evidence is insufficient.
    - DPDP general consent and parcel tenant ownership strictly enforced.
    """
    # 1. Farm ownership and tenant isolation
    farm = (
        db.query(Farm)
        .filter(Farm.id == farm_id, Farm.farmer_id == current_farmer.id)
        .first()
    )
    if not farm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farm parcel not found or access denied",
        )

    # 2. Coordinate validation
    if farm.latitude is None or farm.longitude is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Farm coordinates not configured. Please update farm location.",
        )

    # 3. Active Crop Context lookup
    active_crop_rec = (
        db.query(CropOnFarm)
        .filter(CropOnFarm.farm_id == farm.id, CropOnFarm.is_active == True)
        .first()
    )
    active_crop_dict: Optional[Dict[str, Any]] = None
    weather_active_crop: Optional[ActiveCropContext] = None

    if active_crop_rec:
        crop_info = get_crop_by_id(active_crop_rec.crop_id)
        crop_name_en = crop_info.get("name_en", active_crop_rec.crop_id) if crop_info else active_crop_rec.crop_id
        crop_name_kn = crop_info.get("name_kn", active_crop_rec.crop_id) if crop_info else active_crop_rec.crop_id
        sowing_str = active_crop_rec.sowing_date.isoformat() if active_crop_rec.sowing_date else None
        days_elapsed = (date.today() - active_crop_rec.sowing_date).days if active_crop_rec.sowing_date else None

        active_crop_dict = {
            "crop_id": active_crop_rec.crop_id,
            "crop_name_en": crop_name_en,
            "crop_name_kn": crop_name_kn,
            "current_stage": active_crop_rec.current_stage,
            "sowing_date": sowing_str,
            "days_elapsed": days_elapsed,
        }
        weather_active_crop = ActiveCropContext(
            crop_id=active_crop_rec.crop_id,
            crop_name_en=crop_name_en,
            crop_name_kn=crop_name_kn,
            current_stage=active_crop_rec.current_stage,
        )

    # 4. Fetch weather data via OpenMeteoClient 4-Tier Fallback
    weather_response = await weather_client.get_weather(
        lat=farm.latitude,
        lon=farm.longitude,
        farm_id=farm.id,
        farm_name=farm.name,
        active_crop=weather_active_crop,
    )
    weather_dict = weather_response.model_dump()

    # 5. Assemble unified agromet advisory
    farm_dict = {"id": farm.id, "name": farm.name}
    advisory_data = generate_agromet_advisory(
        farm=farm_dict,
        active_crop=active_crop_dict,
        weather_data=weather_dict,
    )
    advisory_data["generated_at_utc"] = datetime.now(timezone.utc).isoformat()

    return FarmAdvisoryResponse(**advisory_data)


@router.get("/farms/{farm_id}/crop-suitability", response_model=CropSuitabilityResponse)
@router.get("/farms/{farm_id}/crop-recommendations", response_model=CropSuitabilityResponse)
def get_farm_crop_suitability(
    farm_id: int,
    season: Optional[str] = Query(None, description="Optional override for season ('kharif', 'rabi', 'summer')"),
    month: Optional[int] = Query(None, ge=1, le=12, description="Optional override for calendar month (1-12)"),
    current_farmer: Farmer = Depends(require_active_consent),
    db: Session = Depends(get_db),
) -> CropSuitabilityResponse:
    """
    Retrieve deterministic, rule-based crop suitability recommendations for a farm parcel.

    Matches farm soil texture, water availability tier, and agro-climatic season
    against verified ICAR agronomic suitability matrices.

    Strict Invariants:
    - Zero irrigation predictions or water quantity recommendations.
    - Zero ML models or statistical heuristics; deterministic rule sorting.
    - Every recommendation provides bilingual explanations (`reason_en`, `reason_kn`).
    - DPDP general consent and parcel tenant ownership strictly enforced.
    """
    # 1. Farm ownership and tenant isolation
    farm = (
        db.query(Farm)
        .filter(Farm.id == farm_id, Farm.farmer_id == current_farmer.id)
        .first()
    )
    if not farm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farm parcel not found or access denied",
        )

    # 2. Evaluate crop suitability via recommender service
    rec_data = recommend_crops(
        soil_type=farm.soil_type,
        water_availability=farm.water_availability,
        month=month,
        season=season,
    )
    rec_data["farm_id"] = farm.id
    rec_data["farm_name"] = farm.name
    rec_data["generated_at_utc"] = datetime.now(timezone.utc).isoformat()

    return CropSuitabilityResponse(**rec_data)
