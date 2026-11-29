# AgriConnect — Master Roadmap & Milestone Progress

> **Master Architecture:** [`AgriConnect_GSD_Plan.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/AgriConnect_GSD_Plan.md) (v1.3.1)  
> **Methodology:** Getting Shit Done (GSD)  
> **Last Updated:** 2026-11-25  
> **Scope Directive:** Permanent exclusion of irrigation predictions (FAO-56, ET₀, watering quantities, pump runtimes); deferred disease vision model pending public dataset research results.

---

## Milestone Execution Status

```
[M1: Basic Foundation] -> [M2: Farmer Context Store] -> [M3: Weather & Connectors] -> [M4: Agromet Risks & Recommender]
      COMPLETE                     COMPLETE                     COMPLETE                         READY FOR PLANNING
```

---

## Milestones Summary

### ✅ Milestone 1 — Basic Website and Backend Foundation
- **Status:** **COMPLETE & VERIFIED**
- **Plan:** [`.planning/MILESTONE_1_PLAN.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/MILESTONE_1_PLAN.md)
- **Scope:** Root monorepo structure, minimal FastAPI backend (`/api/v1/health`), React + Vite + Tailwind frontend shell, bilingual English/Kannada static dictionary toggle, SQLite initialization and unit tests.
- **Outcome:** Verified end-to-end connectivity, responsive homepage layout, zero business logic leaks.

---

### ✅ Milestone 2 — Farmer Onboarding, Farm Setup & Crop Registration
- **Status:** **COMPLETE & ARCHIVED**
- **Plan:** [`.planning/MILESTONE_2_PLAN.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/MILESTONE_2_PLAN.md) (v2.1.2)
- **Audit Report:** [`.planning/v2.0-MILESTONE-AUDIT.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/v2.0-MILESTONE-AUDIT.md)
- **Archive:** [`.planning/milestones/v2.0-ROADMAP.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/milestones/v2.0-ROADMAP.md) | [`.planning/milestones/v2.0-SUMMARY.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/milestones/v2.0-SUMMARY.md)
- **Scope:** Relational Farmer Context Store (`Farmer`, `Farm`, `CropOnFarm`), dialect-safe SQLite cascade listener, minimal JWT auth with mandatory `SECRET_KEY`, dual consent architecture with operational write guard, farm parcel CRUD with rainfed and pump provenance checks, regional crop catalog with 10 crops, privacy export & permanent account deletion, bilingual frontend wizard.
- **Outcome:** 30/30 pytest tests passed, strict TypeScript clean, Vite production build clean, 17/17 E2E steps passed, audit passed with zero blocking issues.

---

### ✅ Milestone 3 — External Weather & Geocoding Connectors
- **Status:** **COMPLETE & CLOSED**
- **Plan:** [`.planning/MILESTONE_3_PLAN.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/MILESTONE_3_PLAN.md)
- **Audit Report:** [`.planning/MILESTONE_3_PHASE5_FINAL_AUDIT.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/MILESTONE_3_PHASE5_FINAL_AUDIT.md)
- **Scope:** Open-Meteo client with 4-tier fallback hierarchy (Live $\to$ Fresh Cache $\le 3$h $\to$ Stale Cache $\le 24$h $\to$ Climatological Normals $\to$ Manual Field Observation), Nominatim geocoding connector with shared 1.0s rate limiter and cross-event-loop lock resilience, weather cockpit, and farm coordinate resolution.
- **Outcome:** 80/80 backend pytest tests passed, 25/25 E2E integration scenarios verified (74 assertions), clean TypeScript compilation, and 100% English/Kannada key parity.

---

### ✅ Frontend UX Redesign (Phases 1–4)
- **Status:** **COMPLETE & VERIFIED**
- **Plan:** [`.planning/FRONTEND_UX_REDESIGN_PLAN.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/FRONTEND_UX_REDESIGN_PLAN.md)
- **Scope:** Accessible typography and color tokens; responsive `BottomNav` and top sticky `FarmSwitcher`; decomposed dashboard cockpit (`FarmHeader`, `CropTimeline`, `QuickActions`, `WeatherSection`, `FarmInfraCard`); mobile 2-step `FarmSetupWizard` with progress tracking; mobile bottom-sheet `AuthModal` with numeric keypad and +91 prefix; dedicated `SettingsDrawer` preserving DPDP governance.
- **Outcome:** Vite production build clean, zero TypeScript errors, 80/80 backend tests passing, 224 localized keys with 100% bilingual parity.

---

### ⏳ Milestone 4 — Core Agronomic Decision Engines (Agromet Risks & Crop Suitability)
- **Status:** **READY FOR PLANNING / AWAITING APPROVAL**
- **Plan:** [`.planning/NEXT_MILESTONE_PLAN.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/NEXT_MILESTONE_PLAN.md) (v2.0)
- **Scope Directives:**
  - **Permanent Exclusion:** All irrigation predictions (FAO-56, $ET_0$, watering volumes, pump runtimes) permanently removed.
  - **Deferred Exclusion:** Disease vision model deferred pending user public dataset research results.
  - **Preserved Context:** Farm infrastructure fields (`soil_type`, `water_source`, `water_availability`, `irrigation_type`, `pump_discharge_rate`, `pump_rate_provenance`) preserved as descriptive farmer profile assets.
- **Planned Focus:**
  1. Deterministic agrometeorological weather-risk engine (wind drift and rainfall wash-off spray viability, heavy rain drainage warning, crop thermal stress alerts).
  2. Rule-based crop suitability recommender using verified agronomic rules (matching soil, water availability, and calendar season against catalog crops).
  3. Farmer-specific advisory API with ownership validation and DPDP consent interlock.
  4. Frontend advisory integration (`AgrometRiskCard`, `CropRecommenderCard`, dashboard section, mobile navigation).
  5. Bilingual localization and comprehensive testing.

---

### 🔮 Future Milestones (P2–P5)
- **Phase P2 (Milestone 5A):** Market Intelligence (APMC Mandi prices, nearby comparison, benchmark provenance) — **COMPLETE & VERIFIED** ✅
- **Phase P2 (Milestone 5B):** Telegram Bot Adapter (secure deep-link token binding, private-chat webhook, EN/KN commands reusing existing services) — **COMPLETE & VERIFIED** ✅ (9/9 M5B tests; 153/153 backend regression)
- **Phase P3 (Milestone 6):** Government Assistance & Subsidies Matcher (`schemes_db.json`, KCC guide) — **COMPLETE & VERIFIED** ✅ (Phases 1–4 complete; 18/18 M6 backend tests; 171/171 backend regression; 6/6 frontend tests; 317-key EN/KN parity).
- **Phase P4 (Milestone 7):** Production Scaling (PostgreSQL migration, Indian DLT SMS gateway, expanded Indian languages).
- **Phase P5 (Milestone 8):** Omnichannel Reach (WhatsApp Cloud API, offline PWA service worker, telephony IVR).
