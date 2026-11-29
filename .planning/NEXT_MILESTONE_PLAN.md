# AgriConnect — Milestone 4 Implementation Plan: Agrometeorological Weather Risks & Rule-Based Crop Suitability

> **Milestone:** Milestone 4 — Core Agronomic Decision Engines (Agromet Weather Risks & Rule-Based Crop Suitability)  
> **Document Version:** v2.0 (Scope-Corrected: Irrigation Prediction Permanently Removed)  
> **Target Status:** **PLANNING ONLY — AWAITING USER APPROVAL**  
> **Prerequisites:** Milestone 1 (Verified), Milestone 2 (Audited & Archived), Milestone 3 (Audited & Closed), Frontend UX Phases 1–4 (Completed)  
> **Master Reference:** `AgriConnect_GSD_Plan.md` (v1.3.1 §12 Phase P1) | `.planning/ROADMAP.md`  

---

## 1. Executive Summary & Product Scope Correction

### 1.1 Permanent Scope Removal: Irrigation Prediction
Following an authoritative product decision, **all irrigation prediction and calculation functionality is permanently removed from the AgriConnect roadmap and codebase scope**. This is a permanent architectural exclusion, not a deferred feature.

**Permanently Excluded from the Project:**
- ❌ FAO-56 Penman-Monteith reference evapotranspiration ($ET_0$) calculation.
- ❌ $ET_0 \times K_c$ crop water demand / irrigation requirement predictions.
- ❌ Irrigation scheduling algorithms.
- ❌ Irrigation quantity recommendations (in litres or mm).
- ❌ Irrigation technique selection, comparison, or optimization.
- ❌ Pump-discharge-based operating runtime predictions.
- ❌ Irrigation-related advisory cards, endpoints, schemas, and formulas.

### 1.2 Preserved Context & Baseline
- **Preserved M2 Infrastructure Profile:** Farm infrastructure attributes (`water_source`, `water_availability`, `irrigation_type`, `pump_discharge_rate`, `pump_rate_provenance`) are strictly preserved as **farmer profile and field asset records** in the database and UI (`FarmInfraCard`). They provide descriptive context for the farm parcel without driving automated irrigation calculations.
- **Preserved M1–M3 Foundation:** All existing functionality (farmer authentication, DPDP consent management, farm & crop registration, Open-Meteo weather integration with 4-tier fallback, and Nominatim geocoding) remains 100% intact with zero regressions.

### 1.3 Milestone 4 Core Objective
Milestone 4 focuses strictly on delivering **explainable, deterministic agrometeorological risk intelligence and seasonal crop suitability guidance** by synthesizing farmer context with weather data to answer:
1. **Operational Weather Risk:** *"Is it safe to spray foliar nutrients or conduct field operations today, and are weather extremes threatening my crop?"*
2. **Crop Suitability (v1):** *"Which crops are agronomic fits for my parcel's soil texture, water availability, and the current calendar season?"*

---

## 2. Safety & Agronomic Integrity Requirements

To uphold trust and prevent harm to smallholder farmers, Milestone 4 enforces the following non-negotiable safety guardrails:

1. **No Chemical or Dosage Recommendations:**
   - The agromet engine assesses **physical spray viability** (wind drift and rainfall wash-off risk) based strictly on meteorological variables.
   - It **must never** recommend specific chemical brands, active ingredients, synthetic pesticides, fungicides, or dosage rates.
2. **No Fabricated Recommendations:**
   - Every advisory output is deterministically derived from verified meteorological inputs and published ICAR/State Agriculture University agronomic standards.
   - If meteorological data is in Tier 4 (`climatological_normals`) or `unavailable`, short-term spray window advice is suppressed with an explicit prompt to perform manual field assessment.
3. **Explicit Reasoning & Limitations Disclosure:**
   - Every advisory card and API response includes transparent explanations of *why* an alert was generated and its limitations.
   - Clear bilingual disclaimers establish that advisories are operational decision aids and farmers must inspect local microclimate conditions before acting.
4. **No ML or Disease Diagnosis Before Dataset Evaluation:**
   - As mandated, public dataset research (PlantVillage candidate evaluation, licensing, class balance, lab-to-field domain shift, and empirical validation calibration) remains deferred until user results are provided. Zero computer vision models will be integrated in Milestone 4.
5. **Clear Data Provenance Tagging:**
   - Every advisory response clearly tags whether underlying weather data is `live`, `fresh_cache`, `stale_cache`, `climatological_normals`, or `unavailable`.

---

## 3. Scope Boundaries: Features Included vs. Excluded

### 3.1 Included in Milestone 4
1. **Deterministic Agrometeorological Weather-Risk Engine:**
   - **Operational Spray Window Assessment:**
     - Wind drift evaluation: $< 15$ km/h (Favorable / ಕಡಿಮೆ ಗಾಳಿ); $15 - 25$ km/h (Caution: moderate drift risk / ಎಚ್ಚರಿಕೆ: ಗಾಳಿಯ ವೇಗ ಹೆಚ್ಚು); $> 25$ km/h (Unfavorable: high drift hazard / ಸೂಕ್ತವಲ್ಲ: ತೀವ್ರ ಗಾಳಿ).
     - Precipitation wash-off evaluation: $< 30\%$ rain prob & 0 mm rain (Favorable / ಸೂಕ್ತ); $30 - 60\%$ (Caution: wash-off risk / ಎಚ್ಚರಿಕೆ: ಮಳೆ ಸಂಭವ); $> 60\%$ or active precipitation (Unfavorable: wash-off risk / ಸೂಕ್ತವಲ್ಲ: ಮಳೆಯಿಂದ ಔಷಧ ನಷ್ಟ).
     - Overall status: `FAVORABLE`, `CAUTION`, `UNFAVORABLE`.
   - **Extreme Temperature & Crop Thermal Stress Alert:**
     - Evaluates daily $T_{max}$ and $T_{min}$ against catalog crop thermal boundaries.
     - Heat stress alert ($T_{max} > 38^\circ\text{C}$ or crop-specific threshold during flowering).
     - Cold/frost stress alert ($T_{min} < 10^\circ\text{C}$ for sensitive tropical crops).
     - Status: `NORMAL`, `HEAT_STRESS_WARNING`, `COLD_STRESS_WARNING`.
   - **Heavy Rain / Drainage Alert:**
     - Forecast precipitation $\ge 10$ mm or $\ge 60\%$ probability in the next 24 hours generates a prompt warning: *"Heavy rain expected. Ensure plot drainage channels are clear and suspend field spraying/fertilizer broadcasting."*
2. **Rule-Based Crop Suitability Recommender (v1):**
   - Matches a parcel's fixed soil texture (`soil_type`), water availability tier (`water_availability`), and current season (`Kharif`, `Rabi`, `Summer/Zaid`) against the 10 catalog crops.
   - Generates deterministic suitability classifications (`HIGHLY_SUITABLE`, `MODERATELY_SUITABLE`, `NOT_RECOMMENDED`) with transparent agronomic rationale in English and Kannada. Zero ML dependencies.
3. **Farmer-Specific Advisory API:**
   - `GET /api/v1/farms/{farm_id}/advisory`: Enforces JWT authentication, tenant ownership validation, and active DPDP consent (`require_active_consent`). Returns unified weather risks and operational advisories.
   - `GET /api/v1/farms/{farm_id}/crop-recommendations`: Returns parcel-specific seasonal crop suitability recommendations.
4. **Frontend Advisory Integration:**
   - Activation of the `Advisory` (`ಸಲಹೆ`) tab in `frontend/src/components/BottomNav.tsx` and desktop `Navbar.tsx`.
   - Dedicated, high-contrast `#advisory-section` in `frontend/src/pages/Dashboard.tsx` featuring:
     - `AgrometRiskCard`: Spray window visual indicator, wind/rain drift metrics, thermal stress alerts, heavy rain warnings, and safety disclaimers.
     - `CropRecommenderCard`: Seasonal crop suitability matches with explainable agronomic reasons.
5. **Bilingual Localization & Comprehensive Testing:**
   - Complete English (`en.json`) and Kannada (`kn.json`) key parity.
   - Comprehensive unit, integration, and security regression test suite.

### 3.2 Permanently or Explicitly Excluded
- ❌ **Irrigation Engine (Permanent Exclusion):** No FAO-56 math, no $ET_0$, no $K_c$ water volume, no pump runtimes, no watering schedules.
- ❌ **Chemical/Pesticide Prescriptions (Safety Exclusion):** No brand names, active chemical ingredients, or dosage quantities.
- ❌ **Crop Disease Computer Vision (Deferred Exclusion):** Awaiting user's public dataset evaluation results.
- ❌ **Market Intelligence & Telegram Bot:** Scheduled for Milestone 5 (Phase P2).
- ❌ **Government Subsidies & Schemes:** Scheduled for Milestone 6 (Phase P3).

---

## 4. Architecture & Implementation Tasks

### 4.1 Knowledge Bases to Create (`backend/app/knowledge/`)
1. **`backend/app/knowledge/crop_suitability.json`**:
   - Deterministic rule matrix mapping soil textures (Red Soil, Black Soil, Clay, Sandy Loam, Alluvial, Loam), water tiers (Abundant, Adequate, Limited, Scarce), and seasons (Kharif: Jun–Oct, Rabi: Oct–Feb, Summer: Feb–May) to the 10 catalog crops.
   - Includes bilingual justification text (`reason_en`, `reason_kn`) derived from ICAR crop management practices.
2. **`backend/app/knowledge/agromet_thresholds.json`**:
   - Thermal stress thresholds per crop: optimal $T_{min}/T_{max}$, heat stress boundary, cold stress boundary.
   - Operational wind and precipitation thresholds for spraying safety.

### 4.2 Backend Service Modules (`backend/app/services/`)
1. **`backend/app/services/agromet.py`**:
   - `evaluate_spray_window(wind_speed_kmh, precip_prob_pct, precip_mm) -> SprayWindowResult`
   - `evaluate_temperature_stress(t_min, t_max, crop_id, stage_id) -> TemperatureStressResult`
   - `evaluate_heavy_rain_risk(forecast_precip_mm, precip_prob_pct) -> HeavyRainResult`
   - `generate_farm_advisory(farm, crop, weather) -> FarmAdvisoryResult`
2. **`backend/app/services/recommender.py`**:
   - `get_current_season(current_month: int) -> str`
   - `recommend_crops_for_farm(soil_type, water_availability, season) -> List[CropRecommendationItem]`

### 4.3 Schemas & API Contracts (`backend/app/schemas/advisory.py`)
- Pydantic v2 schemas:
  - `SprayWindowStatus`: Literal `["FAVORABLE", "CAUTION", "UNFAVORABLE"]`
  - `ThermalStressStatus`: Literal `["NORMAL", "HEAT_STRESS_WARNING", "COLD_STRESS_WARNING"]`
  - `SprayWindowAssessment`: wind speed, precipitation probability, status, recommendation (en/kn), safety disclaimer.
  - `ThermalStressAssessment`: status, observed range, impact note (en/kn).
  - `HeavyRainAssessment`: active (bool), forecast amount, drainage warning (en/kn).
  - `FarmAdvisoryResponse`: combined farm metadata, active crop context, weather summary, agromet risks, and disclaimers.
  - `CropRecommendationItem`: crop ID, name (en/kn), suitability (`HIGHLY_SUITABLE`, `MODERATELY_SUITABLE`, `NOT_RECOMMENDED`), reason (en/kn).
  - `CropRecommendationResponse`: farm context, season, recommendations array, disclaimers.

### 4.4 API Router (`backend/app/api/advisory.py`)
- `GET /api/v1/farms/{farm_id}/advisory`:
  - Validates JWT token and farm ownership (returns HTTP 404 on cross-farmer access).
  - Enforces active DPDP consent via `require_active_consent` (returns HTTP 403 on withdrawn consent).
  - Retrieves farm context, active crop context, and cached/live weather from M3 client.
  - Generates agromet risk assessment and returns `FarmAdvisoryResponse`.
- `GET /api/v1/farms/{farm_id}/crop-recommendations`:
  - Evaluates farm parcel attributes against `crop_suitability.json`. Returns `CropRecommendationResponse`.
- Wire router into `backend/app/main.py` under prefix `/api/v1`.

---

## 5. Frontend Integration Tasks

### 5.1 Service Client & Types
- Create `frontend/src/types/advisory.ts` mirroring backend Pydantic models.
- Add `getFarmAdvisory(farmId: number)` and `getCropRecommendations(farmId: number)` to `frontend/src/services/api.ts`.

### 5.2 UI Components
1. **`frontend/src/components/AgrometRiskCard.tsx`**:
   - Visual Spray Window Gauge: Favorable (Green), Caution (Amber), Unfavorable (Red).
   - Wind speed and rainfall risk factor breakdowns.
   - Heavy rain and drainage alert banner.
   - Crop thermal stress notice.
   - Non-chemical safety disclaimer: "Advisory indicates meteorological spray viability only. Follow official product label instructions."
2. **`frontend/src/components/CropRecommenderCard.tsx`**:
   - Season-aware recommended crops for the parcel.
   - Suitability badges (`HIGHLY_SUITABLE`, `MODERATELY_SUITABLE`) with bilingual agronomic explanations.
3. **`Dashboard.tsx` Integration**:
   - Embed `<section id="advisory-section">` in `frontend/src/pages/Dashboard.tsx`.
   - Wire `advisory` tab in `BottomNav.tsx` and desktop `Navbar.tsx` for smooth scrolling.
   - Add "View Advisory" button in `QuickActions.tsx`.
4. **Bilingual Localization**:
   - Add all new bilingual keys to `en.json` and `kn.json` ensuring 100% key parity.

---

## 6. Detailed API Contracts

### 6.1 `GET /api/v1/farms/{farm_id}/advisory`
**Response (HTTP 200 OK):**
```json
{
  "farm_id": 1,
  "farm_name": "North Field",
  "active_crop": {
    "crop_id": "tomato",
    "crop_name_en": "Tomato",
    "crop_name_kn": "ಟೊಮೆಟೊ",
    "current_stage": "FLOWERING",
    "sowing_date": "2026-10-01",
    "days_elapsed": 52
  },
  "weather_summary": {
    "data_source": "live",
    "temp_max_c": 31.2,
    "temp_min_c": 19.5,
    "wind_speed_kmh": 11.4,
    "precipitation_mm": 0.0,
    "precipitation_probability_pct": 10.0,
    "is_stale": false
  },
  "agromet_risks": {
    "spray_window": {
      "status": "FAVORABLE",
      "wind_speed_kmh": 11.4,
      "precip_probability_pct": 10.0,
      "recommendation_en": "Favorable conditions for foliar operations before 11 AM with light winds.",
      "recommendation_kn": "ಕಡಿಮೆ ಗಾಳಿ ಇರುವುದರಿಂದ ಬೆಳಿಗ್ಗೆ 11 ಗಂಟೆಯೊಳಗೆ ಕೃಷಿ ಸಿಂಪರಣೆಗೆ ಹವಾಮಾನ ಸೂಕ್ತವಾಗಿದೆ.",
      "safety_disclaimer_en": "Meteorological viability only. Follow approved label safety directions. No chemical dosage is provided.",
      "safety_disclaimer_kn": "ಇದು ಹವಾಮಾನ ಆಧಾರಿತ ಸಲಹೆ ಮಾತ್ರ. ಯಾವುದೇ ರಾಸಾಯನಿಕ ಪ್ರಮಾಣ ಅಥವಾ ಔಷಧಿಯನ್ನು ಶಿಫಾರಸು ಮಾಡಲಾಗಿಲ್ಲ."
    },
    "temperature_stress": {
      "status": "NORMAL",
      "observed_temp_max_c": 31.2,
      "observed_temp_min_c": 19.5,
      "stress_note_en": "Temperatures are within the optimal growth band for Tomato.",
      "stress_note_kn": "ತಾಪಮಾನವು ಟೊಮೆಟೊ ಬೆಳೆಗೆ ಸೂಕ್ತವಾದ ಮಟ್ಟದಲ್ಲಿದೆ."
    },
    "heavy_rain_alert": {
      "active": false,
      "forecast_precip_mm": 0.0,
      "warning_en": "No heavy rainfall forecasted in the next 24 hours.",
      "warning_kn": "ಮುಂದಿನ 24 ಗಂಟೆಗಳಲ್ಲಿ ಭಾರಿ ಮಳೆಯ ಸಂಭವವಿಲ್ಲ."
    }
  },
  "limitations_en": "Advisories are decision aids based on local weather forecasts and general crop phenology. Inspect on-field conditions before executing field actions.",
  "limitations_kn": "ಈ ಸಲಹೆಗಳು ಹವಾಮಾನ ಮುನ್ಸೂಚನೆಯನ್ನು ಆಧರಿಸಿವೆ. ಹೊಲದ ಸ್ಥಳೀಯ ಪರಿಸ್ಥಿತಿಯನ್ನು ಪರಿಶೀಲಿಸಿ ನಿರ್ಧಾರಗಳನ್ನು ತೆಗೆದುಕೊಳ್ಳಿ.",
  "generated_at_utc": "2026-11-22T07:15:00Z"
}
```

### 6.2 `GET /api/v1/farms/{farm_id}/crop-recommendations`
**Response (HTTP 200 OK):**
```json
{
  "farm_id": 1,
  "farm_name": "North Field",
  "soil_type": "Red Soil",
  "water_availability": "Adequate",
  "current_season": "Rabi",
  "recommendations": [
    {
      "crop_id": "ragi",
      "name_en": "Finger Millet (Ragi)",
      "name_kn": "ರಾಗಿ",
      "suitability": "HIGHLY_SUITABLE",
      "reason_en": "Excellent match for Red Soil with moderate water demand.",
      "reason_kn": "ಕೆಂಪು ಮಣ್ಣಿಗೆ ಅತ್ಯುತ್ತಮ ಬೆಳೆ ಮತ್ತು ಮಿತ ನೀರಿನಲ್ಲಿ ಉತ್ತಮ ಇಳುವರಿ."
    },
    {
      "crop_id": "groundnut",
      "name_en": "Groundnut",
      "name_kn": "ಕಡಲೆಕಾಯಿ",
      "suitability": "HIGHLY_SUITABLE",
      "reason_en": "Thrives in well-drained Red Soil in Rabi season.",
      "reason_kn": "ರಬಿ ಹಂಗಾಮಿನಲ್ಲಿ ಉತ್ತಮ ನೀರು ಬಸಿದುಹೋಗುವ ಕೆಂಪು ಮಣ್ಣಿಗೆ ಸೂಕ್ತವಾಗಿದೆ."
    }
  ],
  "disclaimer_en": "Based on ICAR regional suitability matrices. Local microclimate and market demand should be considered.",
  "disclaimer_kn": "ಇದು ಪ್ರಾದೇಶಿಕ ಕೃಷಿ ಸಂಶೋಧನಾ ಮಾರ್ಗಸೂಚಿಗಳನ್ನು ಆಧರಿಸಿದೆ. ಸ್ಥಳೀಯ ಹವಾಗುಣವನ್ನು ಗಮನಿಸಿ ಬೆಳೆ ಆಯ್ಕೆ ಮಾಡಿ."
}
```

---

## 7. Testing Strategy

### 7.1 Backend Unit & Logic Tests
1. **Spray Window Decision Matrix:**
   - Test wind boundary conditions: $10$ km/h (Favorable), $18$ km/h (Caution), $28$ km/h (Unfavorable).
   - Test precipitation boundaries: $10\%$ (Favorable), $45\%$ (Caution), $75\%$ (Unfavorable).
   - Test combined conditions (high wind + low rain = Unfavorable; low wind + high rain = Unfavorable).
2. **Crop Thermal Stress Tests:**
   - Test heat stress detection above threshold ($38^\circ\text{C}$).
   - Test cold stress detection below threshold ($10^\circ\text{C}$).
   - Test normal thermal band.
3. **Heavy Rain Interlock Alert Tests:**
   - Test rainfall $\ge 10$ mm or $\ge 60\%$ probability activates warning.
4. **Crop Suitability Rules Test:**
   - Black Soil + Abundant Water recommends Cotton/Paddy.
   - Sandy Loam + Limited Water recommends Ragi/Groundnut.
   - Clay Soil + Scarce Water marks heavy water crops as Not Recommended.
5. **No-Active-Crop Farm Handling:**
   - Test farm with zero active crops returns general weather operational conditions and prompts crop registration.

### 7.2 Integration & Security Regression Tests
1. **Tenant Isolation:**
   - Farmer A cannot query Farmer B's advisory (HTTP 404).
2. **Consent Interlock:**
   - Withdrawn DPDP consent returns HTTP 403 `consent_required`.
3. **Weather Fallback Integration:**
   - Advisory functions properly across all M3 weather tiers (`live`, `fresh_cache`, `stale_cache`, `climatological_normals`, `unavailable`).
   - Suppresses short-term spray window advice when weather is in historical normals or unavailable.
4. **Full Regression:**
   - All 80 existing M1–M3 tests continue to pass without failure.

### 7.3 Frontend Verification
1. `npm --prefix frontend run build` (`tsc -b && vite build`) with zero errors.
2. English/Kannada dictionary parity (zero missing keys, zero duplicates).

---

## 8. Measurable Acceptance Criteria (Definition of Done)

| Requirement / Invariant | Verification Standard |
| :--- | :--- |
| **No Irrigation Artifacts** | Zero references to FAO-56, $ET_0$, $K_c$, irrigation volumes, pump operating runtimes, or watering schedules anywhere in the new endpoints, schemas, or cards. |
| **Preserved M2 Infrastructure** | Farm infrastructure attributes remain accessible as descriptive profile fields in `FarmInfraCard`. |
| **Agromet Risk Accuracy** | Spray window and thermal stress status accurately reflect meteorological inputs according to defined thresholds. |
| **Safety Disclaimers** | Every advisory card prominently displays non-chemical safety disclosures in English and Kannada. |
| **Crop Recommender Logic** | Recommendations explain specific soil, water, and seasonal suitability without ML dependencies. |
| **Tenant Isolation & Consent** | Strict HTTP 404 for non-owned farms; HTTP 403 when DPDP consent is inactive. |
| **Mobile Navigation** | `Advisory` tab accessible in `BottomNav` and desktop `Navbar` with smooth scroll targeting. |
| **Localization Parity** | 100% key parity across `en.json` and `kn.json` (0 missing, 0 duplicates). |
| **Zero M1–M3 Regressions** | All 80 existing pytest tests and 25/25 E2E steps continue to pass cleanly. |

---

## 9. Implementation Phases

```
Phase 1: Knowledge Bases & Agromet Services (crop_suitability.json, agromet_thresholds.json, agromet.py, recommender.py)
   ↓
Phase 2: Schemas, Endpoints & Security (advisory.py, /api/v1/farms/{id}/advisory, /api/v1/farms/{id}/crop-recommendations)
   ↓
Phase 3: Backend Unit, Decision Matrix & Tenant Isolation Tests
   ↓
Phase 4: Frontend Advisory Cards & Navigation Integration (AgrometRiskCard, CropRecommenderCard, BottomNav)
   ↓
Phase 5: Bilingual Parity, Production Build & E2E Verification
```
