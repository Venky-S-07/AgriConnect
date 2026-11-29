import React from "react";
import {
  AlertTriangle,
  ClipboardList,
  CloudSun,
  Droplets,
  Landmark,
  Thermometer,
  Umbrella,
  Wind,
} from "lucide-react";
import { AgriCard } from "./AgriCard";
import { WeatherResponse } from "../types/weather";

interface WeatherCardProps {
  weather: WeatherResponse | null;
  loading: boolean;
  error: string | null;
  farmName: string;
  t: (key: string) => string;
  lang: string;
}

function getWmoCondition(code: number | null | undefined, t: (k: string) => string): string {
  if (code === null || code === undefined) return "--";
  if (code === 0) return t("weather_code_clear");
  if (code === 1 || code === 2) return t("weather_code_partly_cloudy");
  if (code === 3) return t("weather_code_overcast");
  if (code === 45 || code === 48) return t("weather_code_fog");
  if (code >= 51 && code <= 57) return t("weather_code_drizzle");
  if (code >= 61 && code <= 67) return t("weather_code_rain");
  if (code >= 71 && code <= 77) return t("weather_code_snow");
  if (code >= 80 && code <= 82) return t("weather_code_showers");
  if (code >= 95 && code <= 99) return t("weather_code_thunderstorm");
  return `${t("weather_section")} (${code})`;
}

function formatCacheAge(seconds: number, t: (k: string) => string): string {
  if (seconds < 60) return `${seconds} ${t("weather_seconds_ago")}`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes} ${t("weather_minutes_ago")}`;
  const hours = Math.floor(minutes / 60);
  return `${hours} ${t("weather_hours_ago")}`;
}

function formatDateTime(isoString: string | null | undefined, lang: string): string {
  if (!isoString) return "--";
  try {
    const d = new Date(isoString);
    return d.toLocaleString(lang === "kn" ? "kn-IN" : "en-IN", {
      timeZone: "Asia/Kolkata",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return isoString;
  }
}

function formatTimeOnly(isoString: string | null | undefined): string {
  if (!isoString) return "--";
  try {
    const d = new Date(isoString);
    return d.toLocaleTimeString("en-IN", {
      timeZone: "Asia/Kolkata",
      hour: "2-digit",
      minute: "2-digit",
      hour12: true,
    });
  } catch {
    return isoString;
  }
}

function formatDateOnly(dateStr: string | null | undefined, lang: string): string {
  if (!dateStr) return "--";
  try {
    const d = new Date(`${dateStr}T12:00:00Z`);
    return d.toLocaleDateString(lang === "kn" ? "kn-IN" : "en-IN", {
      timeZone: "Asia/Kolkata",
      weekday: "short",
      month: "short",
      day: "numeric",
    });
  } catch {
    return dateStr;
  }
}

export const WeatherCard: React.FC<WeatherCardProps> = ({
  weather,
  loading,
  error,
  farmName,
  t,
  lang,
}) => {
  if (loading) {
    return (
      <AgriCard variant="default" padding="md" className="mb-8 animate-pulse">
        <div className="flex items-center justify-between mb-4">
          <div className="h-5 bg-slate-200 rounded w-1/3" />
          <div className="h-5 bg-slate-200 rounded-full w-24" />
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-4">
          <div className="h-20 bg-slate-100 rounded-xl" />
          <div className="h-20 bg-slate-100 rounded-xl" />
          <div className="h-20 bg-slate-100 rounded-xl" />
          <div className="h-20 bg-slate-100 rounded-xl" />
          <div className="h-20 bg-slate-100 rounded-xl col-span-2 sm:col-span-1" />
        </div>
        <p className="text-xs text-slate-500 text-center font-medium">{t("weather_loading")}</p>
      </AgriCard>
    );
  }

  if (error) {
    return (
      <AgriCard variant="warning" padding="md" className="mb-8">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div>
            <h3 className="text-sm font-bold text-amber-950">{t("weather_error")}</h3>
            <p className="text-xs text-amber-800 mt-1">{error}</p>
          </div>
        </div>
      </AgriCard>
    );
  }

  if (!weather) {
    return (
      <AgriCard variant="default" padding="md" className="border-dashed border-2 border-slate-300 mb-8 text-center">
        <p className="text-xs text-slate-500">{t("weather_no_farm_selected")}</p>
      </AgriCard>
    );
  }

  const { provenance, current, forecast, climatological_normals, manual_assessment, active_crop } = weather;

  // Provenance visual badge config
  const getProvenanceBadge = () => {
    switch (provenance.data_source) {
      case "live":
        return {
          label: t("weather_live"),
          badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-300",
          desc: t("weather_provenance_live_desc"),
        };
      case "fresh_cache":
        return {
          label: t("weather_fresh_cache"),
          badgeClass: "bg-sky-100 text-sky-800 border-sky-300",
          desc: `${t("weather_provenance_fresh_desc")} (${formatCacheAge(provenance.cache_age_seconds, t)})`,
        };
      case "stale_cache":
        return {
          label: t("weather_stale_cache"),
          badgeClass: "bg-amber-100 text-amber-900 border-amber-400 font-bold",
          desc: `${t("weather_provenance_stale_desc")} (${formatCacheAge(provenance.cache_age_seconds, t)})`,
        };
      case "climatological_normals":
        return {
          label: t("weather_historical_baseline"),
          badgeClass: "bg-purple-100 text-purple-900 border-purple-300 font-semibold",
          desc: t("weather_provenance_normals_desc"),
        };
      case "unavailable":
      default:
        return {
          label: t("weather_unavailable"),
          badgeClass: "bg-rose-100 text-rose-800 border-rose-300 font-bold",
          desc: t("weather_provenance_unavailable_desc"),
        };
    }
  };

  const prov = getProvenanceBadge();
  const todayForecast = forecast?.daily?.[0] || null;

  return (
    <AgriCard variant="default" padding="none" className="mb-8">
      {/* Header & Provenance Bar */}
      <div className="p-4 sm:p-5 border-b border-slate-100 bg-slate-50/70">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
          <div>
            <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <CloudSun className="w-5 h-5 text-agri-700 shrink-0" />
              <span>{t("weather_section")} — {farmName}</span>
            </h3>
            <span className="text-xs text-slate-600 font-medium">
              {weather.latitude.toFixed(4)}°N, {weather.longitude.toFixed(4)}°E • {weather.timezone}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <span
              className={`px-2.5 py-1 text-xs rounded-full border ${prov.badgeClass}`}
            >
              ● {prov.label}
            </span>
          </div>
        </div>

        <p className="text-xs text-slate-700 font-medium">{prov.desc}</p>

        {provenance.data_source === "stale_cache" && (
          <div className="mt-2.5 p-2.5 bg-amber-50 border border-amber-300 rounded-lg text-xs text-amber-900 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0" />
            <span className="font-semibold">{t("weather_stale_warning")}</span>
            <span>({t("weather_last_updated")}: {formatDateTime(provenance.fetched_at_utc, lang)})</span>
          </div>
        )}
      </div>

      <div className="p-4 sm:p-5 space-y-5">
        {/* Active Crop Context (if present) */}
        {active_crop && (
          <div className="p-3 bg-emerald-50/70 border border-emerald-200 rounded-lg flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="text-xs font-semibold text-emerald-800 uppercase tracking-wide block">
                {t("weather_active_crop_title")}
              </span>
              <span className="text-sm font-bold text-emerald-950">
                {lang === "kn" ? active_crop.crop_name_kn : active_crop.crop_name_en}
              </span>
            </div>
            <span className="px-2.5 py-1 text-xs font-semibold bg-emerald-700 text-white rounded-md">
              {active_crop.current_stage}
            </span>
          </div>
        )}

        {/* Current Observed Conditions */}
        {current ? (
          <div>
            <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wide mb-3">
              {t("weather_current_conditions")}
            </h3>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
              <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/80">
                <span className="text-xs text-slate-600 flex items-center gap-1">
                  <Thermometer className="w-3.5 h-3.5 text-agri-700" />
                  {t("weather_temperature")}
                </span>
                <span className="text-xl font-bold text-slate-900 block mt-0.5">
                  {current.temperature_c !== null && current.temperature_c !== undefined
                    ? `${current.temperature_c.toFixed(1)}°C`
                    : "--"}
                </span>
                <span className="text-xs text-slate-600 block mt-0.5">
                  {getWmoCondition(current.weather_code, t)}
                </span>
              </div>

              <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/80">
                <span className="text-xs text-slate-600 block">{t("weather_humidity")}</span>
                <span className="text-xl font-bold text-slate-900 block mt-0.5">
                  {current.relative_humidity_pct !== null && current.relative_humidity_pct !== undefined
                    ? `${current.relative_humidity_pct}%`
                    : "--"}
                </span>
              </div>

              <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/80">
                <span className="text-xs text-slate-600 flex items-center gap-1">
                  <Wind className="w-3.5 h-3.5 text-sky-700" />
                  {t("weather_wind")}
                </span>
                <span className="text-xl font-bold text-slate-900 block mt-0.5">
                  {current.wind_speed_kmh !== null && current.wind_speed_kmh !== undefined
                    ? `${current.wind_speed_kmh.toFixed(1)} km/h`
                    : "--"}
                </span>
              </div>

              <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/80">
                <span className="text-xs text-slate-600 flex items-center gap-1">
                  <Droplets className="w-3.5 h-3.5 text-blue-700" />
                  {t("weather_precipitation")}
                </span>
                <span className="text-xl font-bold text-slate-900 block mt-0.5">
                  {current.precipitation_mm !== null && current.precipitation_mm !== undefined
                    ? `${current.precipitation_mm.toFixed(1)} mm`
                    : "--"}
                </span>
              </div>

              <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/80 col-span-2 sm:col-span-1">
                <span className="text-xs text-slate-600 block">
                  {todayForecast ? formatDateOnly(todayForecast.date, lang) : t("weather_temperature")}
                </span>
                <span className="text-xl font-bold text-slate-900 block mt-0.5">
                  {todayForecast && todayForecast.temp_min_c != null && todayForecast.temp_max_c != null
                    ? `${todayForecast.temp_min_c.toFixed(0)}° / ${todayForecast.temp_max_c.toFixed(0)}°C`
                    : "--"}
                </span>
                {todayForecast?.precipitation_probability_pct != null && (
                  <span className="text-xs text-emerald-800 font-medium block mt-0.5">
                    {t("weather_rain_prob")}: {todayForecast.precipitation_probability_pct}%
                  </span>
                )}
              </div>
            </div>
          </div>
        ) : provenance.data_source !== "unavailable" && !climatological_normals ? (
          <div className="p-3 bg-slate-50 rounded-lg text-xs text-slate-500 italic">
            {t("weather_unavailable")}
          </div>
        ) : null}

        {/* 24-Hour Forecast (Up to 8 3-Hour Slices; Expired Intervals Excluded) */}
        {forecast && forecast.hourly_24h && (
          (() => {
            const validHourly = forecast.hourly_24h.filter((h) => !h.is_expired);
            if (validHourly.length === 0) return null;
            return (
              <div>
                <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wide mb-3">
                  {t("weather_hourly_forecast")}
                </h3>
                <div className={`grid grid-cols-2 sm:grid-cols-4 gap-2 ${validHourly.length <= 4 ? "lg:grid-cols-4" : "lg:grid-cols-8"}`}>
                  {validHourly.map((h, idx) => (
                    <div
                      key={idx}
                      className="p-2.5 rounded-lg border border-slate-200 bg-slate-50 text-center transition-colors"
                    >
                      <span className="text-xs font-semibold text-slate-700 block">
                        {formatTimeOnly(h.time_utc)}
                      </span>
                      <span className="text-sm font-bold text-slate-900 block my-1">
                        {h.temperature_c !== null && h.temperature_c !== undefined
                          ? `${h.temperature_c.toFixed(1)}°`
                          : "--"}
                      </span>
                      <span className="text-xs text-slate-600 block truncate">
                        {getWmoCondition(h.weather_code, t)}
                      </span>
                      <div className="mt-1.5 pt-1.5 border-t border-slate-200/80 text-xs text-slate-700 space-y-0.5 font-medium">
                        <div className="inline-flex items-center justify-center gap-1 w-full">
                          <Droplets className="w-3 h-3 text-blue-600" />
                          <span>{h.precipitation_mm !== null && h.precipitation_mm !== undefined ? `${h.precipitation_mm}mm` : "--"}</span>
                        </div>
                        <div className="inline-flex items-center justify-center gap-1 w-full">
                          <Umbrella className="w-3 h-3 text-emerald-700" />
                          <span>{h.precipitation_probability_pct !== null && h.precipitation_probability_pct !== undefined ? `${h.precipitation_probability_pct}%` : "--"}</span>
                        </div>
                        <div className="inline-flex items-center justify-center gap-1 w-full">
                          <Wind className="w-3 h-3 text-slate-500" />
                          <span>{h.wind_speed_kmh !== null && h.wind_speed_kmh !== undefined ? `${h.wind_speed_kmh} km/h` : "--"}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })()
        )}

        {/* 7-Day Daily Forecast */}
        {forecast && forecast.daily && forecast.daily.length > 0 && (
          <div>
            <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wide mb-3">
              {t("weather_daily_forecast")}
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-7 gap-2">
              {forecast.daily.map((d, idx) => (
                <div
                  key={idx}
                  className="p-3 bg-slate-50 rounded-lg border border-slate-200 flex flex-col justify-between"
                >
                  <div>
                    <span className="text-xs font-bold text-slate-800 block">
                      {formatDateOnly(d.date, lang)}
                    </span>
                    <span className="text-xs text-slate-600 block mb-2">
                      {getWmoCondition(d.weather_code, t)}
                    </span>
                  </div>

                  <div className="space-y-1 text-xs">
                    <div className="flex justify-between text-slate-900">
                      <span className="text-slate-600">{t("weather_temperature")}:</span>
                      <span className="font-bold">
                        {d.temp_min_c != null ? `${d.temp_min_c.toFixed(0)}°` : "--"} / {d.temp_max_c != null ? `${d.temp_max_c.toFixed(0)}°C` : "--"}
                      </span>
                    </div>

                    <div className="flex justify-between text-slate-700 text-xs">
                      <span className="text-slate-600">{t("weather_precipitation")}:</span>
                      <span className="font-semibold">{d.precipitation_sum_mm != null ? `${d.precipitation_sum_mm.toFixed(1)} mm` : "--"}</span>
                    </div>

                    <div className="flex justify-between text-slate-700 text-xs">
                      <span className="text-slate-600">{t("weather_rain_prob")}:</span>
                      <span className="font-bold text-emerald-800">
                        {d.precipitation_probability_pct != null ? `${d.precipitation_probability_pct}%` : "--"}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Historical Monthly Climate Baseline (IMD) */}
        {climatological_normals && (
          <div className="p-4 bg-purple-50/60 border border-purple-200 rounded-xl space-y-3">
            <div>
              <h3 className="text-xs font-bold text-purple-950 uppercase tracking-wide flex items-center gap-1.5">
                <Landmark className="w-3.5 h-3.5 text-purple-700" />
                <span>{t("weather_historical_imd_title")}</span>
              </h3>
              <p className="text-xs text-purple-900 mt-0.5 font-medium">
                {t("weather_historical_disclosure")}
              </p>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-2.5 bg-white rounded-lg border border-purple-100">
                <span className="text-xs text-slate-600 block">{t("weather_month")}</span>
                <strong className="text-purple-950">{climatological_normals.month}</strong>
                <span className="text-xs text-slate-600 block truncate">
                  {lang === "kn" ? climatological_normals.district_name_kn : climatological_normals.district_name_en}
                </span>
              </div>

              <div className="p-2.5 bg-white rounded-lg border border-purple-100">
                <span className="text-xs text-slate-600 block">{t("weather_mean_max_temp")}</span>
                <strong className="text-purple-950">{climatological_normals.mean_daily_max_temp_c}°C</strong>
              </div>

              <div className="p-2.5 bg-white rounded-lg border border-purple-100">
                <span className="text-xs text-slate-600 block">{t("weather_mean_min_temp")}</span>
                <strong className="text-purple-950">{climatological_normals.mean_daily_min_temp_c}°C</strong>
              </div>

              <div className="p-2.5 bg-white rounded-lg border border-purple-100">
                <span className="text-xs text-slate-600 block">{t("weather_monthly_rainfall")}</span>
                <strong className="text-purple-950">
                  {climatological_normals.monthly_rainfall_mm} mm ({climatological_normals.rainy_days_count} {t("weather_rainy_days")})
                </strong>
              </div>
            </div>

            <div className="text-xs text-purple-900 pt-1 border-t border-purple-200/60 flex flex-wrap gap-x-4 gap-y-1">
              <span>{t("weather_source_doc")}: {climatological_normals.source_document}</span>
              <span>{t("weather_ref_period")}: {climatological_normals.reference_period}</span>
              <span>Verified: {climatological_normals.verified_by}</span>
            </div>
          </div>
        )}

        {/* Manual Assessment Guidance (when weather is unavailable) */}
        {manual_assessment && (
          <div className="p-4 bg-rose-50 border border-rose-200 rounded-xl space-y-2">
            <h3 className="text-xs font-bold text-rose-900 uppercase tracking-wide flex items-center gap-1.5">
              <ClipboardList className="w-4 h-4 text-rose-700" />
              <span>{t("weather_manual_assessment")}</span>
            </h3>
            <ul className="list-disc list-inside text-xs text-rose-800 space-y-1">
              {manual_assessment.steps.map((step, idx) => (
                <li key={idx}>{step}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </AgriCard>
  );
};
