import React from 'react';
import { Sprout, Compass, CloudSun, Layers, ShieldCheck } from 'lucide-react';

export type NavigationTab = 'dashboard' | 'advisory' | 'weather' | 'farms' | 'settings';

export interface BottomNavProps {
  activeTab: NavigationTab;
  onSelectTab: (tab: NavigationTab) => void;
  t: (key: string) => string;
}

export const BottomNav: React.FC<BottomNavProps> = ({
  activeTab,
  onSelectTab,
  t,
}) => {
  const tabs: Array<{
    id: NavigationTab;
    label: string;
    icon: React.ReactNode;
  }> = [
    {
      id: 'dashboard',
      label: t('nav_dashboard') || 'My Farm',
      icon: <Sprout className="w-5 h-5" />,
    },
    {
      id: 'advisory',
      label: t('nav_advisory') || 'Advisory',
      icon: <Compass className="w-5 h-5" />,
    },
    {
      id: 'weather',
      label: t('nav_weather') || 'Weather',
      icon: <CloudSun className="w-5 h-5" />,
    },
    {
      id: 'farms',
      label: t('nav_farms') || 'Parcels',
      icon: <Layers className="w-5 h-5" />,
    },
    {
      id: 'settings',
      label: t('nav_settings') || 'Settings',
      icon: <ShieldCheck className="w-5 h-5" />,
    },
  ];

  return (
    <nav
      className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-white/95 backdrop-blur-md border-t border-slate-200 shadow-lg px-2 py-1"
      style={{ paddingBottom: 'calc(0.25rem + env(safe-area-inset-bottom, 0px))' }}
      aria-label="Mobile Navigation"
    >
      <div className="grid grid-cols-5 gap-1 max-w-md mx-auto">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onSelectTab(tab.id)}
              aria-current={isActive ? 'page' : undefined}
              className={`flex flex-col items-center justify-center py-1.5 px-1 rounded-xl transition-all duration-150 active:scale-95 select-none min-h-[48px] ${
                isActive
                  ? 'text-agri-700 bg-agri-50 font-bold'
                  : 'text-slate-600 hover:text-slate-900 font-medium'
              }`}
            >
              <div className="relative">
                {tab.icon}
                {isActive && (
                  <span className="absolute -bottom-1 left-1/2 -translate-x-1/2 w-1 h-1 bg-agri-700 rounded-full" />
                )}
              </div>
              <span className="text-[11px] sm:text-xs tracking-tight truncate max-w-full mt-0.5">
                {tab.label}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
};
