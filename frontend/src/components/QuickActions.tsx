import React from 'react';
import { Sprout, PlusCircle, MapPin, Download, ArrowUpCircle, Zap, Compass } from 'lucide-react';
import { CropRecord, FarmRecord } from '../services/api';

export interface QuickActionsProps {
  selectedFarm?: FarmRecord | null;
  activeCrop?: CropRecord | null;
  onUpdateStage?: (crop: CropRecord) => void;
  onAddCrop?: (farmId: number) => void;
  onEditFarm?: (farm: FarmRecord) => void;
  onAddFarm?: () => void;
  onExportData?: () => void;
  onViewAdvisory?: () => void;
  t: (key: string) => string;
  lang?: string;
}

export const QuickActions: React.FC<QuickActionsProps> = ({
  selectedFarm,
  activeCrop,
  onUpdateStage,
  onAddCrop,
  onEditFarm,
  onAddFarm,
  onExportData,
  onViewAdvisory,
  t,
  lang: _lang = 'en',
}) => {
  void _lang;
  return (
    <div className="mb-8">
      <div className="flex items-center gap-2 mb-3">
        <Zap className="w-4 h-4 text-agri-700" />
        <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
          {t('quick_actions_title')}
        </h2>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {/* 1. Update Crop Stage (if active crop exists) */}
        {activeCrop && onUpdateStage && (
          <button
            type="button"
            onClick={() => onUpdateStage(activeCrop)}
            className="flex flex-col items-start justify-between p-3.5 min-h-[90px] rounded-xl bg-white border border-slate-200 hover:border-agri-500 hover:bg-agri-50/50 shadow-xs transition-all text-left group"
          >
            <div className="w-9 h-9 rounded-lg bg-agri-100 text-agri-800 flex items-center justify-center group-hover:bg-agri-700 group-hover:text-white transition-colors">
              <ArrowUpCircle className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-900 block group-hover:text-agri-900">
                {t('btn_update_stage')}
              </span>
              <span className="text-[11px] text-slate-500 font-medium line-clamp-1">
                {activeCrop.current_stage}
              </span>
            </div>
          </button>
        )}

        {/* 2. Add / Register Crop */}
        {selectedFarm && onAddCrop && (
          <button
            type="button"
            onClick={() => onAddCrop(selectedFarm.id)}
            className="flex flex-col items-start justify-between p-3.5 min-h-[90px] rounded-xl bg-white border border-slate-200 hover:border-agri-500 hover:bg-agri-50/50 shadow-xs transition-all text-left group"
          >
            <div className="w-9 h-9 rounded-lg bg-emerald-100 text-emerald-800 flex items-center justify-center group-hover:bg-emerald-700 group-hover:text-white transition-colors">
              <Sprout className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-900 block group-hover:text-emerald-900">
                {t('btn_add_crop')}
              </span>
              <span className="text-[11px] text-slate-500 font-medium">
                {selectedFarm.name}
              </span>
            </div>
          </button>
        )}

        {/* 3. Edit Farm Location / Coordinates */}
        {selectedFarm && onEditFarm && (
          <button
            type="button"
            onClick={() => onEditFarm(selectedFarm)}
            className="flex flex-col items-start justify-between p-3.5 min-h-[90px] rounded-xl bg-white border border-slate-200 hover:border-agri-500 hover:bg-agri-50/50 shadow-xs transition-all text-left group"
          >
            <div className="w-9 h-9 rounded-lg bg-sky-100 text-sky-800 flex items-center justify-center group-hover:bg-sky-700 group-hover:text-white transition-colors">
              <MapPin className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-900 block group-hover:text-sky-900">
                {t('btn_edit_farm')}
              </span>
              <span className="text-[11px] text-slate-500 font-medium">
                {t('btn_edit_farm_details')}
              </span>
            </div>
          </button>
        )}

        {/* 4. Add New Farm Parcel */}
        {onAddFarm && (
          <button
            type="button"
            onClick={onAddFarm}
            className="flex flex-col items-start justify-between p-3.5 min-h-[90px] rounded-xl bg-white border border-slate-200 hover:border-agri-500 hover:bg-agri-50/50 shadow-xs transition-all text-left group"
          >
            <div className="w-9 h-9 rounded-lg bg-amber-100 text-amber-800 flex items-center justify-center group-hover:bg-amber-700 group-hover:text-white transition-colors">
              <PlusCircle className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-900 block group-hover:text-amber-900">
                + {t('nav_farms')}
              </span>
              <span className="text-[11px] text-slate-500 font-medium">
                {t('btn_new_parcel')}
              </span>
            </div>
          </button>
        )}

        {/* 5. View Farm Advisory & Risks */}
        {selectedFarm && onViewAdvisory && (
          <button
            type="button"
            onClick={onViewAdvisory}
            className="flex flex-col items-start justify-between p-3.5 min-h-[90px] rounded-xl bg-white border border-slate-200 hover:border-emerald-500 hover:bg-emerald-50/50 shadow-xs transition-all text-left group"
          >
            <div className="w-9 h-9 rounded-lg bg-emerald-100 text-emerald-800 flex items-center justify-center group-hover:bg-emerald-700 group-hover:text-white transition-colors">
              <Compass className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-900 block group-hover:text-emerald-900">
                {t('btn_view_advisory')}
              </span>
              <span className="text-[11px] text-slate-500 font-medium">
                {t('btn_weather_risks')}
              </span>
            </div>
          </button>
        )}

        {/* 6. Export Farm Data */}
        {onExportData && (
          <button
            type="button"
            onClick={onExportData}
            className="flex flex-col items-start justify-between p-3.5 min-h-[90px] rounded-xl bg-white border border-slate-200 hover:border-agri-500 hover:bg-agri-50/50 shadow-xs transition-all text-left group"
          >
            <div className="w-9 h-9 rounded-lg bg-slate-100 text-slate-800 flex items-center justify-center group-hover:bg-slate-700 group-hover:text-white transition-colors">
              <Download className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-900 block group-hover:text-slate-900">
                {t('btn_export_data')}
              </span>
              <span className="text-[11px] text-slate-500 font-medium">
                JSON Backup
              </span>
            </div>
          </button>
        )}
      </div>
    </div>
  );
};
