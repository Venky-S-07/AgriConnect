// Agrometeorological Advisory and Crop Suitability TypeScript Types

export type SprayWindowStatus = "FAVORABLE" | "CAUTION" | "UNFAVORABLE" | "UNSUPPORTED";
export type ThermalStressStatus = "NORMAL" | "HEAT_STRESS_WARNING" | "COLD_STRESS_WARNING" | "UNSUPPORTED";
export type HeavyRainStatus = "ACTIVE_ALERT" | "NO_ALERT" | "UNSUPPORTED";
export type SuitabilityTier = "HIGHLY_SUITABLE" | "MODERATELY_SUITABLE" | "NOT_RECOMMENDED";

export interface SprayWindowFactors {
  wind_status: string;
  rain_status: string;
}

export interface SprayWindowAssessment {
  status: SprayWindowStatus;
  wind_speed_kmh?: number | null;
  precip_probability_pct?: number | null;
  precip_mm?: number | null;
  recommendation_en: string;
  recommendation_kn: string;
  safety_disclaimer_en: string;
  safety_disclaimer_kn: string;
  data_source?: string | null;
  is_stale: boolean;
  factors?: SprayWindowFactors | null;
  limitations_en?: string | null;
  limitations_kn?: string | null;
}

export interface TemperatureStressAssessment {
  status: ThermalStressStatus;
  crop_id?: string | null;
  current_stage?: string | null;
  observed_temp_max_c?: number | null;
  observed_temp_min_c?: number | null;
  optimal_temp_min_c?: number | null;
  optimal_temp_max_c?: number | null;
  heat_stress_threshold_c?: number | null;
  cold_stress_threshold_c?: number | null;
  is_sensitive_stage: boolean;
  is_provisional: boolean;
  stress_note_en: string;
  stress_note_kn: string;
  limitations_en?: string | null;
  limitations_kn?: string | null;
}

export interface HeavyRainAssessment {
  active: boolean;
  status: HeavyRainStatus;
  forecast_precip_mm?: number | null;
  precip_probability_pct?: number | null;
  threshold_precip_mm?: number | null;
  warning_en: string;
  warning_kn: string;
  limitations_en?: string | null;
  limitations_kn?: string | null;
}

export interface AgrometRisksContainer {
  spray_window: SprayWindowAssessment;
  temperature_stress: TemperatureStressAssessment;
  heavy_rain_alert: HeavyRainAssessment;
}

export interface AdvisoryWeatherSummary {
  data_source: string;
  temp_max_c?: number | null;
  temp_min_c?: number | null;
  wind_speed_kmh?: number | null;
  precipitation_mm?: number | null;
  precipitation_probability_pct?: number | null;
  is_stale: boolean;
}

export interface AdvisoryActiveCrop {
  crop_id: string;
  crop_name_en: string;
  crop_name_kn: string;
  current_stage: string;
  sowing_date?: string | null;
  days_elapsed?: number | null;
}

export interface FarmAdvisoryResponse {
  farm_id: number;
  farm_name: string;
  active_crop?: AdvisoryActiveCrop | null;
  weather_summary: AdvisoryWeatherSummary;
  agromet_risks: AgrometRisksContainer;
  limitations_en: string;
  limitations_kn: string;
  rule_source: string;
  generated_at_utc: string;
}

export interface CropSuitabilityCriteria {
  season_match: boolean;
  soil_suitability: string;
  water_sufficient: boolean;
}

export interface CropSuitabilityItem {
  crop_id: string;
  name_en: string;
  name_kn: string;
  suitability: SuitabilityTier;
  reason_en: string;
  reason_kn: string;
  criteria?: CropSuitabilityCriteria | null;
}

export interface CropSuitabilityResponse {
  farm_id: number;
  farm_name: string;
  soil_type?: string | null;
  water_availability?: string | null;
  current_season: string;
  season_name_en?: string | null;
  season_name_kn?: string | null;
  recommendations: CropSuitabilityItem[];
  disclaimer_en: string;
  disclaimer_kn: string;
  limitations_en?: string | null;
  limitations_kn?: string | null;
  rule_source?: string | null;
  generated_at_utc: string;
}
