import React from 'react';
import { MapPin, Plus, Sprout } from 'lucide-react';
import { FarmRecord } from '../services/api';
import { AgriButton } from './AgriButton';

export interface FarmSwitcherProps {
  farms: FarmRecord[];
  selectedFarmId: number | null;
  onSelectFarm: (farmId: number) => void;
  onAddFarm?: () => void;
  activeCropName?: string | null;
  activeCropStage?: string | null;
  t: (key: string) => string;
  lang: string;
  className?: string;
}

export const FarmSwitcher: React.FC<FarmSwitcherProps> = ({
  farms,
  selectedFarmId,
  onSelectFarm,
  onAddFarm,
  activeCropName,
  activeCropStage,
  t,
  className = '',
}) => {
  if (farms.length === 0) return null;

  const activeFarm = farms.find((f) => f.id === selectedFarmId) || farms[0];

  return (
    <div
      className={`sticky top-16 z-30 bg-white/95 backdrop-blur-md border-b border-slate-200 shadow-xs transition-all ${className}`}
    >
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-2.5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
          {/* Active Farm Quick Context */}
          <div className="flex items-center gap-2 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-agri-100 text-agri-800 flex items-center justify-center flex-shrink-0">
              <Sprout className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">
                  {t('farm_selector_title') || 'Active Farm'}:
                </span>
                <span className="text-sm font-bold text-slate-900 truncate">
                  {activeFarm.name}
                </span>
              </div>
              <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-slate-600 font-medium divide-x-0">
                <span>{activeFarm.area_acres} Acres</span>
                <span>{activeFarm.soil_type}</span>
                <span className="inline-flex items-center gap-0.5 text-slate-500">
                  <MapPin className="w-3 h-3 text-slate-400" />
                  {activeFarm.latitude.toFixed(2)}°, {activeFarm.longitude.toFixed(2)}°
                </span>
                {activeCropName && (
                  <span className="inline-flex items-center gap-1 text-agri-800 bg-agri-50 border border-agri-200 px-1.5 py-0.5 rounded font-semibold">
                    {activeCropName}{activeCropStage ? ` (${activeCropStage})` : ''}
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* Farm Switcher Pills & Add Button */}
          <div className="flex items-center gap-2 overflow-x-auto no-scrollbar pb-0.5">
            {farms.length > 1 && (
              <div className="flex items-center gap-1.5 bg-slate-100/90 p-1 rounded-xl border border-slate-200">
                {farms.map((f) => {
                  const isSelected = f.id === selectedFarmId;
                  return (
                    <button
                      key={f.id}
                      type="button"
                      onClick={() => onSelectFarm(f.id)}
                      aria-pressed={isSelected}
                      className={`px-3 py-1.5 min-h-[34px] text-xs font-semibold rounded-lg transition-all whitespace-nowrap select-none ${
                        isSelected
                          ? 'bg-agri-700 text-white shadow-xs font-bold'
                          : 'text-slate-700 hover:text-slate-900 hover:bg-white/80'
                      }`}
                    >
                      {f.name}
                    </button>
                  );
                })}
              </div>
            )}

            {onAddFarm && (
              <AgriButton
                variant="secondary"
                size="sm"
                icon={<Plus className="w-3.5 h-3.5" />}
                onClick={onAddFarm}
                title={t('farm_wizard_title') || 'Add New Farm Parcel'}
                className="whitespace-nowrap flex-shrink-0"
              >
                {t('btn_new_parcel')}
              </AgriButton>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
