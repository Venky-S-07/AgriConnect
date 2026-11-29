import React from 'react';
import { User, Phone, Download, LogOut, Sprout } from 'lucide-react';
import { FarmerProfile, FarmRecord } from '../services/api';
import { AgriCard } from './AgriCard';
import { AgriButton } from './AgriButton';

export interface FarmHeaderProps {
  farmer: FarmerProfile;
  activeFarm?: FarmRecord | null;
  activeCropName?: string | null;
  activeCropStage?: string | null;
  lang?: string;
  onExportData: () => void;
  onLogout: () => void;
  t: (key: string) => string;
}

export const FarmHeader: React.FC<FarmHeaderProps> = ({
  farmer,
  activeFarm,
  activeCropName,
  activeCropStage,
  lang,
  onExportData,
  onLogout,
  t,
}) => {
  return (
    <AgriCard variant="default" padding="md" className="mb-6">
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        {/* Farmer & Active Farm Context */}
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold text-agri-700 tracking-wider uppercase">
              {t('dashboard_welcome')}
            </span>
            {activeFarm && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-agri-100 text-agri-900 border border-agri-300">
                <Sprout className="w-3 h-3 text-agri-700" />
                {activeFarm.name}
              </span>
            )}
          </div>

          <h1 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            <User className="w-6 h-6 text-agri-700" />
            <span>{farmer.full_name || 'Farmer'}</span>
          </h1>

          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-600 font-medium pt-0.5">
            <span className="flex items-center gap-1 text-slate-700">
              <Phone className="w-3.5 h-3.5 text-slate-500" />
              <span>{farmer.phone_number}</span>
            </span>
            <span aria-hidden="true">•</span>
            <span>{t('language')}: <strong>{(lang || farmer.preferred_lang).toUpperCase()}</strong></span>
            {activeFarm && (
              <>
                <span aria-hidden="true">•</span>
                <span>{activeFarm.area_acres} Acres ({activeFarm.soil_type})</span>
              </>
            )}
            {activeCropName && (
              <>
                <span aria-hidden="true">•</span>
                <span className="text-agri-800 font-semibold">
                  {activeCropName}{activeCropStage ? ` • ${activeCropStage}` : ''}
                </span>
              </>
            )}
          </div>
        </div>

        {/* Header Action Buttons */}
        <div className="flex flex-wrap items-center gap-2.5 w-full md:w-auto">
          <AgriButton
            variant="outline"
            size="sm"
            icon={<Download className="w-3.5 h-3.5" />}
            onClick={onExportData}
            title={t('btn_export_data')}
          >
            {t('btn_export_data')}
          </AgriButton>

          <AgriButton
            variant="ghost"
            size="sm"
            icon={<LogOut className="w-3.5 h-3.5 text-rose-600" />}
            onClick={onLogout}
            title={t('btn_logout')}
            className="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
          >
            {t('btn_logout')}
          </AgriButton>
        </div>
      </div>
    </AgriCard>
  );
};
