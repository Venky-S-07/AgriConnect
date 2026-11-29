import React from 'react';
import {
  Sprout,
  CheckCircle2,
  AlertCircle,
  XCircle,
  Info,
  Calendar,
  Layers,
  Droplets,
} from 'lucide-react';
import { AgriCard } from './AgriCard';
import { AgriBadge } from './AgriBadge';
import {
  CropSuitabilityResponse,
  SuitabilityTier,
} from '../types/advisory';

export interface CropRecommenderCardProps {
  cropSuitability: CropSuitabilityResponse | null;
  loading: boolean;
  error: string | null;
  farmName: string;
  selectedSeason: string | null;
  onSelectSeason: (season: string | null) => void;
  t: (key: string) => string;
  lang: string;
}

export const CropRecommenderCard: React.FC<CropRecommenderCardProps> = ({
  cropSuitability,
  loading,
  error,
  farmName,
  selectedSeason,
  onSelectSeason,
  t,
  lang,
}) => {
  const isKn = lang === 'kn';

  const seasonOptions: Array<{ id: string | null; label: string }> = [
    { id: null, label: t('season_current') },
    { id: 'kharif', label: t('season_kharif') },
    { id: 'rabi', label: t('season_rabi') },
    { id: 'summer', label: t('season_summer') },
  ];

  if (loading) {
    return (
      <AgriCard variant="default" className="p-6 mb-6 animate-pulse">
        <div className="flex items-center justify-between mb-4">
          <div className="h-5 bg-slate-200 rounded w-1/3"></div>
          <div className="h-5 bg-slate-200 rounded w-1/5"></div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="h-24 bg-slate-100 rounded-xl"></div>
          <div className="h-24 bg-slate-100 rounded-xl"></div>
        </div>
        <div className="mt-4 text-center text-xs text-slate-500 font-medium">
          {t('loading_crop_suitability')}
        </div>
      </AgriCard>
    );
  }

  if (error || !cropSuitability) {
    return (
      <AgriCard variant="warning" className="p-5 mb-6">
        <div className="flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div>
            <h3 className="text-sm font-bold text-amber-950">
              {t('crop_suitability_title')}
            </h3>
            <p className="text-xs text-amber-800 mt-1">
              {error || t('crop_suitability_error')}
            </p>
          </div>
        </div>
      </AgriCard>
    );
  }

  const {
    current_season,
    season_name_en,
    season_name_kn,
    soil_type,
    water_availability,
    recommendations,
    disclaimer_en,
    disclaimer_kn,
    rule_source,
  } = cropSuitability;

  const getTierBadge = (tier: SuitabilityTier) => {
    switch (tier) {
      case 'HIGHLY_SUITABLE':
        return (
          <AgriBadge variant="success" size="sm" className="font-bold">
            <CheckCircle2 className="w-3.5 h-3.5" />
            {t('suitability_highly')}
          </AgriBadge>
        );
      case 'MODERATELY_SUITABLE':
        return (
          <AgriBadge variant="info" size="sm">
            <AlertCircle className="w-3.5 h-3.5" />
            {t('suitability_moderate')}
          </AgriBadge>
        );
      case 'NOT_RECOMMENDED':
      default:
        return (
          <AgriBadge variant="neutral" size="sm">
            <XCircle className="w-3.5 h-3.5 text-slate-400" />
            {t('suitability_not_rec')}
          </AgriBadge>
        );
    }
  };

  return (
    <AgriCard variant="default" className="p-5 sm:p-6 mb-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-slate-100 gap-2 mb-4">
        <div>
          <div className="flex items-center gap-2">
            <Sprout className="w-5 h-5 text-agri-700" />
            <h2 className="text-base sm:text-lg font-bold text-slate-900 tracking-tight">
              {t('crop_suitability_title')}
            </h2>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            {t('crop_suitability_subtitle')} ({farmName})
          </p>
        </div>

        {/* Current Parcel Profile Summary */}
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-slate-100 text-slate-700 rounded-lg font-medium border border-slate-200">
            <Layers className="w-3.5 h-3.5 text-slate-500" />
            {soil_type || t('unspecified_soil')}
          </span>
          <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-slate-100 text-slate-700 rounded-lg font-medium border border-slate-200">
            <Droplets className="w-3.5 h-3.5 text-sky-600" />
            {water_availability || t('unspecified_water')}
          </span>
          <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-50 text-emerald-800 rounded-lg font-bold border border-emerald-200">
            <Calendar className="w-3.5 h-3.5 text-emerald-600" />
            {isKn ? season_name_kn || current_season : season_name_en || current_season}
          </span>
        </div>
      </div>

      {/* Season Selector Filter Chips */}
      <div className="flex flex-wrap items-center gap-1.5 pb-2 mb-4">
        <span className="text-xs font-semibold text-slate-600 shrink-0 mr-1">
          {t('label_season')}
        </span>
        {seasonOptions.map((opt) => {
          const isSelected = selectedSeason === opt.id;
          return (
            <button
              key={opt.id ?? 'default'}
              type="button"
              onClick={() => onSelectSeason(opt.id)}
              className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors shrink-0 ${
                isSelected
                  ? 'bg-agri-700 text-white border-agri-800 shadow-xs'
                  : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
              }`}
            >
              {opt.label}
            </button>
          );
        })}
      </div>

      {/* Recommendations Grid */}
      {recommendations.length === 0 ? (
        <div className="p-6 text-center bg-slate-50 rounded-xl border border-dashed border-slate-200 text-slate-500 text-xs">
          <Info className="w-6 h-6 mx-auto mb-2 text-slate-400" />
          <p className="font-medium">
            {isKn ? disclaimer_kn : disclaimer_en}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
          {recommendations.map((rec) => {
            const isRec = rec.suitability === 'HIGHLY_SUITABLE';
            const isModerate = rec.suitability === 'MODERATELY_SUITABLE';

            return (
              <div
                key={rec.crop_id}
                className={`p-3.5 rounded-xl border transition-all ${
                  isRec
                    ? 'bg-emerald-50/40 border-emerald-300'
                    : isModerate
                    ? 'bg-sky-50/30 border-sky-200'
                    : 'bg-slate-50/50 border-slate-200 opacity-90'
                }`}
              >
                {/* Crop Name & Suitability Badge */}
                <div className="flex items-start justify-between gap-2 mb-1.5">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900 leading-snug">
                      {isKn ? rec.name_kn : rec.name_en}
                    </h3>
                    <span className="text-[11px] text-slate-500 font-medium">
                      {isKn ? rec.name_en : rec.name_kn}
                    </span>
                  </div>
                  {getTierBadge(rec.suitability)}
                </div>

                {/* Criteria basis tags */}
                {rec.criteria && (
                  <div className="flex flex-wrap gap-1 mb-2 text-[10px]">
                    <span
                      className={`px-1.5 py-0.5 rounded font-medium ${
                        rec.criteria.season_match
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-slate-200 text-slate-700'
                      }`}
                    >
                      {rec.criteria.season_match
                        ? t('criteria_season_match')
                        : t('criteria_season_mismatch')}
                    </span>
                    <span className="px-1.5 py-0.5 rounded font-medium bg-slate-100 text-slate-700">
                      {t('criteria_soil')}: {rec.criteria.soil_suitability}
                    </span>
                    <span
                      className={`px-1.5 py-0.5 rounded font-medium ${
                        rec.criteria.water_sufficient
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-rose-100 text-rose-800'
                      }`}
                    >
                      {t('label_water')}{' '}
                      {rec.criteria.water_sufficient
                        ? t('water_sufficient')
                        : t('water_deficient')}
                    </span>
                  </div>
                )}

                {/* Explainable Reasoning */}
                <p className="text-xs text-slate-700 leading-relaxed font-normal">
                  {isKn ? rec.reason_kn : rec.reason_en}
                </p>
              </div>
            );
          })}
        </div>
      )}

      {/* Footer / Disclaimers */}
      <div className="mt-4 pt-3 border-t border-slate-100 flex flex-col sm:flex-row items-start sm:items-center justify-between text-[11px] text-slate-500 gap-1.5">
        <p className="italic">
          {isKn ? disclaimer_kn : disclaimer_en}
        </p>
        {rule_source && (
          <span className="shrink-0 font-medium text-slate-600">
            {t('label_rule_source')} {rule_source}
          </span>
        )}
      </div>
    </AgriCard>
  );
};
