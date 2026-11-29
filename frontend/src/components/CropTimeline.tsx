import React from 'react';
import { Calendar, CheckCircle2, ChevronRight, Clock, Plus, Sprout, Tag } from 'lucide-react';
import { CatalogCrop, CropRecord } from '../services/api';
import { AgriCard } from './AgriCard';
import { AgriBadge } from './AgriBadge';
import { AgriButton } from './AgriButton';

export interface CropTimelineProps {
  activeCrop?: CropRecord | null;
  cropMeta?: CatalogCrop | null;
  catalog: CatalogCrop[];
  farmName: string;
  onUpdateStage: (crop: CropRecord) => void;
  onDeactivateCrop: (cropRecordId: number) => void;
  onAddCrop: () => void;
  t: (key: string) => string;
  lang: string;
}

export const CropTimeline: React.FC<CropTimelineProps> = ({
  activeCrop,
  cropMeta,
  farmName,
  onUpdateStage,
  onDeactivateCrop,
  onAddCrop,
  t,
  lang,
}) => {
  if (!activeCrop) {
    return (
      <AgriCard variant="default" padding="md" className="mb-6 border-dashed border-2 border-slate-300">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 py-2">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-slate-100 text-slate-500 flex items-center justify-center flex-shrink-0">
              <Sprout className="w-5 h-5 text-slate-400" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-800">
                {t('dashboard_no_active_crop')}
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">
                {farmName} — Register your active cultivation cycle to receive stage-specific agronomic tracking.
              </p>
            </div>
          </div>
          <AgriButton
            variant="primary"
            size="sm"
            icon={<Plus className="w-4 h-4" />}
            onClick={onAddCrop}
            className="w-full sm:w-auto"
          >
            {t('btn_add_crop')}
          </AgriButton>
        </div>
      </AgriCard>
    );
  }

  // Calculate days since sowing
  const sowingDateObj = new Date(activeCrop.sowing_date);
  const now = new Date();
  const diffTime = Math.max(0, now.getTime() - sowingDateObj.getTime());
  const daysElapsed = Math.floor(diffTime / (1000 * 60 * 60 * 24));

  // Localized date formatting
  const formattedSowingDate = (() => {
    try {
      return sowingDateObj.toLocaleDateString(lang === 'kn' ? 'kn-IN' : 'en-IN', {
        timeZone: 'Asia/Kolkata',
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      });
    } catch {
      return activeCrop.sowing_date;
    }
  })();

  const cropName = cropMeta
    ? lang === 'kn'
      ? cropMeta.name_kn
      : cropMeta.name_en
    : activeCrop.crop_id.toUpperCase();

  const stages = cropMeta?.stages || [];
  const currentStageIdx = stages.findIndex((s) => s.stage_id === activeCrop.current_stage);

  return (
    <AgriCard variant="accent" padding="md" className="mb-6">
      <div className="space-y-4">
        {/* Top Context Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-agri-200">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-xl bg-agri-700 text-white flex items-center justify-center shadow-xs flex-shrink-0">
              <Sprout className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold text-agri-800 uppercase tracking-wider">
                  {t('dashboard_active_crop')}
                </span>
                <span className="text-xs text-agri-700 font-semibold">• {farmName}</span>
              </div>
              <h2 className="text-lg font-bold text-agri-950 flex items-center gap-2">
                <span>{cropName}</span>
                {cropMeta && cropMeta.typical_duration_days && (
                  <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-agri-100 text-agri-900 border border-agri-300">
                    ~{cropMeta.typical_duration_days} Days Total
                  </span>
                )}
              </h2>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <AgriBadge variant="success" size="md" dot>
              {activeCrop.current_stage}
            </AgriBadge>
          </div>
        </div>

        {/* Sowing Duration & Milestone Stats */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div className="p-3 bg-white/90 rounded-xl border border-agri-200/90 flex items-center gap-2.5">
            <Clock className="w-4 h-4 text-agri-700 flex-shrink-0" />
            <div>
              <span className="text-slate-500 block text-[11px] font-medium">{t('crop_sown_days_ago').replace('{days}', String(daysElapsed))}</span>
              <strong className="text-slate-900 text-sm font-bold">
                {daysElapsed} {lang === 'kn' ? 'ದಿನಗಳು' : 'Days Elapsed'}
              </strong>
            </div>
          </div>

          <div className="p-3 bg-white/90 rounded-xl border border-agri-200/90 flex items-center gap-2.5">
            <Calendar className="w-4 h-4 text-agri-700 flex-shrink-0" />
            <div>
              <span className="text-slate-500 block text-[11px] font-medium">{t('label_sowing_date')}</span>
              <strong className="text-slate-900 text-sm font-bold">{formattedSowingDate}</strong>
            </div>
          </div>

          <div className="p-3 bg-white/90 rounded-xl border border-agri-200/90 flex items-center gap-2.5">
            <Tag className="w-4 h-4 text-agri-700 flex-shrink-0" />
            <div>
              <span className="text-slate-500 block text-[11px] font-medium">{t('label_current_stage')}</span>
              <strong className="text-agri-900 text-sm font-bold">{activeCrop.current_stage}</strong>
            </div>
          </div>
        </div>

        {/* Visual Crop Stage Progression Stepper */}
        {stages.length > 0 && (
          <div className="pt-2">
            <div className="flex items-center justify-between text-xs font-semibold text-agri-900 mb-2">
              <span className="uppercase tracking-wider">{t('crop_stage_progress')}</span>
              {currentStageIdx >= 0 && (
                <span className="text-agri-800">
                  Step {currentStageIdx + 1} of {stages.length}
                </span>
              )}
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 lg:grid-cols-6 gap-2">
              {stages.map((st, idx) => {
                const isPassed = currentStageIdx >= 0 && idx < currentStageIdx;
                const isCurrent = currentStageIdx === idx;
                const label = lang === 'kn' ? st.label_kn : st.label_en;

                return (
                  <div
                    key={st.stage_id}
                    className={`p-2.5 rounded-xl border text-center transition-all ${
                      isCurrent
                        ? 'bg-agri-700 text-white border-agri-800 shadow-sm font-bold ring-2 ring-agri-500 ring-offset-1'
                        : isPassed
                        ? 'bg-emerald-50 text-emerald-900 border-emerald-300 font-semibold'
                        : 'bg-white/80 text-slate-500 border-slate-200 font-medium'
                    }`}
                  >
                    <div className="flex items-center justify-center mb-1">
                      {isPassed ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                      ) : isCurrent ? (
                        <span className="w-2 h-2 rounded-full bg-white animate-pulse" />
                      ) : (
                        <span className="text-[10px] text-slate-400">#{idx + 1}</span>
                      )}
                    </div>
                    <span className="text-xs block leading-tight line-clamp-1">{label}</span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Action Controls */}
        <div className="pt-2 flex flex-wrap items-center gap-2.5">
          <AgriButton
            variant="primary"
            size="sm"
            icon={<ChevronRight className="w-3.5 h-3.5" />}
            onClick={() => onUpdateStage(activeCrop)}
          >
            {t('btn_update_stage')}
          </AgriButton>

          <AgriButton
            variant="outline"
            size="sm"
            onClick={() => onDeactivateCrop(activeCrop.crop_record_id)}
            className="text-slate-700"
          >
            {t('btn_deactivate_crop')}
          </AgriButton>
        </div>
      </div>
    </AgriCard>
  );
};
