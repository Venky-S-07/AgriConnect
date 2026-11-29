import React, { useEffect, useState } from "react";
import {
  ArrowLeft,
  Calendar,
  CheckCircle2,
  Layers,
  MapPin,
  Search,
  Sprout,
  X,
  Zap,
} from "lucide-react";
import { GpsButton } from "../components/GpsButton";
import { AgriButton } from "../components/AgriButton";
import { AgriBadge } from "../components/AgriBadge";
import { api, CatalogCrop, FarmRecord } from "../services/api";
import { GeoSearchResultItem } from "../types/geo";

interface FarmSetupWizardProps {
  onFarmCreated: (farm: FarmRecord) => void;
  onCancel: () => void;
  t: (key: string) => string;
  lang: string;
}

export const FarmSetupWizard: React.FC<FarmSetupWizardProps> = ({
  onFarmCreated,
  onCancel,
  t,
  lang,
}) => {
  const [step, setStep] = useState<1 | 2>(1);
  const [createdFarmId, setCreatedFarmId] = useState<number | null>(null);

  // Geocoding UI state
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [searchResults, setSearchResults] = useState<GeoSearchResultItem[]>([]);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [locationProvenance, setLocationProvenance] = useState<string>("");
  const [searching, setSearching] = useState<boolean>(false);
  const [verifying, setVerifying] = useState<boolean>(false);

  // Step 1: Farm Infrastructure state
  const [name, setName] = useState("");
  const [latitude, setLatitude] = useState<string>("12.9716");
  const [longitude, setLongitude] = useState<string>("77.5946");
  const [areaAcres, setAreaAcres] = useState<string>("2.5");
  const [soilType, setSoilType] = useState("Red Soil");
  const [waterSource, setWaterSource] = useState("Borewell");
  const [waterAvailability, setWaterAvailability] = useState("Adequate");
  const [irrigationType, setIrrigationType] = useState("Drip");
  const [pumpRate, setPumpRate] = useState<string>("");
  const [pumpProvenance, setPumpProvenance] = useState<string>("MEASURED");

  // Step 2: Crop Cultivation state
  const [catalog, setCatalog] = useState<CatalogCrop[]>([]);
  const [selectedCropId, setSelectedCropId] = useState<string>("");
  const [sowingDate, setSowingDate] = useState<string>(
    new Date().toISOString().split("T")[0]
  );
  const [selectedStage, setSelectedStage] = useState<string>("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load catalog on mount
  useEffect(() => {
    api
      .getCropsCatalog()
      .then((data) => {
        setCatalog(data);
        if (data.length > 0) {
          setSelectedCropId(data[0].crop_id);
          if (data[0].stages.length > 0) {
            setSelectedStage(data[0].stages[0].stage_id);
          }
        }
      })
      .catch((err) => {
        console.error("Failed to load catalog", err);
      });
  }, []);

  // Update stages when crop selection changes
  useEffect(() => {
    const crop = catalog.find((c) => c.crop_id === selectedCropId);
    if (crop && crop.stages.length > 0) {
      setSelectedStage(crop.stages[0].stage_id);
    }
  }, [selectedCropId, catalog]);

  // Geocoding forward search
  const handleSearch = async () => {
    const q = searchQuery.trim();
    setSearchError(null);
    if (q.length < 3 || q.length > 100) {
      setSearchError(t("err_query_invalid"));
      return;
    }
    setSearching(true);
    try {
      const resp = await api.searchPlaces(q);
      if (resp.results && resp.results.length > 0) {
        setSearchResults(resp.results.slice(0, 5));
      } else {
        setSearchResults([]);
        setSearchError(t("location_no_match"));
      }
    } catch (err: any) {
      setSearchResults([]);
      const msg = (err.message || "").toLowerCase();
      if (msg.includes("consent") || msg.includes("dpdp")) {
        setSearchError(t("consent_required"));
      } else {
        setSearchError(t("geocode_provider_unavailable"));
      }
    } finally {
      setSearching(false);
    }
  };

  const handleSelectResult = (item: GeoSearchResultItem) => {
    setLatitude(item.latitude.toString());
    setLongitude(item.longitude.toString());
    setLocationProvenance(t("provenance_search"));
    setSearchResults([]);
    setSearchError(null);
  };

  // Reverse geocoding verification
  const handleVerifyPlace = async () => {
    setSearchError(null);
    const lat = parseFloat(latitude);
    const lon = parseFloat(longitude);
    if (isNaN(lat) || isNaN(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
      setSearchError(t("err_query_invalid"));
      return;
    }
    setVerifying(true);
    try {
      const resp = await api.reverseGeocode(lat, lon);
      if (resp.resolved) {
        const parts: string[] = [];
        if (resp.village_or_town) parts.push(resp.village_or_town);
        if (resp.taluk) parts.push(resp.taluk);
        if (resp.district) parts.push(resp.district);
        if (resp.state) parts.push(resp.state);
        const hierarchyText = parts.length > 0 ? parts.join(", ") : (resp.display_name || "");
        setLocationProvenance(hierarchyText ? `${t("location_provenance")}: ${hierarchyText}` : t("location_provenance"));
      } else {
        setSearchError(t("location_no_match"));
      }
    } catch (err: any) {
      const msg = (err.message || "").toLowerCase();
      if (msg.includes("consent") || msg.includes("dpdp")) {
        setSearchError(t("consent_required"));
      } else {
        setSearchError(t("geocode_provider_unavailable"));
      }
    } finally {
      setVerifying(false);
    }
  };

  // Rainfed sync logic
  const handleWaterSourceChange = (src: string) => {
    setWaterSource(src);
    if (src === "Rainfed") {
      setIrrigationType("None (Rainfed)");
      setPumpRate("");
    } else if (irrigationType === "None (Rainfed)") {
      setIrrigationType("Drip");
    }
  };

  const handleIrrigationChange = (irr: string) => {
    setIrrigationType(irr);
    if (irr === "None (Rainfed)") {
      setWaterSource("Rainfed");
      setPumpRate("");
    }
  };

  const isRainfed = waterSource === "Rainfed" || irrigationType === "None (Rainfed)";

  // Quick sowing date chips
  const setQuickSowingDate = (offsetDays: number) => {
    const d = new Date();
    d.setDate(d.getDate() - offsetDays);
    setSowingDate(d.toISOString().split("T")[0]);
  };

  // Step 1 Submission
  const handleStep1Submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const lat = parseFloat(latitude);
    const lon = parseFloat(longitude);
    const acres = parseFloat(areaAcres);

    if (isNaN(lat) || isNaN(lon) || isNaN(acres) || acres <= 0) {
      setError(t("wizard_validation_coords"));
      return;
    }

    const dischargeRate = pumpRate.trim() && !isRainfed ? parseFloat(pumpRate) : null;
    const provenance = dischargeRate && dischargeRate > 0 ? pumpProvenance : null;

    setLoading(true);
    try {
      const farm = await api.createFarm({
        name: name.trim() || "Main Farm Parcel",
        latitude: lat,
        longitude: lon,
        area_acres: acres,
        water_source: waterSource,
        water_availability: waterAvailability,
        irrigation_type: irrigationType,
        pump_discharge_rate: dischargeRate,
        pump_rate_provenance: provenance,
        soil_type: soilType,
      });

      setCreatedFarmId(farm.id);
      setStep(2);
    } catch (err: any) {
      setError(err.message || t("wizard_error_create_farm"));
    } finally {
      setLoading(false);
    }
  };

  // Step 2 Submission
  const handleStep2Submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!createdFarmId) return;
    setError(null);

    setLoading(true);
    try {
      await api.registerCrop(createdFarmId, {
        crop_id: selectedCropId,
        sowing_date: sowingDate,
        current_stage: selectedStage,
      });

      const updatedFarm = await api.getFarm(createdFarmId);
      onFarmCreated(updatedFarm);
    } catch (err: any) {
      setError(err.message || t("wizard_error_register_crop"));
    } finally {
      setLoading(false);
    }
  };

  const currentCrop = catalog.find((c) => c.crop_id === selectedCropId);

  // Soil options mapped with purely localized labels
  const soilOptions = [
    { value: "Red Soil", labelKey: "soil_red" },
    { value: "Black Soil", labelKey: "soil_black" },
    { value: "Clay", labelKey: "soil_clay" },
    { value: "Sandy Loam", labelKey: "soil_sandy_loam" },
    { value: "Alluvial", labelKey: "soil_alluvial" },
    { value: "Loam", labelKey: "soil_loam" },
  ];

  // Water source options
  const waterSourceOptions = [
    { value: "Borewell", labelKey: "water_borewell" },
    { value: "Canal", labelKey: "water_canal" },
    { value: "Rainfed", labelKey: "water_rainfed" },
    { value: "Farm Pond", labelKey: "water_pond" },
    { value: "Open Well / River", labelKey: "water_open_well" },
  ];

  // Water availability options
  const waterAvailabilityOptions = [
    { value: "Abundant", labelKey: "water_abundant" },
    { value: "Adequate", labelKey: "water_adequate" },
    { value: "Limited", labelKey: "water_limited" },
    { value: "Scarce", labelKey: "water_scarce" },
  ];

  // Irrigation options
  const irrigationOptions = [
    { value: "Drip", labelKey: "irr_drip" },
    { value: "Sprinkler", labelKey: "irr_sprinkler" },
    { value: "Flood", labelKey: "irr_flood" },
    { value: "Furrow", labelKey: "irr_furrow" },
    { value: "None (Rainfed)", labelKey: "irr_none" },
  ];

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm sm:flex sm:items-center sm:justify-center p-0 sm:p-4 overflow-y-auto">
      <div className="min-h-screen sm:min-h-0 bg-white w-full sm:max-w-2xl sm:rounded-2xl shadow-2xl border-0 sm:border border-slate-200 flex flex-col justify-between my-0 sm:my-8">
        {/* Sticky Top Header with Progress Bar */}
        <div className="sticky top-0 z-20 bg-white/95 backdrop-blur-md px-5 pt-5 pb-3 border-b border-slate-100 sm:rounded-t-2xl">
          {/* Progress Bar (50% for Step 1, 100% for Step 2) */}
          <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden mb-3">
            <div
              className="bg-agri-600 h-full transition-all duration-300 rounded-full"
              style={{ width: step === 1 ? "50%" : "100%" }}
            />
          </div>

          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              {step === 2 && (
                <button
                  type="button"
                  onClick={() => setStep(1)}
                  className="p-1 text-slate-500 hover:text-slate-800 rounded-lg hover:bg-slate-100 transition-colors"
                  aria-label="Back"
                >
                  <ArrowLeft className="w-5 h-5" />
                </button>
              )}
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-agri-700 uppercase tracking-wider">
                    {step === 1 ? t("wizard_progress_step1") : t("wizard_progress_step2")}
                  </span>
                  <AgriBadge variant="success" size="sm">
                    {step === 1 ? "50%" : "100%"}
                  </AgriBadge>
                </div>
                <h1 className="text-lg sm:text-xl font-bold text-slate-900 leading-tight">
                  {step === 1 ? t("wizard_step1_title") : t("wizard_step2_title")}
                </h1>
              </div>
            </div>

            <button
              type="button"
              onClick={onCancel}
              className="p-2 text-slate-400 hover:text-slate-600 rounded-xl hover:bg-slate-100 transition-colors"
              aria-label="Cancel"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <p className="text-xs text-slate-600 font-medium mt-1">
            {step === 1 ? t("wizard_step1_desc") : t("wizard_step2_desc")}
          </p>
        </div>

        {/* Scrollable Form Body */}
        <div className="px-5 py-4 sm:py-6 space-y-6 flex-1 overflow-y-auto">
          {error && (
            <div className="p-3.5 bg-red-50 border border-red-200 text-red-700 text-xs font-medium rounded-xl flex items-center justify-between">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => setError(null)}
                className="font-bold text-red-600 hover:text-red-800"
              >
                ✕
              </button>
            </div>
          )}

          {step === 1 ? (
            <form id="wizard-step1-form" onSubmit={handleStep1Submit} className="space-y-6">
              {/* Farm Name & Basic Dimensions */}
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-800 uppercase tracking-wider mb-1.5">
                    {t("label_farm_name")} *
                  </label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder={t("hint_farm_name")}
                    required
                    className="w-full px-3.5 py-2.5 text-sm font-medium bg-slate-50/70 border border-slate-300 rounded-xl focus:bg-white focus:ring-2 focus:ring-agri-600 focus:outline-none min-h-[46px]"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-800 uppercase tracking-wider mb-1.5">
                    {t("label_area_acres")} *
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0.1"
                    value={areaAcres}
                    onChange={(e) => setAreaAcres(e.target.value)}
                    required
                    className="w-full px-3.5 py-2.5 text-sm font-medium bg-slate-50/70 border border-slate-300 rounded-xl focus:bg-white focus:ring-2 focus:ring-agri-600 focus:outline-none min-h-[46px]"
                  />
                </div>
              </div>

              {/* Location & GPS Section */}
              <div className="p-4 bg-slate-50 rounded-2xl border border-slate-200 space-y-3.5">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
                  <div className="flex items-center gap-2">
                    <MapPin className="w-4 h-4 text-rose-600" />
                    <span className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                      {t("wizard_location_title")}
                    </span>
                  </div>
                  <GpsButton
                    onLocationFound={(lat, lon) => {
                      setLatitude(lat.toString());
                      setLongitude(lon.toString());
                      setLocationProvenance(t("gps_success"));
                    }}
                    btnText={t("btn_use_gps")}
                    successText={t("gps_success")}
                    failedText={t("gps_failed")}
                  />
                </div>

                {/* Village / Taluk Search */}
                <div className="space-y-1.5">
                  <label className="block text-xs font-semibold text-slate-700">
                    {t("location_search")}
                  </label>
                  <div className="flex gap-2">
                    <div className="relative flex-1">
                      <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3 pointer-events-none" />
                      <input
                        type="text"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") {
                            e.preventDefault();
                            handleSearch();
                          }
                        }}
                        placeholder={t("location_search_placeholder")}
                        className="w-full pl-9 pr-3 py-2 text-xs bg-white border border-slate-300 rounded-xl focus:ring-2 focus:ring-agri-600 min-h-[44px]"
                      />
                    </div>
                    <button
                      type="button"
                      onClick={handleSearch}
                      disabled={searching}
                      className="px-4 py-2 text-xs font-semibold bg-agri-700 text-white rounded-xl hover:bg-agri-800 disabled:opacity-50 min-h-[44px] transition-colors"
                    >
                      {searching ? "..." : t("btn_search")}
                    </button>
                  </div>

                  {searchError && (
                    <p className="text-xs text-amber-900 bg-amber-50 p-2.5 rounded-xl border border-amber-200 font-medium">
                      {searchError}
                    </p>
                  )}

                  {searchResults.length > 0 && (
                    <div className="border border-slate-200 bg-white rounded-xl max-h-44 overflow-y-auto divide-y divide-slate-100 shadow-sm">
                      <div className="px-3 py-1.5 bg-slate-100 text-[11px] font-semibold text-slate-700 uppercase tracking-wider">
                        {t("location_search_results")}
                      </div>
                      {searchResults.map((item) => {
                        const hierarchyParts: string[] = [];
                        if (item.village_or_town) hierarchyParts.push(item.village_or_town);
                        if (item.taluk) hierarchyParts.push(item.taluk);
                        if (item.district) hierarchyParts.push(item.district);
                        if (item.state) hierarchyParts.push(item.state);

                        return (
                          <button
                            key={item.place_id}
                            type="button"
                            onClick={() => handleSelectResult(item)}
                            className="w-full text-left px-3 py-2 hover:bg-agri-50 focus:bg-agri-50 transition-colors text-xs"
                          >
                            <div className="font-semibold text-slate-900 line-clamp-1">
                              {item.display_name}
                            </div>
                            {hierarchyParts.length > 0 && (
                              <div className="text-[11px] text-slate-600 font-medium">
                                {hierarchyParts.join(" • ")}
                              </div>
                            )}
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* Coordinates numeric inputs */}
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      {t("label_latitude")} *
                    </label>
                    <input
                      type="number"
                      step="any"
                      value={latitude}
                      onChange={(e) => {
                        setLatitude(e.target.value);
                        setLocationProvenance("");
                      }}
                      required
                      className="w-full px-3 py-2 text-xs bg-white border border-slate-300 rounded-xl focus:ring-1 focus:ring-agri-600 font-mono"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      {t("label_longitude")} *
                    </label>
                    <input
                      type="number"
                      step="any"
                      value={longitude}
                      onChange={(e) => {
                        setLongitude(e.target.value);
                        setLocationProvenance("");
                      }}
                      required
                      className="w-full px-3 py-2 text-xs bg-white border border-slate-300 rounded-xl focus:ring-1 focus:ring-agri-600 font-mono"
                    />
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <button
                    type="button"
                    onClick={handleVerifyPlace}
                    disabled={verifying || !latitude || !longitude}
                    className="px-3 py-1.5 text-xs font-semibold bg-slate-200 text-slate-800 rounded-lg hover:bg-slate-300 disabled:opacity-50 transition-colors"
                  >
                    {verifying ? "..." : t("gps_verify")}
                  </button>
                  {locationProvenance && (
                    <span className="text-xs text-agri-800 font-semibold truncate max-w-full">
                      ✓ {locationProvenance}
                    </span>
                  )}
                </div>

                <span className="block text-[11px] text-slate-500 font-medium">
                  {t("hint_gps_or_manual")}
                </span>
              </div>

              {/* Soil & Water Infrastructure */}
              <div className="space-y-4">
                <div className="flex items-center gap-2">
                  <Layers className="w-4 h-4 text-amber-700" />
                  <span className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                    {t("wizard_soil_water_title")}
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                      {t("label_soil_type")} *
                    </label>
                    <select
                      value={soilType}
                      onChange={(e) => setSoilType(e.target.value)}
                      className="w-full px-3 py-2.5 text-sm bg-white border border-slate-300 rounded-xl focus:ring-2 focus:ring-agri-600 min-h-[46px]"
                    >
                      {soilOptions.map((s) => (
                        <option key={s.value} value={s.value}>
                          {t(s.labelKey)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                      {t("label_water_source")} *
                    </label>
                    <select
                      value={waterSource}
                      onChange={(e) => handleWaterSourceChange(e.target.value)}
                      className="w-full px-3 py-2.5 text-sm bg-white border border-slate-300 rounded-xl focus:ring-2 focus:ring-agri-600 min-h-[46px]"
                    >
                      {waterSourceOptions.map((w) => (
                        <option key={w.value} value={w.value}>
                          {t(w.labelKey)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                      {t("label_water_availability")} *
                    </label>
                    <select
                      value={waterAvailability}
                      onChange={(e) => setWaterAvailability(e.target.value)}
                      className="w-full px-3 py-2.5 text-sm bg-white border border-slate-300 rounded-xl focus:ring-2 focus:ring-agri-600 min-h-[46px]"
                    >
                      {waterAvailabilityOptions.map((wa) => (
                        <option key={wa.value} value={wa.value}>
                          {t(wa.labelKey)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                      {t("label_irrigation_type")} *
                    </label>
                    <select
                      value={irrigationType}
                      onChange={(e) => handleIrrigationChange(e.target.value)}
                      className="w-full px-3 py-2.5 text-sm bg-white border border-slate-300 rounded-xl focus:ring-2 focus:ring-agri-600 min-h-[46px]"
                    >
                      {irrigationOptions.map((irr) => (
                        <option key={irr.value} value={irr.value}>
                          {t(irr.labelKey)}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>

              {/* Pump Details */}
              <div
                className={`p-4 rounded-2xl border transition-all ${
                  isRainfed
                    ? "bg-slate-100/70 border-slate-200 opacity-60"
                    : "bg-slate-50 border-slate-200"
                }`}
              >
                <div className="flex items-center gap-2 mb-3">
                  <Zap className="w-4 h-4 text-emerald-700" />
                  <span className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                    {t("wizard_pump_title")}
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      {t("label_pump_rate")}
                    </label>
                    <input
                      type="number"
                      step="100"
                      min="1"
                      disabled={isRainfed}
                      value={pumpRate}
                      onChange={(e) => setPumpRate(e.target.value)}
                      placeholder="e.g. 12000"
                      className="w-full px-3 py-2 text-xs bg-white border border-slate-300 rounded-xl focus:ring-1 focus:ring-agri-600 min-h-[42px]"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      {t("label_pump_provenance")}
                    </label>
                    <select
                      disabled={isRainfed || !pumpRate.trim()}
                      value={pumpProvenance}
                      onChange={(e) => setPumpProvenance(e.target.value)}
                      className="w-full px-3 py-2 text-xs bg-white border border-slate-300 rounded-xl focus:ring-1 focus:ring-agri-600 min-h-[42px]"
                    >
                      <option value="MEASURED">{t("pump_prov_measured")}</option>
                      <option value="FARMER_ENTERED">{t("pump_prov_farmer_entered")}</option>
                      <option value="ESTIMATED">{t("pump_prov_estimated")}</option>
                    </select>
                  </div>
                </div>

                {isRainfed && (
                  <p className="text-[11px] text-slate-500 font-medium mt-2">
                    {t("wizard_pump_disabled_hint")}
                  </p>
                )}
              </div>
            </form>
          ) : (
            <form id="wizard-step2-form" onSubmit={handleStep2Submit} className="space-y-6">
              {/* Crop Selection */}
              <div>
                <label className="block text-xs font-bold text-slate-800 uppercase tracking-wider mb-2">
                  {t("label_select_crop")} *
                </label>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {catalog.map((c) => {
                    const isSelected = selectedCropId === c.crop_id;
                    const cropTitle = lang === "kn" ? c.name_kn : c.name_en;
                    const altTitle = lang === "kn" ? c.name_en : c.name_kn;

                    return (
                      <button
                        key={c.crop_id}
                        type="button"
                        onClick={() => setSelectedCropId(c.crop_id)}
                        className={`p-3.5 rounded-xl border text-left flex items-start justify-between transition-all min-h-[64px] ${
                          isSelected
                            ? "bg-agri-50 border-agri-600 ring-2 ring-agri-200 shadow-xs"
                            : "bg-white border-slate-200 hover:border-slate-300"
                        }`}
                      >
                        <div className="flex items-center gap-2.5">
                          <div
                            className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${
                              isSelected
                                ? "bg-agri-700 text-white"
                                : "bg-slate-100 text-slate-600"
                            }`}
                          >
                            <Sprout className="w-5 h-5" />
                          </div>
                          <div>
                            <span className="text-sm font-bold text-slate-900 block leading-tight">
                              {cropTitle}
                            </span>
                            <span className="text-xs text-slate-500 font-medium">
                              {altTitle}
                            </span>
                          </div>
                        </div>

                        {isSelected ? (
                          <CheckCircle2 className="w-5 h-5 text-agri-700 flex-shrink-0" />
                        ) : (
                          <span className="text-[11px] text-slate-400 font-medium">
                            ~{c.typical_duration_days}d
                          </span>
                        )}
                      </button>
                    );
                  })}
                </div>
                <span className="block text-xs text-slate-500 font-medium mt-2">
                  {t("hint_crop_catalog")}
                </span>
              </div>

              {/* Sowing Date with Quick Chips */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                    {t("label_sowing_date")} *
                  </label>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setQuickSowingDate(0)}
                      className="px-2.5 py-1 text-xs font-semibold bg-slate-100 text-slate-700 rounded-lg hover:bg-slate-200 transition-colors"
                    >
                      {t("wizard_sowing_today")}
                    </button>
                    <button
                      type="button"
                      onClick={() => setQuickSowingDate(1)}
                      className="px-2.5 py-1 text-xs font-semibold bg-slate-100 text-slate-700 rounded-lg hover:bg-slate-200 transition-colors"
                    >
                      {t("wizard_sowing_yesterday")}
                    </button>
                  </div>
                </div>

                <div className="relative">
                  <Calendar className="w-4 h-4 text-slate-400 absolute left-3 top-3 pointer-events-none" />
                  <input
                    type="date"
                    max={new Date().toISOString().split("T")[0]}
                    value={sowingDate}
                    onChange={(e) => setSowingDate(e.target.value)}
                    required
                    className="w-full pl-9 pr-3.5 py-2.5 text-sm font-medium bg-slate-50/70 border border-slate-300 rounded-xl focus:bg-white focus:ring-2 focus:ring-agri-600 min-h-[46px]"
                  />
                </div>
              </div>

              {/* Current Growth Stage */}
              <div>
                <label className="block text-xs font-bold text-slate-800 uppercase tracking-wider mb-2">
                  {t("label_current_stage")} *
                </label>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {currentCrop?.stages.map((st, idx) => {
                    const isStageSelected = selectedStage === st.stage_id;
                    const stageLabel = lang === "kn" ? st.label_kn : st.label_en;

                    return (
                      <button
                        key={st.stage_id}
                        type="button"
                        onClick={() => setSelectedStage(st.stage_id)}
                        className={`p-3 rounded-xl border text-center transition-all min-h-[58px] flex flex-col items-center justify-center ${
                          isStageSelected
                            ? "bg-agri-700 text-white border-agri-800 shadow-sm font-bold ring-2 ring-agri-400"
                            : "bg-white border-slate-200 hover:border-slate-300 text-slate-700 font-medium"
                        }`}
                      >
                        <span className="text-[10px] opacity-75 uppercase">
                          Step #{idx + 1}
                        </span>
                        <span className="text-xs line-clamp-1">{stageLabel}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            </form>
          )}
        </div>

        {/* Sticky Action Footer */}
        <div className="sticky bottom-0 z-20 bg-white/95 backdrop-blur-md px-5 py-3.5 border-t border-slate-100 sm:rounded-b-2xl flex items-center justify-between gap-3">
          {step === 1 ? (
            <>
              <AgriButton
                variant="outline"
                size="md"
                onClick={onCancel}
                className="flex-1 min-h-[48px]"
              >
                {t("btn_cancel")}
              </AgriButton>
              <AgriButton
                variant="primary"
                size="md"
                type="submit"
                form="wizard-step1-form"
                loading={loading}
                className="flex-1 min-h-[48px]"
              >
                {t("btn_next")}
              </AgriButton>
            </>
          ) : (
            <>
              <AgriButton
                variant="outline"
                size="md"
                type="button"
                onClick={() => setStep(1)}
                className="flex-1 min-h-[48px]"
              >
                {t("btn_back")}
              </AgriButton>
              <AgriButton
                variant="primary"
                size="md"
                type="submit"
                form="wizard-step2-form"
                loading={loading}
                className="flex-1 min-h-[48px]"
              >
                {t("btn_submit")}
              </AgriButton>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
