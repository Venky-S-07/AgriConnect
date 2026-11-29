// TypeScript types generated from backend Pydantic schemas for Geocoding API

export type GeoSource = "nominatim" | "cache";
export type GeoReverseSource = "nominatim" | "cache" | "unresolved";
export type GeoReverseReason = "SUCCESS" | "PLACE_NOT_FOUND" | "PROVIDER_UNAVAILABLE";

export interface GeoSearchResultItem {
  place_id: string;
  display_name: string;
  village_or_town?: string | null;
  taluk?: string | null;
  district?: string | null;
  state: string;
  country: string;
  latitude: number;
  longitude: number;
  source: GeoSource;
}

export interface GeoSearchResponse {
  query: string;
  count: number; // must equal results.length
  results: GeoSearchResultItem[];
}

export interface GeoReverseResponse {
  resolved: boolean;
  reason_code: GeoReverseReason;
  latitude: number;
  longitude: number;
  display_name?: string | null;
  village_or_town?: string | null;
  taluk?: string | null;
  district?: string | null;
  state?: string | null;
  country?: string | null;
  source: GeoReverseSource;
}
