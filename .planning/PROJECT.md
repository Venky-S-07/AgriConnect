# AgriConnect — Project Overview & State

> **Master Architecture:** [`AgriConnect_GSD_Plan.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/AgriConnect_GSD_Plan.md) (v1.3.1)  
> **Repository Root:** `c:\Users\Venkatesh A S\Desktop\AgriHUB`  
> **Current Shipped Version:** v3.1 (Milestones 1, 2, 3 & Frontend UX Redesign Shipped)  
> **Next Milestone:** Milestone 4 — Core Agronomic Decision Engines (Agromet Weather Risks & Rule-Based Crop Suitability)  
> **Scope Directive:** Permanent exclusion of irrigation predictions (FAO-56, ET₀, pump runtimes); deferred disease vision model pending public dataset research.

---

## 1. Project Vision

AgriConnect is a farmer-centric, language-agnostic-at-the-core, multilingual-at-the-interface decision-support platform designed for Indian smallholder and medium-scale farmers. It connects a farmer's specific farm context (location, soil, water availability, irrigation method, pump capacity, and crop stage) with deterministic agronomic rules, agrometeorological risk assessment, and verified regional practices.

---

## 2. Current Architecture State

### Monorepo Layout
```
AgriHUB/
├── .planning/                  # GSD planning, audits, roadmaps, and archives
│   ├── milestones/             # Archived milestone records (v2.0-ROADMAP.md, v2.0-SUMMARY.md)
│   ├── MILESTONE_1_PLAN.md     # Completed M1 plan
│   ├── MILESTONE_2_PLAN.md     # Completed M2 plan (v2.1.2)
│   ├── MILESTONE_3_PLAN.md     # Completed M3 plan (v1.1)
│   ├── MILESTONE_3_PHASE5_FINAL_AUDIT.md # M3 final audit report (v1.2)
│   ├── FRONTEND_UX_REDESIGN_PLAN.md      # Completed UX redesign plan (Phases 1–4)
│   ├── NEXT_MILESTONE_PLAN.md  # Milestone 4 implementation plan (v2.0)
│   ├── ROADMAP.md              # Master roadmap
│   ├── PROJECT.md              # Project status & architecture
│   └── STATE.md                # GSD workflow state
├── backend/                    # Python 3.14 + FastAPI + SQLAlchemy
│   ├── app/
│   │   ├── api/                # Routers: health, auth, farms, geo, weather, privacy
│   │   ├── clients/            # open_meteo.py (4-tier fallback), nominatim.py (1.0s limiter)
│   │   ├── core/               # config.py, database.py (SQLite listener), security.py (JWT)
│   │   ├── knowledge/          # crops_catalog.json (10 crops), catalog.py, climatology.py
│   │   ├── models/             # Farmer, Farm, CropOnFarm
│   │   ├── schemas/            # Pydantic V2 schemas (auth, farms, geo, weather)
│   │   └── main.py             # FastAPI entrypoint, lifespan startup secret validation
│   ├── tests/                  # 80 pytest unit, integration, and concurrency tests
│   ├── verify_m3_e2e.py        # 25-step E2E verification script (74 assertions)
│   └── agriconnect.db          # Local SQLite development database
└── frontend/                   # React 18 + Vite + TypeScript + Tailwind CSS
    └── src/
        ├── components/         # AgriButton, AgriCard, AgriBadge, BottomNav, FarmSwitcher,
        │                       # FarmHeader, CropTimeline, QuickActions, WeatherSection,
        │                       # WeatherCard, FarmInfraCard, SettingsDrawer, GpsButton, Navbar
        ├── locales/            # en.json, kn.json (224 keys each, 100% parity)
        ├── pages/              # Home, AuthModal, FarmSetupWizard, Dashboard
        ├── services/           # api.ts (typed API client)
        ├── types/              # weather.ts, geo.ts
        └── App.tsx             # Root application shell with tab and back navigation
```

---

## 3. Shipped Milestones

### Milestone 1 — Basic Website & Backend Foundation (Shipped)
- Verified basic plumbing between React frontend and FastAPI backend.
- SQLite initialization and `/api/v1/health` connectivity check.
- Mobile-responsive homepage with English / Kannada bilingual selector.

### Milestone 2 — Farmer Onboarding & Context Store (Shipped)
- Relational data models (`Farmer`, `Farm`, `CropOnFarm`) with SQLite cascade deletion.
- Engine-instance PRAGMA listener ensuring foreign keys are strictly enforced on SQLite.
- Development authentication with mock OTP (`123456`) and minimal JWT tokens.
- Dual-consent governance with authenticated withdrawal (HTTP 403 on operational writes, HTTP 200 on read-only endpoints).
- Farm parcel CRUD with rainfed consistency checks and pump rate provenance.
- Centralized regional crop catalog with single active crop policy and soft deactivation.
- Self-service privacy export (zero secrets leaked) and permanent account deletion.
- 30 backend tests passing, TypeScript clean, production build clean, 17/17 E2E steps passing.

### Milestone 3 — External Weather & Geocoding Connectors (Shipped)
- `OpenMeteoClient` with 4-tier weather fallback engine: Live $\to$ Fresh Cache $\le 3$h $\to$ Stale Cache $\le 24$h $\to$ IMD District Climatological Normals $\to$ Structured Manual Field Observation.
- `NominatimClient` with shared singleton rate limiter strictly enforcing $\ge 1.0$s interval between outbound HTTP initiations across forward and reverse geocoding with cross-event-loop lock resilience.
- 80/80 backend pytest tests passing, 25/25 E2E integration scenarios passed, clean TypeScript compilation.

### Frontend UX Redesign Phases 1–4 (Shipped)
- High-contrast, sunlight-readable typography and color tokens.
- Sticky top `FarmSwitcher` and mobile `BottomNav`.
- Decomposed cockpit: `FarmHeader`, `CropTimeline`, `QuickActions`, `WeatherSection`, `FarmInfraCard`, `SettingsDrawer`.
- Mobile 2-step `FarmSetupWizard` with progress tracking and quick date chips.
- Mobile bottom-sheet `AuthModal` with numeric keypad support and +91 prefix.
- 224 localized keys with 100% English/Kannada parity.

---

## 4. Next Milestone Goals: Milestone 4

**Objective:** Implement deterministic agrometeorological weather-risk engines and rule-based crop suitability recommendations (per `AgriConnect_GSD_Plan.md` §12 Phase P1, as updated by scope correction).

**Permanent Scope Exclusion:**
All irrigation predictions (FAO-56, $ET_0$, watering volume calculations, pump operating runtime predictions, watering schedules) are permanently removed from the project scope. Existing M2 farm infrastructure data (`water_source`, `water_availability`, `irrigation_type`, `pump_discharge_rate`, `pump_rate_provenance`) is preserved as descriptive farmer profile assets.

**Deferred Scope Exclusion:**
Computer vision disease diagnosis and leaf photo inference are deferred pending delivery of public dataset research findings.

**Planned Deliverables:**
1. **Agromet Weather Risk Engine:** Spray window assessment (wind drift & rain wash-off safety), thermal stress alert (crop heat/cold boundaries), and heavy rain drainage warning.
2. **Rule-Based Crop Recommender (v1):** Seasonal crop suitability matrix based on soil texture and water availability with explainable bilingual reasoning.
3. **Advisory Router:** `GET /api/v1/farms/{farm_id}/advisory` and `GET /api/v1/farms/{farm_id}/crop-recommendations` enforcing JWT authentication, tenant ownership, and DPDP consent.
4. **Frontend Advisory Integration:** `AgrometRiskCard` and `CropRecommenderCard` integrated into `Dashboard.tsx` and wired to navigation.
5. **Safety Guardrails:** Non-chemical operational guidance only; no synthetic chemical or pesticide dosage recommendations.
