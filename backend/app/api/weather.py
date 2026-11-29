"""Weather API router for AgriConnect.

Endpoints:
- GET /api/v1/farms/{farm_id}/weather
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.clients.open_meteo import OpenMeteoClient, open_meteo_client
from app.core.database import get_db
from app.core.security import require_active_consent
from app.knowledge.catalog import get_crop_by_id
from app.models import CropOnFarm, Farm, Farmer
from app.schemas.weather import ActiveCropContext, WeatherResponse

router = APIRouter(tags=["Weather"])


def get_weather_client() -> OpenMeteoClient:
    """Dependency provider for OpenMeteoClient."""
    return open_meteo_client


@router.get("/farms/{farm_id}/weather", response_model=WeatherResponse)
async def get_farm_weather(
    farm_id: int,
    current_farmer: Farmer = Depends(require_active_consent),
    db: Session = Depends(get_db),
    weather_client: OpenMeteoClient = Depends(get_weather_client),
) -> WeatherResponse:
    """
    Retrieve unified weather data (current, 7-day daily, next-24-hour 3-hour slices)
    for a farm parcel using the 4-tier fallback engine:
    live -> fresh_cache (<= 3h) -> stale_cache (> 3h and <= 24h) -> climatological_normals -> unavailable.

    Security & Privacy:
    - Requires valid JWT authentication.
    - Requires active DPDP general consent (HTTP 403 if withdrawn).
    - Validates parcel ownership (HTTP 404 on cross-farmer access).
    - Checks are performed before any external weather provider request.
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
    active_crop: Optional[ActiveCropContext] = None
    if active_crop_rec:
        crop_info = get_crop_by_id(active_crop_rec.crop_id)
        crop_name_en = crop_info.get("name_en", active_crop_rec.crop_id) if crop_info else active_crop_rec.crop_id
        crop_name_kn = crop_info.get("name_kn", active_crop_rec.crop_id) if crop_info else active_crop_rec.crop_id
        active_crop = ActiveCropContext(
            crop_id=active_crop_rec.crop_id,
            crop_name_en=crop_name_en,
            crop_name_kn=crop_name_kn,
            current_stage=active_crop_rec.current_stage,
        )

    # 4. Invoke Phase 2 4-Tier Fallback Engine
    weather_response = await weather_client.get_weather(
        lat=farm.latitude,
        lon=farm.longitude,
        farm_id=farm.id,
        farm_name=farm.name,
        active_crop=active_crop,
    )

    return weather_response
