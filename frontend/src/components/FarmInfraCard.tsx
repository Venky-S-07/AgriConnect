import React from 'react';
import { Droplets, Gauge, Layers, MapPin, Edit3, Compass } from 'lucide-react';
import { FarmRecord } from '../services/api';
import { AgriCard } from './AgriCard';
import { AgriBadge } from './AgriBadge';
import { AgriButton } from './AgriButton';

export interface FarmInfraCardProps {
  farm: FarmRecord;
  onEditFarm: (farm: FarmRecord) => void;
  t: (key: string) => string;
  lang?: string;
}

export const FarmInfraCard: React.FC<FarmInfraCardProps> = ({
  farm,
  onEditFarm,
  t,
  lang = 'en',
}) => {
  const acresLabel = lang === 'kn' ? 'ಎಕರೆ' : 'Acres';

  return (
    <AgriCard variant="default" padding="md" className="mb-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-200">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold text-agri-700 uppercase tracking-wider">
              {t('farm_selector_title')}
            </span>
            <AgriBadge variant="neutral" size="sm">
              {farm.area_acres} {acresLabel}
            </AgriBadge>
          </div>
          <h3 className="text-base font-bold text-slate-900 mt-0.5">
            {farm.name}
          </h3>
        </div>

        <AgriButton
          variant="outline"
          size="sm"
          icon={<Edit3 className="w-3.5 h-3.5" />}
          onClick={() => onEditFarm(farm)}
        >
          {t('btn_edit_farm')}
        </AgriButton>
      </div>

      {/* 4-Item Infrastructure Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-4">
        {/* Soil & Land */}
        <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200/80 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-600 mb-1">
              <Layers className="w-4 h-4 text-amber-700" />
              <span>{t('card_soil')}</span>
            </div>
            <p className="text-sm font-bold text-slate-900">
              {farm.soil_type}
            </p>
          </div>
          <span className="text-[11px] text-slate-600 font-medium mt-2 pt-2 border-t border-slate-200/60 block">
            {farm.area_acres} {acresLabel}
          </span>
        </div>

        {/* Water Source & Availability */}
        <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200/80 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-600 mb-1">
              <Droplets className="w-4 h-4 text-sky-600" />
              <span>{t('card_water')}</span>
            </div>
            <p className="text-sm font-bold text-slate-900">
              {farm.water_source}
            </p>
          </div>
          <span className="text-[11px] text-slate-600 font-medium mt-2 pt-2 border-t border-slate-200/60 flex items-center justify-between">
            <span>{lang === 'kn' ? 'ಲಭ್ಯತೆ:' : 'Availability:'}</span>
            <strong className="text-slate-800 font-semibold">{farm.water_availability}</strong>
          </span>
        </div>

        {/* Irrigation & Pump Rate */}
        <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200/80 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-600 mb-1">
              <Gauge className="w-4 h-4 text-emerald-700" />
              <span>{t('card_irrigation')}</span>
            </div>
            <p className="text-sm font-bold text-slate-900">
              {farm.irrigation_type}
            </p>
          </div>
          <div className="text-[11px] text-slate-600 font-medium mt-2 pt-2 border-t border-slate-200/60 flex items-center justify-between gap-1">
            <span className="truncate">{t('card_pump')}:</span>
            <span className="font-semibold text-slate-800">
              {farm.pump_discharge_rate ? `${farm.pump_discharge_rate} L/h` : 'N/A'}
            </span>
          </div>
        </div>

        {/* Location & GPS */}
        <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200/80 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-600 mb-1">
              <MapPin className="w-4 h-4 text-rose-600" />
              <span>{t('card_location')}</span>
            </div>
            <p className="text-sm font-bold text-slate-900 font-mono">
              {farm.latitude.toFixed(4)}, {farm.longitude.toFixed(4)}
            </p>
          </div>
          <div className="text-[11px] text-slate-600 font-medium mt-2 pt-2 border-t border-slate-200/60 flex items-center justify-between">
            <span className="flex items-center gap-1">
              <Compass className="w-3 h-3 text-slate-400" />
              <span>{lang === 'kn' ? 'ಮೂಲ:' : 'Source:'}</span>
            </span>
            <AgriBadge variant="neutral" size="sm">
              {farm.pump_rate_provenance || 'Default'}
            </AgriBadge>
          </div>
        </div>
      </div>
    </AgriCard>
  );
};
