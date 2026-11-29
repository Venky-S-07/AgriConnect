import React from 'react';
import {
  Wind,
  Thermometer,
  AlertTriangle,
  ShieldAlert,
  CheckCircle2,
  Clock,
  Info,
} from 'lucide-react';
import { AgriCard } from './AgriCard';
import { AgriBadge } from './AgriBadge';
import { FarmAdvisoryResponse } from '../types/advisory';

export interface AgrometRiskCardProps {
  advisory: FarmAdvisoryResponse | null;
  loading: boolean;
  error: string | null;
  farmName: string;
  hasCoordinates: boolean;
  t: (key: string) => string;
  lang: string;
}

export const AgrometRiskCard: React.FC<AgrometRiskCardProps> = ({
  advisory,
  loading,
  error,
  farmName,
  hasCoordinates,
  t,
  lang,
}) => {
  const isKn = lang === 'kn';

  if (!hasCoordinates) {
    return (
      <AgriCard variant="default" className="p-5 mb-6">
        <div className="flex items-center gap-3 text-slate-500">
          <Info className="w-5 h-5 text-slate-400 shrink-0" />
          <p className="text-xs sm:text-sm">
            {t('advisory_no_coordinates').replace('{farm}', farmName)}
          </p>
        </div>
      </AgriCard>
    );
  }

  if (loading) {
    return (
      <AgriCard variant="default" className="p-6 mb-6 animate-pulse">
        <div className="flex items-center justify-between mb-4">
          <div className="h-5 bg-slate-200 rounded w-1/3"></div>
          <div className="h-5 bg-slate-200 rounded w-1/6"></div>
        </div>
        <div className="space-y-3">
          <div className="h-16 bg-slate-100 rounded-xl"></div>
          <div className="h-16 bg-slate-100 rounded-xl"></div>
        </div>
        <div className="mt-4 text-center text-xs text-slate-500 font-medium">
          {t('loading_advisory')}
        </div>
      </AgriCard>
    );
  }

  if (error || !advisory) {
    return (
      <AgriCard variant="warning" className="p-5 mb-6">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div>
            <h3 className="text-sm font-bold text-amber-950">
              {t('agromet_advisory_title')}
            </h3>
            <p className="text-xs text-amber-800 mt-1">
              {error || t('advisory_error')}
            </p>
          </div>
        </div>
      </AgriCard>
    );
  }

  const { agromet_risks, weather_summary, active_crop } = advisory;
  const { spray_window, temperature_stress, heavy_rain_alert } = agromet_risks;

  // Spray status badges
  const getSprayBadge = () => {
    switch (spray_window.status) {
      case 'FAVORABLE':
        return <AgriBadge variant="success" size="sm">{t('spray_status_favorable')}</AgriBadge>;
      case 'CAUTION':
        return <AgriBadge variant="warning" size="sm">{t('spray_status_caution')}</AgriBadge>;
      case 'UNFAVORABLE':
        return <AgriBadge variant="error" size="sm">{t('spray_status_unfavorable')}</AgriBadge>;
      case 'UNSUPPORTED':
      default:
        return <AgriBadge variant="neutral" size="sm">{t('spray_status_unsupported')}</AgriBadge>;
    }
  };

  // Thermal status badges
  const getThermalBadge = () => {
    switch (temperature_stress.status) {
      case 'NORMAL':
        return <AgriBadge variant="success" size="sm">{t('thermal_status_normal')}</AgriBadge>;
      case 'HEAT_STRESS_WARNING':
        return <AgriBadge variant="error" size="sm">{t('thermal_status_heat_warning')}</AgriBadge>;
      case 'COLD_STRESS_WARNING':
        return <AgriBadge variant="warning" size="sm">{t('thermal_status_cold_warning')}</AgriBadge>;
      case 'UNSUPPORTED':
      default:
        return <AgriBadge variant="neutral" size="sm">{t('thermal_status_unsupported')}</AgriBadge>;
    }
  };

  // Heavy rain status badge
  const getHeavyRainBadge = () => {
    switch (heavy_rain_alert.status) {
      case 'ACTIVE_ALERT':
        return <AgriBadge variant="error" size="sm">{heavy_rain_alert.status}</AgriBadge>;
      case 'NO_ALERT':
        return <AgriBadge variant="success" size="sm">{heavy_rain_alert.status}</AgriBadge>;
      case 'UNSUPPORTED':
      default:
        return <AgriBadge variant="neutral" size="sm">{heavy_rain_alert.status}</AgriBadge>;
    }
  };

  return (
    <AgriCard variant="default" className="p-5 sm:p-6 mb-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-slate-100 gap-2 mb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base sm:text-lg font-bold text-slate-900 tracking-tight">
              {t('agromet_advisory_title')}
            </h2>
            {active_crop && (
              <span className="text-xs font-semibold px-2 py-0.5 bg-emerald-50 text-emerald-800 rounded-md border border-emerald-200">
                {isKn ? active_crop.crop_name_kn : active_crop.crop_name_en} • {active_crop.current_stage}
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            {t('agromet_advisory_subtitle')} ({farmName})
          </p>
        </div>

        {/* Weather Provenance Badge */}
        <div className="flex items-center gap-1.5 self-start sm:self-auto">
          <span className="text-[11px] font-medium text-slate-500">
            {t('label_weather_source')}
          </span>
          <AgriBadge
            variant={
              weather_summary.data_source === 'live'
                ? 'success'
                : weather_summary.data_source === 'fresh_cache'
                ? 'info'
                : weather_summary.data_source === 'stale_cache'
                ? 'warning'
                : 'neutral'
            }
            size="sm"
          >
            {weather_summary.data_source}
          </AgriBadge>
          {weather_summary.is_stale && (
            <span className="inline-flex items-center gap-1 text-[10px] font-bold text-amber-800 bg-amber-100 px-1.5 py-0.5 rounded border border-amber-300">
              <Clock className="w-3 h-3" />
              {t('badge_stale_data')}
            </span>
          )}
        </div>
      </div>

      {/* Heavy Rain Alert Banner (if active) */}
      {heavy_rain_alert.active && (
        <div className="mb-4 p-3.5 bg-rose-50 border border-rose-300 rounded-xl flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-rose-700 shrink-0 mt-0.5" />
          <div className="flex-1">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-rose-950 uppercase tracking-wider">
                {t('heavy_rain_title')}
              </span>
              <span className="text-xs font-semibold text-rose-800">
                {heavy_rain_alert.forecast_precip_mm} mm ({heavy_rain_alert.precip_probability_pct}%)
              </span>
            </div>
            <p className="text-xs text-rose-900 mt-1 font-medium leading-relaxed">
              {isKn ? heavy_rain_alert.warning_kn : heavy_rain_alert.warning_en}
            </p>
          </div>
        </div>
      )}

      {/* Grid of Key Risks */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* 1. Spray Window Feasibility */}
        <div className="p-4 rounded-xl bg-slate-50/70 border border-slate-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
              <Wind className="w-4 h-4 text-agri-700" />
              <span>{t('spray_window_title')}</span>
            </div>
            {getSprayBadge()}
          </div>

          <p className="text-xs text-slate-800 font-medium leading-relaxed mb-3">
            {isKn ? spray_window.recommendation_kn : spray_window.recommendation_en}
          </p>

          {/* Meteorological Factor Indicators */}
          <div className="grid grid-cols-2 gap-2 text-[11px] bg-white p-2.5 rounded-lg border border-slate-200">
            <div>
              <span className="text-slate-500 block">{t('label_wind_speed')}</span>
              <span className="font-semibold text-slate-900">
                {spray_window.wind_speed_kmh != null ? `${spray_window.wind_speed_kmh} km/h` : 'N/A'}
              </span>
            </div>
            <div>
              <span className="text-slate-500 block">{t('label_rain_risk')}</span>
              <span className="font-semibold text-slate-900">
                {spray_window.precip_probability_pct != null ? `${spray_window.precip_probability_pct}%` : '0%'}
                {spray_window.precip_mm ? ` (${spray_window.precip_mm} mm)` : ''}
              </span>
            </div>
          </div>

          {/* Safety Disclaimer */}
          <div className="mt-2.5 flex items-start gap-1.5 text-[10px] text-slate-600 bg-amber-50/60 p-2 rounded border border-amber-200">
            <ShieldAlert className="w-3.5 h-3.5 text-amber-700 shrink-0 mt-0.5" />
            <p className="leading-tight">
              {isKn ? spray_window.safety_disclaimer_kn : spray_window.safety_disclaimer_en}
            </p>
          </div>
        </div>

        {/* 2. Crop Thermal Stress */}
        <div className="p-4 rounded-xl bg-slate-50/70 border border-slate-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
              <Thermometer className="w-4 h-4 text-rose-600" />
              <span>{t('thermal_stress_title')}</span>
            </div>
            {getThermalBadge()}
          </div>

          {temperature_stress.is_sensitive_stage && (
            <div className="mb-2">
              <span className="inline-flex items-center gap-1 text-[10px] font-bold text-amber-900 bg-amber-100 px-2 py-0.5 rounded-full border border-amber-300">
                <AlertTriangle className="w-3 h-3 text-amber-700" />
                {t('sensitive_stage_badge')}
              </span>
            </div>
          )}

          <p className="text-xs text-slate-800 font-medium leading-relaxed mb-3">
            {isKn ? temperature_stress.stress_note_kn : temperature_stress.stress_note_en}
          </p>

          {/* Temperature Range Breakdown */}
          <div className="grid grid-cols-2 gap-2 text-[11px] bg-white p-2.5 rounded-lg border border-slate-200">
            <div>
              <span className="text-slate-500 block">{t('label_max_temp')}</span>
              <span className="font-semibold text-slate-900">
                {temperature_stress.observed_temp_max_c != null ? `${temperature_stress.observed_temp_max_c}°C` : 'N/A'}
              </span>
            </div>
            <div>
              <span className="text-slate-500 block">{t('label_min_temp')}</span>
              <span className="font-semibold text-slate-900">
                {temperature_stress.observed_temp_min_c != null ? `${temperature_stress.observed_temp_min_c}°C` : 'N/A'}
              </span>
            </div>
          </div>

          {/* Heavy Rain Status (when no active banner) */}
          {!heavy_rain_alert.active && (
            <div className="mt-2.5 flex items-center justify-between gap-2 text-[11px] text-slate-700 bg-white p-2.5 rounded-lg border border-slate-200">
              <div className="flex items-center gap-1.5 min-w-0">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-700 shrink-0" />
                <span className="truncate font-medium">
                  {isKn ? heavy_rain_alert.warning_kn : heavy_rain_alert.warning_en}
                </span>
              </div>
              {getHeavyRainBadge()}
            </div>
          )}
        </div>
      </div>

      {/* Footer / Provenance / Limitations */}
      <div className="mt-4 pt-3 border-t border-slate-100 flex flex-col sm:flex-row items-start sm:items-center justify-between text-[11px] text-slate-500 gap-1.5">
        <p className="italic">
          {isKn ? advisory.limitations_kn : advisory.limitations_en}
        </p>
        <span className="shrink-0 font-medium text-slate-600">
          {t('label_rule_source')} {advisory.rule_source}
        </span>
      </div>
    </AgriCard>
  );
};
