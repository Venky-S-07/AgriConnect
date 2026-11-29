import React from 'react';
import { MarketPriceResponse } from '../types/market';
import { AgriCard } from './AgriCard';
import { AgriBadge } from './AgriBadge';
import { TrendingUp, Store, Info, Calendar, MapPin } from 'lucide-react';

interface MarketPriceCardProps {
  data: MarketPriceResponse | null;
  loading: boolean;
  error: string | null;
  lang: 'en' | 'kn';
  t: (key: string, params?: Record<string, string | number>) => string;
}

export const MarketPriceCard: React.FC<MarketPriceCardProps> = ({
  data,
  loading,
  error,
  lang,
  t,
}) => {
  if (loading) {
    return (
      <AgriCard className="p-5 sm:p-6 animate-pulse">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center space-x-3">
            <Store className="w-5 h-5 text-agri-700" />
            <h2 className="text-base sm:text-lg font-bold text-slate-900">{t('market_intelligence_title')}</h2>
          </div>
          <div className="h-5 bg-slate-200 rounded-full w-20" />
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
          <div className="h-24 bg-slate-100 rounded-xl" />
          <div className="h-24 bg-slate-100 rounded-xl" />
          <div className="h-24 bg-slate-100 rounded-xl" />
        </div>
        <p className="text-slate-500 text-xs text-center font-medium">{t('loading_market_prices')}</p>
      </AgriCard>
    );
  }

  if (error || !data) {
    return (
      <AgriCard variant="warning" className="p-5 sm:p-6">
        <div className="flex items-start gap-3">
          <Store className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base sm:text-lg font-bold text-amber-950">{t('market_intelligence_title')}</h2>
            <p className="text-amber-900 text-xs sm:text-sm mt-1">
              {error || t('market_prices_unavailable')}
            </p>
          </div>
        </div>
      </AgriCard>
    );
  }

  const getSignalBadge = (signal: string) => {
    switch (signal) {
      case 'ABOVE_BENCHMARK':
      case 'ABOVE_SEASONAL_RANGE':
        return <AgriBadge variant="success">{t('signal_above_benchmark')}</AgriBadge>;
      case 'NEAR_BENCHMARK':
      case 'WITHIN_SEASONAL_RANGE':
        return <AgriBadge variant="neutral">{t('signal_near_benchmark')}</AgriBadge>;
      case 'BELOW_BENCHMARK':
      case 'BELOW_SEASONAL_RANGE':
        return <AgriBadge variant="warning">{t('signal_below_benchmark')}</AgriBadge>;
      default:
        return <AgriBadge variant="neutral">{t('signal_unsupported')}</AgriBadge>;
    }
  };

  const getProximityBadge = (status: string, distKm: number | null) => {
    if (status === 'GEO_RANKED' && distKm != null) {
      return (
        <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700 bg-emerald-100/70 px-2 py-0.5 rounded-full">
          <MapPin className="w-3 h-3" />
          {distKm} km
        </span>
      );
    }
    if (status === 'DISTRICT_MATCH') {
      return (
        <span className="inline-flex items-center text-[11px] font-medium text-blue-700 bg-blue-100/70 px-2 py-0.5 rounded-full">
          {t('proximity_district_mandi')}
        </span>
      );
    }
    return (
      <span className="inline-flex items-center text-[11px] font-medium text-gray-600 bg-gray-100 px-2 py-0.5 rounded-full">
        {t('proximity_state_level')}
      </span>
    );
  };

  const getProvenanceBadge = (prov: string) => {
    switch (prov) {
      case 'live':
        return <AgriBadge variant="success" size="sm">{t('weather_live')}</AgriBadge>;
      case 'cached':
        return <AgriBadge variant="warning" size="sm">{t('badge_stale_data')}</AgriBadge>;
      default:
        return <AgriBadge variant="warning" size="sm">{t('spray_status_unsupported')}</AgriBadge>;
    }
  };

  const getBenchmarkTypeLabel = (type: string | null) => {
    if (type === 'GOVERNMENT_MSP') return t('benchmark_type_msp');
    if (type === 'GOVERNMENT_FRP') return t('benchmark_type_frp');
    if (type === 'STATE_PRICE_BULLETIN') return t('benchmark_type_bulletin');
    return t('benchmark_type_general');
  };

  const cropName = lang === 'kn' ? data.crop_name_kn : data.crop_name_en;
  const reasoning = lang === 'kn' ? data.sell_vs_store.reasoning_kn : data.sell_vs_store.reasoning_en;
  const disclaimer = lang === 'kn' ? data.disclaimer_kn : data.disclaimer_en;

  return (
    <AgriCard className="p-5 sm:p-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4 mb-4">
        <div className="flex items-center space-x-3">
          <Store className="w-5 h-5 text-agri-700 shrink-0" />
          <div>
            <h2 className="text-base sm:text-lg font-bold text-slate-900 tracking-tight">{t('market_intelligence_title')}</h2>
            <p className="text-xs text-slate-500">
              {cropName} • {t('label_season')} {data.current_season}
              {data.farm_district && ` • ${data.farm_district}`}
            </p>
          </div>
        </div>
        <div className="flex items-center space-x-2">
          {getProvenanceBadge(data.data_provenance)}
          {data.price_date && (
            <span className="text-xs text-slate-500 flex items-center gap-1">
              <Calendar className="w-3.5 h-3.5" />
              {data.price_date}
            </span>
          )}
        </div>
      </div>

      {/* APMC Mandi Prices */}
      <div className="mb-5">
        <div className="flex items-center justify-between gap-2 mb-3">
          <h3 className="text-sm font-semibold text-slate-800">{t('nearest_mandis_title')}</h3>
          <span className="text-[11px] text-slate-500">
            {t('mandi_proximity_hint')}
          </span>
        </div>

        {data.data_provenance === 'unavailable' ? (
          <div className="p-4 rounded-xl bg-amber-50/70 border border-amber-200 flex items-start gap-3">
            <Info className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
            <div className="text-xs sm:text-sm text-amber-950 space-y-1">
              <p className="font-semibold">{t('market_prices_unavailable')}</p>
              <p className="text-xs text-amber-900">{reasoning}</p>
            </div>
          </div>
        ) : data.nearest_mandis.length === 0 ? (
          <p className="text-sm text-slate-600 bg-slate-50 p-3.5 rounded-xl border border-slate-200">
            {t('no_mandi_prices_found')}
          </p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {data.nearest_mandis.map((mandi, idx) => (
              <div key={idx} className="bg-emerald-50/50 border border-emerald-100 rounded-lg p-3">
                <div className="flex justify-between items-start gap-1 mb-1">
                  <span className="font-semibold text-gray-900 text-sm leading-tight">{mandi.market}</span>
                  {getProximityBadge(mandi.proximity_status, mandi.distance_km)}
                </div>
                <div className="text-xs text-gray-500 mb-2">{mandi.district}</div>
                <div className="mt-1">
                  <span className="text-xs text-gray-500">{t('label_modal_price')}: </span>
                  <span className="font-bold text-emerald-700 text-base">
                    {mandi.modal_price_inr ? `₹${mandi.modal_price_inr.toLocaleString()}/q` : '—'}
                  </span>
                </div>
                {(mandi.min_price_inr || mandi.max_price_inr) && (
                  <div className="text-xs text-gray-500 mt-1">
                    {t('label_price_range')}: ₹{mandi.min_price_inr?.toLocaleString() || '—'} – ₹{mandi.max_price_inr?.toLocaleString() || '—'}
                  </div>
                )}
                <div className="text-[11px] text-gray-400 mt-1">
                  {mandi.variety} • {mandi.arrival_date}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Current Price vs Seasonal Benchmark */}
      <div className="bg-gray-50 border border-gray-200 rounded-lg p-4 mb-4">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
          <div className="flex items-center space-x-2">
            <TrendingUp className="w-4 h-4 text-emerald-700" />
            <h3 className="text-sm font-semibold text-gray-900">{t('price_vs_benchmark_title')}</h3>
          </div>
          {getSignalBadge(data.sell_vs_store.signal)}
        </div>
        <p className="text-sm text-gray-700 leading-relaxed mb-2">{reasoning}</p>

        {data.sell_vs_store.benchmark_type && (
          <div className="flex flex-wrap items-center gap-2 text-xs text-gray-500 mt-2 pt-2 border-t border-gray-200/60">
            <span className="font-medium text-gray-600">
              {getBenchmarkTypeLabel(data.sell_vs_store.benchmark_type)}
              {data.sell_vs_store.benchmark_year && ` (${data.sell_vs_store.benchmark_year})`}
            </span>
            {data.sell_vs_store.reference_source && (
              <span className="text-gray-400">• {data.sell_vs_store.reference_source}</span>
            )}
          </div>
        )}
      </div>

      {/* Disclaimers & Attribution */}
      <div className="text-xs text-gray-500 space-y-1 border-t border-gray-100 pt-3">
        <p className="flex items-start gap-1">
          <Info className="w-3.5 h-3.5 text-gray-400 shrink-0 mt-0.5" />
          <span>{disclaimer}</span>
        </p>
        <p className="text-[11px] text-gray-400 pl-4">{data.attribution}</p>
      </div>
    </AgriCard>
  );
};
