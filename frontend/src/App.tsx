import { useEffect, useState } from 'react';
import { Navbar } from './components/Navbar';
import { BottomNav, NavigationTab } from './components/BottomNav';
import { Home } from './pages/Home';
import { AuthModal } from './pages/AuthModal';
import { FarmSetupWizard } from './pages/FarmSetupWizard';
import { Dashboard } from './pages/Dashboard';
import { api, clearAuthToken, FarmerProfile, getAuthToken } from './services/api';
import enTranslations from './locales/en.json';
import knTranslations from './locales/kn.json';

const translationsMap: Record<string, Record<string, string>> = {
  en: enTranslations,
  kn: knTranslations,
};

export default function App() {
  const [currentLang, setCurrentLang] = useState<string>('kn');
  const [farmer, setFarmer] = useState<FarmerProfile | null>(null);
  const [view, setView] = useState<'home' | 'dashboard' | 'wizard'>('home');
  const [activeTab, setActiveTab] = useState<NavigationTab>('dashboard');
  const [isAuthOpen, setIsAuthOpen] = useState(false);

  const t = (key: string): string => {
    const dict = translationsMap[currentLang] || translationsMap.en;
    return dict[key] || translationsMap.en[key] || key;
  };

  const navigateTo = (newView: 'home' | 'dashboard' | 'wizard', push = true) => {
    setView(newView);
    if (push && typeof window !== 'undefined') {
      const targetHash = `#${newView}`;
      if (window.location.hash !== targetHash) {
        window.history.pushState({ view: newView }, '', targetHash);
      }
    }
  };

  // Browser back/forward navigation support
  useEffect(() => {
    const onPopState = () => {
      const hash = window.location.hash.replace('#', '');
      if (hash === 'wizard' && farmer) {
        setView('wizard');
      } else if (hash === 'dashboard' && farmer) {
        setView('dashboard');
      } else if (hash === 'home' || !farmer) {
        setView('home');
      }
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, [farmer]);

  // Restore authenticated session on mount
  useEffect(() => {
    const token = getAuthToken();
    if (token) {
      api
        .getMe()
        .then((f) => {
          setFarmer(f);
          if (!f.has_farms) {
            navigateTo('wizard', false);
          } else {
            navigateTo('dashboard', false);
          }
        })
        .catch(() => {
          clearAuthToken();
          setFarmer(null);
          navigateTo('home', false);
        });
    }
  }, []);

  const handleLoginSuccess = (profile: FarmerProfile) => {
    setFarmer(profile);
    if (!profile.has_farms) {
      navigateTo('wizard');
    } else {
      navigateTo('dashboard');
    }
  };

  const handleLogout = () => {
    clearAuthToken();
    setFarmer(null);
    navigateTo('home');
  };

  const handleSelectTab = (tab: NavigationTab) => {
    setActiveTab(tab);
    if (view !== 'dashboard') {
      navigateTo('dashboard');
    }
    // Smooth scrolling to matching section on the dashboard
    setTimeout(() => {
      if (tab === 'dashboard') {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      } else if (tab === 'advisory') {
        document.getElementById('advisory-section')?.scrollIntoView({ behavior: 'smooth' });
      } else if (tab === 'weather') {
        document.getElementById('weather-section')?.scrollIntoView({ behavior: 'smooth' });
      } else if (tab === 'farms') {
        document.getElementById('farms-section')?.scrollIntoView({ behavior: 'smooth' });
      } else if (tab === 'settings') {
        document.getElementById('settings-section')?.scrollIntoView({ behavior: 'smooth' });
      }
    }, 60);
  };

  return (
    <div className={`min-h-screen bg-slate-50 flex flex-col font-sans ${view === 'dashboard' ? 'pb-20 md:pb-0' : ''}`}>
      <Navbar
        currentLang={currentLang}
        onLanguageChange={setCurrentLang}
        translations={translationsMap[currentLang] || translationsMap.en}
        farmer={farmer}
        activeTab={activeTab}
        onSelectTab={handleSelectTab}
        onLogout={handleLogout}
        onOpenAuth={() => setIsAuthOpen(true)}
        onBrandClick={() => navigateTo(farmer ? 'dashboard' : 'home')}
      />

      <div className="flex-1">
        {view === 'home' && (
          <Home
            translations={translationsMap[currentLang] || translationsMap.en}
            farmer={farmer}
            onOpenAuth={() => setIsAuthOpen(true)}
            onOpenDashboard={() => navigateTo('dashboard')}
          />
        )}

        {view === 'dashboard' && farmer && (
          <Dashboard
            farmer={farmer}
            onFarmerUpdated={(f) => setFarmer(f)}
            onLogout={handleLogout}
            onNavigateToWizard={() => navigateTo('wizard')}
            t={t}
            lang={currentLang}
          />
        )}

        {view === 'wizard' && farmer && (
          <FarmSetupWizard
            onFarmCreated={() => {
              // Refresh farmer status
              api.getMe().then((f) => {
                setFarmer(f);
                navigateTo('dashboard');
              });
            }}
            onCancel={() => navigateTo(farmer.has_farms ? 'dashboard' : 'home')}
            t={t}
            lang={currentLang}
          />
        )}
      </div>

      {/* Mobile Bottom Navigation Bar (Active on Dashboard) */}
      {farmer && view === 'dashboard' && (
        <BottomNav
          activeTab={activeTab}
          onSelectTab={handleSelectTab}
          t={t}
        />
      )}

      <AuthModal
        isOpen={isAuthOpen}
        onClose={() => setIsAuthOpen(false)}
        onSuccess={handleLoginSuccess}
        t={t}
      />
    </div>
  );
}
