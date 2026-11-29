import React from 'react';
import { Sprout, Compass, Globe, User, LogOut, CloudSun, Layers, ShieldCheck } from 'lucide-react';
import { FarmerProfile } from '../services/api';
import { NavigationTab } from './BottomNav';

interface NavbarProps {
  currentLang: string;
  onLanguageChange: (lang: string) => void;
  translations: Record<string, string>;
  farmer?: FarmerProfile | null;
  activeTab?: NavigationTab;
  onSelectTab?: (tab: NavigationTab) => void;
  onLogout?: () => void;
  onOpenAuth?: () => void;
  onBrandClick?: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentLang,
  onLanguageChange,
  translations,
  farmer,
  activeTab = 'dashboard',
  onSelectTab,
  onLogout,
  onOpenAuth,
  onBrandClick,
}) => {
  const navItems: Array<{
    id: NavigationTab;
    label: string;
    icon: React.ReactNode;
  }> = [
    {
      id: 'dashboard',
      label: translations.nav_dashboard || 'My Farm',
      icon: <Sprout className="w-4 h-4" />,
    },
    {
      id: 'advisory',
      label: translations.nav_advisory || 'Advisory',
      icon: <Compass className="w-4 h-4" />,
    },
    {
      id: 'weather',
      label: translations.nav_weather || 'Weather',
      icon: <CloudSun className="w-4 h-4" />,
    },
    {
      id: 'farms',
      label: translations.nav_farms || 'Parcels',
      icon: <Layers className="w-4 h-4" />,
    },
    {
      id: 'settings',
      label: translations.nav_settings || 'Settings',
      icon: <ShieldCheck className="w-4 h-4" />,
    },
  ];

  return (
    <header className="bg-white border-b border-gray-200 sticky top-0 z-40 shadow-xs">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Brand Logo & Title */}
          <div
            onClick={onBrandClick}
            className={`flex items-center space-x-3 select-none ${onBrandClick ? 'cursor-pointer' : ''}`}
            role={onBrandClick ? 'button' : undefined}
            tabIndex={onBrandClick ? 0 : undefined}
            onKeyDown={(e) => {
              if (onBrandClick && (e.key === 'Enter' || e.key === ' ')) {
                e.preventDefault();
                onBrandClick();
              }
            }}
          >
            <div className="bg-agri-700 p-2 rounded-xl text-white shadow-sm flex items-center justify-center">
              <Sprout className="w-6 h-6" />
            </div>
            <div>
              <span className="text-xl font-bold text-gray-900 tracking-tight block">
                {translations.app_name || 'AgriConnect'}
              </span>
              <span className="text-xs text-slate-600 font-medium hidden xl:block">
                {translations.app_tagline}
              </span>
            </div>
          </div>

          {/* Center Navigation Links for Desktop (when farmer is logged in) */}
          {farmer && onSelectTab && (
            <nav className="hidden md:flex items-center space-x-1 lg:space-x-1.5" aria-label="Desktop Navigation">
              {navItems.map((item) => {
                const isActive = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => onSelectTab(item.id)}
                    className={`inline-flex items-center gap-1.5 px-2.5 lg:px-3 py-2 rounded-lg text-xs font-semibold whitespace-nowrap transition-all select-none ${
                      isActive
                        ? 'bg-agri-50 text-agri-800 border border-agri-200 shadow-xs'
                        : 'text-slate-700 hover:text-agri-700 hover:bg-slate-50'
                    }`}
                  >
                    <span className={isActive ? 'text-agri-700' : 'text-slate-500'}>{item.icon}</span>
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </nav>
          )}

          {/* Right Action Controls */}
          <div className="flex items-center space-x-3">
            {farmer ? (
              <div className="flex items-center space-x-2">
                <div className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 bg-emerald-50 border border-emerald-300 rounded-lg text-xs font-semibold text-emerald-900">
                  <User className="w-3.5 h-3.5" />
                  <span>{farmer.full_name || farmer.phone_number}</span>
                </div>
                {onLogout && (
                  <button
                    onClick={onLogout}
                    title={translations.btn_logout || "Logout"}
                    className="p-2 text-slate-600 hover:text-red-700 hover:bg-red-50 rounded-lg transition-colors"
                  >
                    <LogOut className="w-4 h-4" />
                  </button>
                )}
              </div>
            ) : (
              onOpenAuth && (
                <button
                  onClick={onOpenAuth}
                  className="px-4 py-2 text-xs font-bold bg-emerald-700 hover:bg-emerald-800 text-white rounded-lg transition-colors shadow-sm"
                >
                  {translations.btn_get_started || "Login / Sign up"}
                </button>
              )
            )}

            {/* Language Selector Dropdown */}
            <div className="flex items-center space-x-2 bg-gray-100 hover:bg-gray-200 transition-colors rounded-lg px-2.5 py-1.5 border border-gray-200">
              <Globe className="w-4 h-4 text-gray-600" />
              <label htmlFor="lang-select" className="sr-only">
                {translations.language}
              </label>
              <select
                id="lang-select"
                value={currentLang}
                onChange={(e) => onLanguageChange(e.target.value)}
                className="bg-transparent text-xs font-semibold text-gray-800 focus:outline-none cursor-pointer"
              >
                <option value="en">English (EN)</option>
                <option value="kn">ಕನ್ನಡ (KN)</option>
              </select>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};
