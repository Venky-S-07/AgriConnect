export interface MandiRecord {
  market: string;
  district: string;
  state: string;
  commodity: string;
  variety: string;
  min_price_inr: number | null;
  max_price_inr: number | null;
  modal_price_inr: number | null;
  arrival_date: string;
  distance_km: number | null;
  proximity_status: 'GEO_RANKED' | 'DISTRICT_MATCH' | 'STATE_LEVEL';
  coordinate_provenance: string | null;
}

export type SellVsStoreSignal =
  | 'ABOVE_BENCHMARK'
  | 'NEAR_BENCHMARK'
  | 'BELOW_BENCHMARK'
  | 'UNSUPPORTED'
  | 'NO_PRICE_DATA';

export interface SellVsStoreResult {
  signal: SellVsStoreSignal;
  modal_price_inr: number | null;
  benchmark_price_low_inr: number | null;
  benchmark_price_high_inr: number | null;
  seasonal_range_low_inr: number | null;
  seasonal_range_high_inr: number | null;
  benchmark_type: 'GOVERNMENT_MSP' | 'GOVERNMENT_FRP' | 'STATE_PRICE_BULLETIN' | null;
  benchmark_year: string | null;
  reasoning_en: string;
  reasoning_kn: string;
  reference_source: string | null;
}

export interface MarketPriceResponse {
  farm_id: number;
  farm_name: string;
  crop_id: string;
  crop_name_en: string;
  crop_name_kn: string;
  current_season: string;
  data_provenance: 'live' | 'cached' | 'unavailable';
  price_date: string | null;
  farm_district: string | null;
  nearest_mandis: MandiRecord[];
  sell_vs_store: SellVsStoreResult;
  disclaimer_en: string;
  disclaimer_kn: string;
  attribution: string;
  generated_at_utc: string;
}
