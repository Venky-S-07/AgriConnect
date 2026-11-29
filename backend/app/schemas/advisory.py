"""Pydantic v2 schemas for AgriConnect Agromet Advisory & Crop Suitability APIs."""

from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict


SprayWindowStatus = Literal["FAVORABLE", "CAUTION", "UNFAVORABLE", "UNSUPPORTED"]
ThermalStressStatus = Literal["NORMAL", "HEAT_STRESS_WARNING", "COLD_STRESS_WARNING", "UNSUPPORTED"]
HeavyRainStatus = Literal["ACTIVE_ALERT", "NO_ALERT", "UNSUPPORTED"]
SuitabilityTier = Literal["HIGHLY_SUITABLE", "MODERATELY_SUITABLE", "NOT_RECOMMENDED"]


class SprayWindowFactors(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    wind_status: str
    rain_status: str


class SprayWindowAssessment(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    status: SprayWindowStatus
    wind_speed_kmh: Optional[float] = None
    precip_probability_pct: Optional[float] = None
    precip_mm: Optional[float] = None
    recommendation_en: str
    recommendation_kn: str
    safety_disclaimer_en: str
    safety_disclaimer_kn: str
    data_source: Optional[str] = None
    is_stale: bool = False
    factors: Optional[SprayWindowFactors] = None
    limitations_en: Optional[str] = None
    limitations_kn: Optional[str] = None


class TemperatureStressAssessment(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    status: ThermalStressStatus
    crop_id: Optional[str] = None
    current_stage: Optional[str] = None
    observed_temp_max_c: Optional[float] = None
    observed_temp_min_c: Optional[float] = None
    optimal_temp_min_c: Optional[float] = None
    optimal_temp_max_c: Optional[float] = None
    heat_stress_threshold_c: Optional[float] = None
    cold_stress_threshold_c: Optional[float] = None
    is_sensitive_stage: bool = False
    is_provisional: bool = False
    stress_note_en: str
    stress_note_kn: str
    limitations_en: Optional[str] = None
    limitations_kn: Optional[str] = None


class HeavyRainAssessment(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    active: bool
    status: HeavyRainStatus
    forecast_precip_mm: Optional[float] = None
    precip_probability_pct: Optional[float] = None
    threshold_precip_mm: Optional[float] = None
    warning_en: str
    warning_kn: str
    limitations_en: Optional[str] = None
    limitations_kn: Optional[str] = None


class AgrometRisksContainer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    spray_window: SprayWindowAssessment
    temperature_stress: TemperatureStressAssessment
    heavy_rain_alert: HeavyRainAssessment


class AdvisoryWeatherSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    data_source: str
    temp_max_c: Optional[float] = None
    temp_min_c: Optional[float] = None
    wind_speed_kmh: Optional[float] = None
    precipitation_mm: Optional[float] = None
    precipitation_probability_pct: Optional[float] = None
    is_stale: bool = False


class AdvisoryActiveCrop(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    crop_id: str
    crop_name_en: str
    crop_name_kn: str
    current_stage: str
    sowing_date: Optional[str] = None
    days_elapsed: Optional[int] = None


class FarmAdvisoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    farm_id: int
    farm_name: str
    active_crop: Optional[AdvisoryActiveCrop] = None
    weather_summary: AdvisoryWeatherSummary
    agromet_risks: AgrometRisksContainer
    limitations_en: str
    limitations_kn: str
    rule_source: str
    generated_at_utc: str


class CropSuitabilityCriteria(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    season_match: bool
    soil_suitability: str
    water_sufficient: bool


class CropSuitabilityItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    crop_id: str
    name_en: str
    name_kn: str
    suitability: SuitabilityTier
    reason_en: str
    reason_kn: str
    criteria: Optional[CropSuitabilityCriteria] = None


class CropSuitabilityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    farm_id: int
    farm_name: str
    soil_type: Optional[str] = None
    water_availability: Optional[str] = None
    current_season: str
    season_name_en: Optional[str] = None
    season_name_kn: Optional[str] = None
    recommendations: List[CropSuitabilityItem] = []
    disclaimer_en: str
    disclaimer_kn: str
    limitations_en: Optional[str] = None
    limitations_kn: Optional[str] = None
    rule_source: Optional[str] = None
    generated_at_utc: str
