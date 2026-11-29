import React from 'react';
import { CloudSun } from 'lucide-react';
import { WeatherCard } from './WeatherCard';
import { WeatherResponse } from '../types/weather';
import { AgriCard } from './AgriCard';

export interface WeatherSectionProps {
  weather: WeatherResponse | null;
  loading: boolean;
  error: string | null;
  farmName: string;
  hasFarms: boolean;
  t: (key: string) => string;
  lang: string;
  id?: string;
}

export const WeatherSection: React.FC<WeatherSectionProps> = ({
  weather,
  loading,
  error,
  farmName,
  hasFarms,
  t,
  lang,
  id = 'weather-section',
}) => {
  return (
    <section id={id} className="mb-8 scroll-mt-48 md:scroll-mt-36" aria-labelledby="weather-heading">
      <div className="flex items-center justify-between mb-3">
        <h2 id="weather-heading" className="text-lg font-bold text-slate-900 tracking-tight flex items-center gap-2">
          <CloudSun className="w-5 h-5 text-agri-700" />
          <span>{t('weather_section')}</span>
        </h2>
        {farmName && (
          <span className="text-xs font-semibold text-slate-700 bg-slate-100 border border-slate-200 px-2.5 py-0.5 rounded-full">
            {farmName}
          </span>
        )}
      </div>

      {!hasFarms ? (
        <AgriCard variant="default" padding="lg" className="border-dashed border-2 border-slate-300 text-center py-8">
          <div className="w-12 h-12 rounded-full bg-slate-100 text-slate-400 mx-auto flex items-center justify-center mb-3">
            <CloudSun className="w-6 h-6" />
          </div>
          <h3 className="text-sm font-bold text-slate-700 mb-1">{t('weather_no_farm_selected')}</h3>
          <p className="text-xs text-slate-600 font-medium max-w-sm mx-auto">
            {t('dashboard_no_farms')}
          </p>
        </AgriCard>
      ) : (
        <WeatherCard
          weather={weather}
          loading={loading}
          error={error}
          farmName={farmName}
          t={t}
          lang={lang}
        />
      )}
    </section>
  );
};
