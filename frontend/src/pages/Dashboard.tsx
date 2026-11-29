import React, { useEffect, useRef, useState } from "react";
import { FarmSwitcher } from "../components/FarmSwitcher";
import { FarmHeader } from "../components/FarmHeader";
import { CropTimeline } from "../components/CropTimeline";
import { QuickActions } from "../components/QuickActions";
import { WeatherSection } from "../components/WeatherSection";
import { AgrometRiskCard } from "../components/AgrometRiskCard";
import { CropRecommenderCard } from "../components/CropRecommenderCard";
import { MarketPriceCard } from "../components/MarketPriceCard";
import { SchemesCard } from "../components/SchemesCard";
import { FarmInfraCard } from "../components/FarmInfraCard";
import { SettingsDrawer } from "../components/SettingsDrawer";
import {
  api,
  CatalogCrop,
  clearAuthToken,
  CropRecord,
  FarmerProfile,
  FarmRecord,
} from "../services/api";
import { WeatherResponse } from "../types/weather";
import { FarmAdvisoryResponse, CropSuitabilityResponse } from "../types/advisory";
import { MarketPriceResponse } from "../types/market";
import { FarmSchemesEvaluationResult } from "../types/schemes";

interface DashboardProps {
  farmer: FarmerProfile;
  onFarmerUpdated: (f: FarmerProfile) => void;
  onLogout: () => void;
  t: (key: string) => string;
  lang: string;
  onNavigateToWizard?: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({
  farmer,
  onFarmerUpdated,
  onLogout,
  t,
  lang,
  onNavigateToWizard,
}) => {
  const [farms, setFarms] = useState<FarmRecord[]>([]);
  const [catalog, setCatalog] = useState<CatalogCrop[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionError, setActionError] = useState<string | null>(null);

  // Weather state
  const [selectedFarmId, setSelectedFarmId] = useState<number | null>(null);
  const [weather, setWeather] = useState<WeatherResponse | null>(null);
  const [weatherLoading, setWeatherLoading] = useState<boolean>(false);
  const [weatherError, setWeatherError] = useState<string | null>(null);
  const weatherReqSeq = useRef<number>(0);

  // Advisory & Recommender state
  const [advisory, setAdvisory] = useState<FarmAdvisoryResponse | null>(null);
  const [advisoryLoading, setAdvisoryLoading] = useState<boolean>(false);
  const [advisoryError, setAdvisoryError] = useState<string | null>(null);
  const advisoryReqSeq = useRef<number>(0);

  const [cropSuitability, setCropSuitability] = useState<CropSuitabilityResponse | null>(null);
  const [cropSuitabilityLoading, setCropSuitabilityLoading] = useState<boolean>(false);
  const [cropSuitabilityError, setCropSuitabilityError] = useState<string | null>(null);
  const [selectedSeason, setSelectedSeason] = useState<string | null>(null);
  const cropSuitabilityReqSeq = useRef<number>(0);

  // Market Intelligence state
  const [marketPrices, setMarketPrices] = useState<MarketPriceResponse | null>(null);
  const [marketPricesLoading, setMarketPricesLoading] = useState<boolean>(false);
  const [marketPricesError, setMarketPricesError] = useState<string | null>(null);
  const marketPricesReqSeq = useRef<number>(0);

  // Government Schemes & KCC state
  const [schemesData, setSchemesData] = useState<FarmSchemesEvaluationResult | null>(null);
  const [schemesLoading, setSchemesLoading] = useState<boolean>(false);
  const [schemesError, setSchemesError] = useState<string | null>(null);
  const schemesReqSeq = useRef<number>(0);

  // Subsequent Crop Modal state
  const [activeFarmForCrop, setActiveFarmForCrop] = useState<number | null>(null);
  const [subCropId, setSubCropId] = useState("");
  const [subSowingDate, setSubSowingDate] = useState(
    new Date().toISOString().split("T")[0]
  );
  const [subStage, setSubStage] = useState("");

  // Edit Farm Modal state
  const [editingFarm, setEditingFarm] = useState<FarmRecord | null>(null);
  const [editLat, setEditLat] = useState("");
  const [editLon, setEditLon] = useState("");
  const [editName, setEditName] = useState("");
  const [editVerifyMsg, setEditVerifyMsg] = useState("");
  const [editVerifying, setEditVerifying] = useState(false);

  // Update Stage Modal state
  const [stageModalCrop, setStageModalCrop] = useState<{
    farmId: number;
    crop: CropRecord;
  } | null>(null);
  const [newStage, setNewStage] = useState("");

  const refreshFarms = async () => {
    try {
      const data = await api.listFarms();
      setFarms(data);
    } catch (err: any) {
      console.error("Failed to load farms", err);
    }
  };

  useEffect(() => {
    Promise.all([api.listFarms(), api.getCropsCatalog()])
      .then(([farmsData, catalogData]) => {
        setFarms(farmsData);
        setCatalog(catalogData);
        if (catalogData.length > 0) {
          setSubCropId(catalogData[0].crop_id);
          if (catalogData[0].stages.length > 0) {
            setSubStage(catalogData[0].stages[0].stage_id);
          }
        }
      })
      .finally(() => setLoading(false));
  }, []);

  // Sync selectedFarmId with loaded farms
  useEffect(() => {
    if (farms.length > 0) {
      if (!selectedFarmId || !farms.some((f) => f.id === selectedFarmId)) {
        setSelectedFarmId(farms[0].id);
      }
    } else {
      setSelectedFarmId(null);
      setWeather(null);
      setAdvisory(null);
      setCropSuitability(null);
    }
  }, [farms, selectedFarmId]);

  // Fetch weather for selected farm with race condition protection
  useEffect(() => {
    if (!selectedFarmId) {
      setWeather(null);
      setWeatherError(null);
      setWeatherLoading(false);
      return;
    }

    if (!farmer.dpdp_consent) {
      setWeather(null);
      setWeatherError(t("consent_required"));
      setWeatherLoading(false);
      return;
    }

    const currentSeq = ++weatherReqSeq.current;
    setWeatherLoading(true);
    setWeatherError(null);

    api
      .getFarmWeather(selectedFarmId)
      .then((data) => {
        if (currentSeq === weatherReqSeq.current) {
          setWeather(data);
          setWeatherError(null);
        }
      })
      .catch((err: any) => {
        if (currentSeq === weatherReqSeq.current) {
          setWeather(null);
          const msg = (err.message || "").toLowerCase();
          if (msg.includes("consent") || msg.includes("dpdp")) {
            setWeatherError(t("consent_required"));
          } else {
            setWeatherError(err.message || t("weather_error"));
          }
        }
      })
      .finally(() => {
        if (currentSeq === weatherReqSeq.current) {
          setWeatherLoading(false);
        }
      });
  }, [selectedFarmId, farmer.dpdp_consent, t]);

  // Fetch agromet advisory with race condition protection
  useEffect(() => {
    if (!selectedFarmId) {
      setAdvisory(null);
      setAdvisoryError(null);
      setAdvisoryLoading(false);
      return;
    }

    if (!farmer.dpdp_consent) {
      setAdvisory(null);
      setAdvisoryError(t("consent_required"));
      setAdvisoryLoading(false);
      return;
    }

    const currentSeq = ++advisoryReqSeq.current;
    setAdvisoryLoading(true);
    setAdvisoryError(null);

    api
      .getFarmAdvisory(selectedFarmId)
      .then((data) => {
        if (currentSeq === advisoryReqSeq.current) {
          setAdvisory(data);
          setAdvisoryError(null);
        }
      })
      .catch((err: any) => {
        if (currentSeq === advisoryReqSeq.current) {
          setAdvisory(null);
          const msg = (err.message || "").toLowerCase();
          if (msg.includes("consent") || msg.includes("dpdp")) {
            setAdvisoryError(t("consent_required"));
          } else {
            setAdvisoryError(err.message || t("advisory_error"));
          }
        }
      })
      .finally(() => {
        if (currentSeq === advisoryReqSeq.current) {
          setAdvisoryLoading(false);
        }
      });
  }, [selectedFarmId, farmer.dpdp_consent, t]);

  // Fetch crop suitability recommendations with race condition protection
  useEffect(() => {
    if (!selectedFarmId) {
      setCropSuitability(null);
      setCropSuitabilityError(null);
      setCropSuitabilityLoading(false);
      return;
    }

    if (!farmer.dpdp_consent) {
      setCropSuitability(null);
      setCropSuitabilityError(t("consent_required"));
      setCropSuitabilityLoading(false);
      return;
    }

    const currentSeq = ++cropSuitabilityReqSeq.current;
    setCropSuitabilityLoading(true);
    setCropSuitabilityError(null);

    api
      .getCropSuitability(selectedFarmId, selectedSeason || undefined)
      .then((data) => {
        if (currentSeq === cropSuitabilityReqSeq.current) {
          setCropSuitability(data);
          setCropSuitabilityError(null);
        }
      })
      .catch((err: any) => {
        if (currentSeq === cropSuitabilityReqSeq.current) {
          setCropSuitability(null);
          const msg = (err.message || "").toLowerCase();
          if (msg.includes("consent") || msg.includes("dpdp")) {
            setCropSuitabilityError(t("consent_required"));
          } else {
            setCropSuitabilityError(err.message || t("crop_suitability_error"));
          }
        }
      })
      .finally(() => {
        if (currentSeq === cropSuitabilityReqSeq.current) {
          setCropSuitabilityLoading(false);
        }
      });
  }, [selectedFarmId, selectedSeason, farmer.dpdp_consent, t]);

  // Fetch market prices with race condition protection
  useEffect(() => {
    if (!selectedFarmId) {
      setMarketPrices(null);
      setMarketPricesError(null);
      setMarketPricesLoading(false);
      return;
    }

    if (!farmer.dpdp_consent) {
      setMarketPrices(null);
      setMarketPricesError(t("consent_required"));
      setMarketPricesLoading(false);
      return;
    }

    const currentSeq = ++marketPricesReqSeq.current;
    setMarketPricesLoading(true);
    setMarketPricesError(null);

    api
      .getMarketPrices(selectedFarmId)
      .then((data) => {
        if (currentSeq === marketPricesReqSeq.current) {
          setMarketPrices(data);
          setMarketPricesError(null);
        }
      })
      .catch((err: any) => {
        if (currentSeq === marketPricesReqSeq.current) {
          setMarketPrices(null);
          const msg = (err.message || "").toLowerCase();
          if (msg.includes("consent") || msg.includes("dpdp")) {
            setMarketPricesError(t("consent_required"));
          } else {
            setMarketPricesError(err.message || t("market_prices_unavailable"));
          }
        }
      })
      .finally(() => {
        if (currentSeq === marketPricesReqSeq.current) {
          setMarketPricesLoading(false);
        }
      });
  }, [selectedFarmId, farmer.dpdp_consent, t]);

  // Fetch Government Schemes & KCC Guide with race condition protection
  useEffect(() => {
    if (!selectedFarmId) {
      setSchemesData(null);
      setSchemesError(null);
      setSchemesLoading(false);
      return;
    }

    if (!farmer.dpdp_consent) {
      setSchemesData(null);
      setSchemesError(t("consent_required"));
      setSchemesLoading(false);
      return;
    }

    const currentSeq = ++schemesReqSeq.current;
    setSchemesLoading(true);
    setSchemesError(null);

    api
      .getFarmSchemes(selectedFarmId)
      .then((data) => {
        if (currentSeq === schemesReqSeq.current) {
          setSchemesData(data);
          setSchemesError(null);
        }
      })
      .catch((err: any) => {
        if (currentSeq === schemesReqSeq.current) {
          setSchemesData(null);
          const msg = (err.message || "").toLowerCase();
          if (msg.includes("consent") || msg.includes("dpdp")) {
            setSchemesError(t("consent_required"));
          } else {
            setSchemesError(err.message || t("schemes_unavailable"));
          }
        }
      })
      .finally(() => {
        if (currentSeq === schemesReqSeq.current) {
          setSchemesLoading(false);
        }
      });
  }, [selectedFarmId, farmer.dpdp_consent, t]);

  const handleWithdrawConsent = async () => {
    if (!window.confirm(t("confirm_withdraw_consent"))) return;
    try {
      const updated = await api.updateConsent({ dpdp_consent: false });
      onFarmerUpdated(updated);
    } catch (err: any) {
      setActionError(err.message);
    }
  };

  const handleReenableConsent = async () => {
    try {
      const updated = await api.updateConsent({ dpdp_consent: true });
      onFarmerUpdated(updated);
      setActionError(null);
    } catch (err: any) {
      setActionError(err.message);
    }
  };

  const handleToggleImageConsent = async (val: boolean) => {
    try {
      const updated = await api.updateConsent({ image_training_consent: val });
      onFarmerUpdated(updated);
    } catch (err: any) {
      setActionError(err.message);
    }
  };

  const handleExportData = async () => {
    try {
      const data = await api.exportData();
      const blob = new Blob([JSON.stringify(data, null, 2)], {
        type: "application/json",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `AgriConnect_Export_${farmer.phone_number}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setActionError(err.message);
    }
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm(t("confirm_delete_account"))) return;
    try {
      await api.deleteAccount();
      clearAuthToken();
      onLogout();
    } catch (err: any) {
      setActionError(err.message);
    }
  };

  const handleDeactivateCrop = async (farmId: number, cropRecordId: number) => {
    try {
      await api.deactivateCrop(farmId, cropRecordId);
      await refreshFarms();
    } catch (err: any) {
      setActionError(err.message);
    }
  };

  const handleRegisterSubsequentCrop = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeFarmForCrop) return;
    try {
      await api.registerCrop(activeFarmForCrop, {
        crop_id: subCropId,
        sowing_date: subSowingDate,
        current_stage: subStage,
      });
      setActiveFarmForCrop(null);
      await refreshFarms();
    } catch (err: any) {
      setActionError(err.message);
    }
  };

  const handleSaveFarmCoords = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingFarm) return;
    try {
      await api.updateFarm(editingFarm.id, {
        name: editName,
        latitude: parseFloat(editLat),
        longitude: parseFloat(editLon),
      });
      setEditingFarm(null);
      await refreshFarms();
    } catch (err: any) {
      setActionError(err.message);
    }
  };

  const handleEditVerifyPlace = async () => {
    setEditVerifyMsg("");
    const lat = parseFloat(editLat);
    const lon = parseFloat(editLon);
    if (isNaN(lat) || isNaN(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
      setEditVerifyMsg(t("err_query_invalid"));
      return;
    }
    setEditVerifying(true);
    try {
      const resp = await api.reverseGeocode(lat, lon);
      if (resp.resolved) {
        const parts: string[] = [];
        if (resp.village_or_town) parts.push(resp.village_or_town);
        if (resp.taluk) parts.push(resp.taluk);
        if (resp.district) parts.push(resp.district);
        if (resp.state) parts.push(resp.state);
        setEditVerifyMsg(parts.length > 0 ? parts.join(", ") : (resp.display_name || ""));
      } else {
        setEditVerifyMsg(t("location_no_match"));
      }
    } catch (err: any) {
      const msg = (err.message || "").toLowerCase();
      if (msg.includes("consent") || msg.includes("dpdp")) {
        setEditVerifyMsg(t("consent_required"));
      } else {
        setEditVerifyMsg(t("geocode_provider_unavailable"));
      }
    } finally {
      setEditVerifying(false);
    }
  };

  const handleSaveStage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!stageModalCrop) return;
    try {
      await api.updateCrop(stageModalCrop.farmId, stageModalCrop.crop.crop_record_id, {
        current_stage: newStage,
      });
      setStageModalCrop(null);
      await refreshFarms();
    } catch (err: any) {
      setActionError(err.message);
    }
  };

  const openEditFarmModal = (farm: FarmRecord) => {
    setEditingFarm(farm);
    setEditName(farm.name);
    setEditLat(farm.latitude.toString());
    setEditLon(farm.longitude.toString());
    setEditVerifyMsg("");
  };

  const openAddCropModal = (farmId: number) => {
    setActiveFarmForCrop(farmId);
    if (catalog.length > 0) {
      setSubCropId(catalog[0].crop_id);
      setSubStage(catalog[0].stages[0]?.stage_id || "SOWING");
    }
  };

  const openUpdateStageModal = (farmId: number, crop: CropRecord) => {
    setStageModalCrop({ farmId, crop });
    setNewStage(crop.current_stage);
  };

  // Currently active/selected farm parcel
  const activeFarm = farms.find((f) => f.id === selectedFarmId) || farms[0] || null;
  const activeCrop = activeFarm?.crops.find((c) => c.is_active) || null;
  const activeCropMeta = activeCrop ? catalog.find((c) => c.crop_id === activeCrop.crop_id) : null;
  const activeCropName = activeCrop
    ? activeCropMeta
      ? lang === "kn"
        ? activeCropMeta.name_kn
        : activeCropMeta.name_en
      : activeCrop.crop_id
    : null;

  return (
    <div>
      {/* Sticky Quick Farm Switcher */}
      <FarmSwitcher
        farms={farms}
        selectedFarmId={selectedFarmId}
        onSelectFarm={(id) => setSelectedFarmId(id)}
        onAddFarm={onNavigateToWizard}
        activeCropName={activeCropName}
        activeCropStage={activeCrop?.current_stage || null}
        t={t}
        lang={lang}
      />

      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-5 sm:py-8">
        {/* Error notification banner */}
        {actionError && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-700 text-xs rounded-xl flex items-center justify-between" role="alert">
            <span>{actionError}</span>
            <button type="button" onClick={() => setActionError(null)} className="font-bold px-2 py-1" aria-label="Dismiss">✕</button>
          </div>
        )}

        {/* Consent Warning Banner */}
        {!farmer.dpdp_consent && (
          <div className="mb-6 p-4 bg-amber-50 border border-amber-300 text-amber-900 rounded-xl text-xs leading-relaxed space-y-2">
            <div className="flex items-center gap-2 font-bold text-sm text-amber-800">
              ⚠️ {t("consent_status_withdrawn")}
            </div>
            <p>{t("consent_withdrawn_warning")}</p>
            <button
              type="button"
              onClick={handleReenableConsent}
              className="mt-2 px-3 py-1.5 bg-emerald-700 hover:bg-emerald-800 text-white font-semibold rounded-lg text-xs"
            >
              {t("btn_reenable_consent")}
            </button>
          </div>
        )}

        {/* 1. Farm Context Header */}
        <FarmHeader
          farmer={farmer}
          activeFarm={activeFarm}
          activeCropName={activeCropName}
          activeCropStage={activeCrop?.current_stage || null}
          lang={lang}
          onExportData={handleExportData}
          onLogout={onLogout}
          t={t}
        />

        {/* 2. Today's Weather (#weather-section) — primary field context */}
        <WeatherSection
          weather={weather}
          loading={weatherLoading}
          error={weatherError}
          farmName={activeFarm?.name || ""}
          hasFarms={farms.length > 0}
          t={t}
          lang={lang}
          id="weather-section"
        />

        {/* 3. Active Crop Context & Stage Progression Timeline */}
        {activeFarm && (
          <CropTimeline
            activeCrop={activeCrop}
            cropMeta={activeCropMeta}
            catalog={catalog}
            farmName={activeFarm.name}
            onUpdateStage={(crop) => openUpdateStageModal(activeFarm.id, crop)}
            onDeactivateCrop={(cropRecordId) => handleDeactivateCrop(activeFarm.id, cropRecordId)}
            onAddCrop={() => openAddCropModal(activeFarm.id)}
            t={t}
            lang={lang}
          />
        )}

        {/* 4. Quick Field Actions */}
        <QuickActions
          selectedFarm={activeFarm}
          activeCrop={activeCrop}
          onUpdateStage={(crop) => activeFarm && openUpdateStageModal(activeFarm.id, crop)}
          onAddCrop={(farmId) => openAddCropModal(farmId)}
          onEditFarm={(farm) => openEditFarmModal(farm)}
          onAddFarm={onNavigateToWizard}
          onExportData={handleExportData}
          onViewAdvisory={() => document.getElementById('advisory-section')?.scrollIntoView({ behavior: 'smooth' })}
          t={t}
          lang={lang}
        />

        {/* 5. Agrometeorological Advisory, Crop Suitability, Market & Schemes (#advisory-section) */}
        <section id="advisory-section" className="mb-8 scroll-mt-48 md:scroll-mt-36 space-y-6" aria-labelledby="advisory-heading">
          <div className="flex items-center justify-between">
            <h2 id="advisory-heading" className="text-lg font-bold text-slate-900 tracking-tight">
              {t("nav_advisory")}
            </h2>
            {activeFarm && (
              <span className="text-xs text-slate-500 font-medium">
                {activeFarm.name}
              </span>
            )}
          </div>

          <AgrometRiskCard
            advisory={advisory}
            loading={advisoryLoading}
            error={advisoryError}
            farmName={activeFarm?.name || ""}
            hasCoordinates={Boolean(activeFarm && activeFarm.latitude != null && activeFarm.longitude != null)}
            t={t}
            lang={lang}
          />

          <CropRecommenderCard
            cropSuitability={cropSuitability}
            loading={cropSuitabilityLoading}
            error={cropSuitabilityError}
            farmName={activeFarm?.name || ""}
            selectedSeason={selectedSeason}
            onSelectSeason={(season) => setSelectedSeason(season)}
            t={t}
            lang={lang}
          />

          <MarketPriceCard
            data={marketPrices}
            loading={marketPricesLoading}
            error={marketPricesError}
            lang={lang === "kn" ? "kn" : "en"}
            t={t}
          />

          <SchemesCard
            data={schemesData}
            loading={schemesLoading}
            error={schemesError}
            lang={lang === "kn" ? "kn" : "en"}
            t={t}
          />
        </section>

        {/* 6. Selected Farm Infrastructure (#farm-infra) */}
        {activeFarm && (
          <FarmInfraCard
            farm={activeFarm}
            onEditFarm={openEditFarmModal}
            t={t}
            lang={lang}
          />
        )}

        {/* 7. All Farm Parcels Grid (#farms-section) */}
        <section id="farms-section" className="mb-10 scroll-mt-48 md:scroll-mt-36" aria-labelledby="farms-heading">
          <div className="flex items-center justify-between mb-4">
            <h2 id="farms-heading" className="text-lg font-bold text-slate-900 tracking-tight">
              {t("dashboard_farms_title")} ({farms.length})
            </h2>
            {onNavigateToWizard && (
              <button
                type="button"
                onClick={onNavigateToWizard}
                className="text-xs font-semibold text-agri-700 hover:text-agri-800 hover:underline"
              >
                + {t("farm_wizard_title")}
              </button>
            )}
          </div>

          {loading ? (
            <div className="text-center py-12 text-slate-600 text-sm font-medium">
              {t("loading_farm_cockpit")}
            </div>
          ) : farms.length === 0 ? (
            <div className="p-8 text-center bg-white rounded-xl border border-dashed border-slate-300 text-slate-500 text-xs">
              {t("dashboard_no_farms")}
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {farms.map((farm) => {
                const farmActiveCrop = farm.crops.find((c) => c.is_active);
                const historicalCrops = farm.crops.filter((c) => !c.is_active);
                const cropMeta = farmActiveCrop
                  ? catalog.find((c) => c.crop_id === farmActiveCrop.crop_id)
                  : null;

                return (
                  <div
                    key={farm.id}
                    className={`bg-white rounded-xl shadow-xs border transition-all overflow-hidden flex flex-col justify-between ${
                      selectedFarmId === farm.id
                        ? "border-agri-500 ring-2 ring-agri-200"
                        : "border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <div className="p-5">
                      <div className="flex items-start justify-between mb-3">
                        <div>
                          <h3 className="text-base font-bold text-slate-900">{farm.name}</h3>
                          <span className="text-xs text-slate-600 font-medium">
                            {farm.area_acres} Acres • {farm.soil_type}
                          </span>
                        </div>
                        <div className="flex items-center gap-2">
                          {selectedFarmId === farm.id ? (
                            <span className="px-2.5 py-0.5 text-xs font-semibold bg-agri-100 text-agri-900 border border-agri-300 rounded-full">
                              ✓ {t("farm_selected_badge")}
                            </span>
                          ) : (
                            <button
                              type="button"
                              onClick={() => setSelectedFarmId(farm.id)}
                              className="text-xs font-semibold text-slate-700 hover:text-agri-700"
                            >
                              {t("btn_select_farm")}
                            </button>
                          )}
                          <button
                            onClick={() => openEditFarmModal(farm)}
                            className="text-xs font-semibold text-agri-700 hover:underline"
                          >
                            {t("btn_edit_farm")}
                          </button>
                        </div>
                      </div>

                      {/* Infrastructure Mini Summary */}
                      <div className="grid grid-cols-2 gap-2 text-xs bg-slate-50 p-3 rounded-lg border border-slate-200 mb-4">
                        <div>
                          <span className="text-slate-600 font-medium">{t("card_water")}: </span>
                          <strong className="text-slate-900">{farm.water_source} ({farm.water_availability})</strong>
                        </div>
                        <div>
                          <span className="text-slate-600 font-medium">{t("card_irrigation")}: </span>
                          <strong className="text-slate-900">{farm.irrigation_type}</strong>
                        </div>
                        <div>
                          <span className="text-slate-600 font-medium">{t("card_pump")}: </span>
                          <strong className="text-slate-900">
                            {farm.pump_discharge_rate ? `${farm.pump_discharge_rate} L/h` : "N/A"}
                          </strong>
                        </div>
                        <div>
                          <span className="text-slate-600 font-medium">{t("card_location")}: </span>
                          <strong className="text-slate-900">{farm.latitude.toFixed(4)}, {farm.longitude.toFixed(4)}</strong>
                        </div>
                      </div>

                      {/* Active Crop in Parcel Card */}
                      <div className="border-t border-slate-100 pt-3">
                        <span className="text-xs font-semibold text-slate-800 block mb-2">
                          {t("dashboard_active_crop")}
                        </span>
                        {farmActiveCrop ? (
                          <div className="p-3 bg-agri-50/70 border border-agri-200 rounded-lg">
                            <div className="flex items-center justify-between mb-1.5">
                              <span className="text-sm font-bold text-agri-950">
                                {cropMeta ? (lang === "kn" ? cropMeta.name_kn : cropMeta.name_en) : farmActiveCrop.crop_id}
                              </span>
                              <span className="px-2.5 py-0.5 text-xs font-semibold bg-agri-700 text-white rounded-full">
                                {farmActiveCrop.current_stage}
                              </span>
                            </div>
                            <p className="text-xs text-agri-900 font-medium">
                              {t("label_sowing_date")}: <strong>{farmActiveCrop.sowing_date}</strong>
                            </p>

                            <div className="mt-3 flex gap-2">
                              <button
                                onClick={() => openUpdateStageModal(farm.id, farmActiveCrop)}
                                className="px-2.5 py-1 text-xs font-semibold bg-white text-agri-900 border border-agri-300 rounded hover:bg-agri-100"
                              >
                                {t("btn_update_stage")}
                              </button>
                              <button
                                onClick={() => handleDeactivateCrop(farm.id, farmActiveCrop.crop_record_id)}
                                className="px-2.5 py-1 text-xs font-medium bg-white text-slate-700 border border-slate-300 rounded hover:bg-slate-100"
                              >
                                {t("btn_deactivate_crop")}
                              </button>
                            </div>
                          </div>
                        ) : (
                          <div className="p-3 bg-slate-50 border border-dashed border-slate-200 rounded-lg text-center">
                            <p className="text-xs text-slate-500 mb-2">{t("dashboard_no_active_crop")}</p>
                            <button
                              onClick={() => openAddCropModal(farm.id)}
                              className="px-3 py-1.5 text-xs font-semibold bg-agri-700 text-white rounded hover:bg-agri-800"
                            >
                              + {t("btn_add_crop")}
                            </button>
                          </div>
                        )}
                      </div>

                      {/* Historical Crops */}
                      {historicalCrops.length > 0 && (
                        <div className="mt-4 pt-3 border-t border-slate-100">
                          <span className="text-xs font-semibold text-slate-600 block mb-1.5">
                            {t("dashboard_historical_crops")} ({historicalCrops.length})
                          </span>
                          <div className="space-y-1">
                            {historicalCrops.map((hc) => (
                              <div key={hc.crop_record_id} className="text-xs text-slate-700 flex justify-between">
                                <span className="font-medium">{hc.crop_id.toUpperCase()} (Sown: {hc.sowing_date})</span>
                                <span className="text-slate-600 font-medium">{hc.current_stage}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        {/* 8. Consent & Privacy Management Section (#settings-section) */}
        <SettingsDrawer
          farmer={farmer}
          onWithdrawConsent={handleWithdrawConsent}
          onReenableConsent={handleReenableConsent}
          onToggleImageConsent={handleToggleImageConsent}
          onExportData={handleExportData}
          onDeleteAccount={handleDeleteAccount}
          t={t}
          id="settings-section"
        />

        {/* Subsequent Crop Modal */}
        {activeFarmForCrop && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
            <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
              <h3 className="text-base font-bold text-slate-800 mb-4">{t("btn_add_crop")}</h3>
              <form onSubmit={handleRegisterSubsequentCrop} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">{t("label_select_crop")}</label>
                  <select
                    value={subCropId}
                    onChange={(e) => setSubCropId(e.target.value)}
                    className="w-full px-3 py-2 text-sm border rounded-lg"
                  >
                    {catalog.map((c) => (
                      <option key={c.crop_id} value={c.crop_id}>
                        {lang === "kn" ? c.name_kn : c.name_en}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">{t("label_sowing_date")}</label>
                  <input
                    type="date"
                    max={new Date().toISOString().split("T")[0]}
                    value={subSowingDate}
                    onChange={(e) => setSubSowingDate(e.target.value)}
                    className="w-full px-3 py-2 text-sm border rounded-lg"
                    required
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">{t("label_current_stage")}</label>
                  <select
                    value={subStage}
                    onChange={(e) => setSubStage(e.target.value)}
                    className="w-full px-3 py-2 text-sm border rounded-lg"
                  >
                    {catalog
                      .find((c) => c.crop_id === subCropId)
                      ?.stages.map((st) => (
                        <option key={st.stage_id} value={st.stage_id}>
                          {lang === "kn" ? st.label_kn : st.label_en}
                        </option>
                      ))}
                  </select>
                </div>

                <div className="flex gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setActiveFarmForCrop(null)}
                    className="flex-1 px-3 py-2 text-xs bg-slate-100 rounded-lg"
                  >
                    {t("btn_cancel")}
                  </button>
                  <button
                    type="submit"
                    className="flex-1 px-3 py-2 text-xs font-semibold bg-agri-700 text-white rounded-lg"
                  >
                    {t("btn_submit")}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Edit Farm Modal */}
        {editingFarm && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
            <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
              <h3 className="text-base font-bold text-slate-800 mb-4">{t("btn_edit_farm")}</h3>
              <form onSubmit={handleSaveFarmCoords} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">{t("label_farm_name")}</label>
                  <input
                    type="text"
                    value={editName}
                    onChange={(e) => setEditName(e.target.value)}
                    className="w-full px-3 py-2 text-sm border rounded-lg"
                    required
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">{t("label_latitude")}</label>
                    <input
                      type="number"
                      step="any"
                      value={editLat}
                      onChange={(e) => {
                        setEditLat(e.target.value);
                        setEditVerifyMsg("");
                      }}
                      className="w-full px-3 py-2 text-sm border rounded-lg"
                      required
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">{t("label_longitude")}</label>
                    <input
                      type="number"
                      step="any"
                      value={editLon}
                      onChange={(e) => {
                        setEditLon(e.target.value);
                        setEditVerifyMsg("");
                      }}
                      className="w-full px-3 py-2 text-sm border rounded-lg"
                      required
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between gap-2">
                  <button
                    type="button"
                    onClick={handleEditVerifyPlace}
                    disabled={editVerifying || !editLat || !editLon}
                    className="px-2.5 py-1 text-[11px] font-medium bg-slate-200 text-slate-700 rounded hover:bg-slate-300 disabled:opacity-50"
                  >
                    {editVerifying ? "..." : t("gps_verify")}
                  </button>
                  {editVerifyMsg && (
                    <span className="text-[11px] text-agri-700 font-medium truncate">
                      {editVerifyMsg}
                    </span>
                  )}
                </div>

                <div className="flex gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setEditingFarm(null)}
                    className="flex-1 px-3 py-2 text-xs bg-slate-100 rounded-lg"
                  >
                    {t("btn_cancel")}
                  </button>
                  <button
                    type="submit"
                    className="flex-1 px-3 py-2 text-xs font-semibold bg-agri-700 text-white rounded-lg"
                  >
                    {t("btn_save")}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Update Stage Modal */}
        {stageModalCrop && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
            <div className="bg-white rounded-xl shadow-xl max-w-sm w-full p-6">
              <h3 className="text-base font-bold text-slate-800 mb-4">{t("btn_update_stage")}</h3>
              <form onSubmit={handleSaveStage} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">{t("label_current_stage")}</label>
                  <select
                    value={newStage}
                    onChange={(e) => setNewStage(e.target.value)}
                    className="w-full px-3 py-2 text-sm border rounded-lg"
                  >
                    {catalog
                      .find((c) => c.crop_id === stageModalCrop.crop.crop_id)
                      ?.stages.map((st) => (
                        <option key={st.stage_id} value={st.stage_id}>
                          {lang === "kn" ? st.label_kn : st.label_en}
                        </option>
                      ))}
                  </select>
                </div>

                <div className="flex gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setStageModalCrop(null)}
                    className="flex-1 px-3 py-2 text-xs bg-slate-100 rounded-lg"
                  >
                    {t("btn_cancel")}
                  </button>
                  <button
                    type="submit"
                    className="flex-1 px-3 py-2 text-xs font-semibold bg-agri-700 text-white rounded-lg"
                  >
                    {t("btn_save")}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
