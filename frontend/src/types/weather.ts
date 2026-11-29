// Weather API TypeScript types generated from backend Pydantic schemas

export type WeatherDataSource = "live" | "fresh_cache" | "stale_cache" | "climatological_normals" | "unavailable";

export type ForecastPeriod = "short_range" | "medium_range";

export interface CurrentWeather {
  temperature_c?: number | null;
  relative_humidity_pct?: number | null;
  precipitation_mm?: number | null;
  wind_speed_kmh?: number | null;
  wind_direction_deg?: number | null;
  weather_code?: number | null;
}

export interface DailyForecastItem {
  date: string; // YYYY-MM-DD
  temp_max_c?: number | null;
  temp_min_c?: number | null;
  precipitation_sum_mm?: number | null;
  precipitation_probability_pct?: number | null;
  weather_code?: number | null;
  forecast_horizon_days: number; // 1-7
  forecast_period: ForecastPeriod;
}

export interface HourlyForecastItem {
  time_utc: string; // ISO datetime
  temperature_c?: number | null;
  precipitation_mm?: number | null;
  precipitation_probability_pct?: number | null;
  wind_speed_kmh?: number | null;
  weather_code?: number | null;
  is_expired: boolean;
}

export interface ForecastContainer {
  daily: DailyForecastItem[];
  hourly_24h: HourlyForecastItem[];
}

export interface DistrictNormalItem {
  district_id: string;
  district_name_en: string;
  district_name_kn: string;
  month: number; // 1-12
  mean_daily_max_temp_c: number;
  mean_daily_min_temp_c: number;
  monthly_rainfall_mm: number;
  rainy_days_count: number;
  mean_relative_humidity_pct: number;
  source_document: string;
  reference_period: string;
  curation_date: string;
  verified_by: string;
}

export interface ManualAssessmentItem {
  guidance_code: string; // "MANUAL_FIELD_ASSESSMENT_REQUIRED"
  steps: string[];
}

export interface WeatherProvenance {
  data_source: WeatherDataSource;
  fetched_at_utc: string; // ISO datetime
  model_valid_at_utc?: string | null;
  cache_age_seconds: number;
  is_stale: boolean;
  warning_code?: string | null;
}

export interface ActiveCropContext {
  crop_id: string;
  crop_name_en: string;
  crop_name_kn: string;
  current_stage: string;
}

export interface WeatherResponse {
  farm_id: number;
  farm_name: string;
  latitude: number;
  longitude: number;
  timezone: string; // e.g., "Asia/Kolkata"
  active_crop?: ActiveCropContext | null;
  provenance: WeatherProvenance;
  current?: CurrentWeather | null;
  forecast?: ForecastContainer | null;
  climatological_normals?: DistrictNormalItem | null;
  manual_assessment?: ManualAssessmentItem | null;
}
