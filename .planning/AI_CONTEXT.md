# AgriConnect – AI Context

## Architecture & Stack
- **Frontend:** React + TypeScript, Vite, Tailwind, i18n (English/Kannada).
- **Backend:** FastAPI (Python 3.12), Pydantic v2, SQLite, async HTTP clients (Open‑Meteo, Nominatim).
- **Deployment:** Docker (not part of current repo), CI via GitHub Actions.

## Completed Milestones
- **M1–M3:** Core farmer authentication, DPDP consent, farm/crop CRUD, weather integration.
- **M4:** Deterministic agromet services, advisory/crop-suitability APIs, frontend integration, bilingual audit.
- **M5A:** Market Intelligence — Agmarknet daily price integration, verified APMC yard coordinate Haversine ranking, district/state fallback, explicit seasonal benchmarks (MSP/FRP/State Bulletin), neutral price-vs-benchmark guide, frontend `MarketPriceCard`, 298-key locale parity.
- **M5B:** Telegram Bot Adapter — Authenticated web-to-bot single-use SHA-256 hashed linking (10-min TTL, no phone-only mapping), private-chat-only webhook with constant-time secret verification, `update_id` dedup, rate limiting, DPDP consent & tenant isolation enforcement, multi-farm selection, EN/KN localization, reusing existing weather/advisory/market services (`/start`, `/help`, `/status`, `/farms`, `/farm`, `/weather`, `/advisory`, `/prices`, `/lang`, `/unlink`).
- **M6 Phase 1:** Government Assistance & Subsidies Matcher (Curated Knowledge Base & Service) — `schemes_db.json` (PM-KISAN, PMFBY, PMKSY-PDMC, KCC, Karnataka Krishi Bhagya), Pydantic schemas, deterministic `evaluate_farm_schemes()` & `build_kcc_guide()` with strict metadata/freshness/boolean-rule/document-category guards, 11/11 focused tests, 164/164 backend regression.
- **M6 Phase 2:** Government Assistance & Subsidies Matcher (FastAPI Backend Integration) — `GET /api/v1/farms/{farm_id}/schemes` and `GET /api/v1/schemes/kcc-guide` with JWT auth, DPDP consent, tenant isolation, safe active-crop resolution, 7/7 focused API tests, 171/171 backend regression.
- **M6 Phase 3:** Government Assistance & Subsidies Matcher (Frontend Integration) — `frontend/src/types/schemes.ts`, `getFarmSchemes`/`getKccGuide` in `api.ts`, `SchemesCard.tsx` integrated into `Dashboard.tsx`, 317-key EN/KN parity, `6/6` frontend tests, `tsc -b` + Vite build clean.
- **M6 Phase 4:** Final Verification — 18/18 M6 backend tests, 171/171 full backend regression, 6/6 frontend tests, `tsc -b` + Vite build clean, 317/317 EN/KN locale parity. Milestone 6 COMPLETE & VERIFIED.

## Permanent Decisions & Exclusions
- **Irrigation prediction** (FAO‑56, $ET_0$, pump runtimes) is **permanently excluded** – only descriptive irrigation‑profile fields remain.
- **No ML or disease‑diagnosis models** are on the roadmap.
- **No sell/hold profitability calculations** – transport freight, storage rentals, and future price realization are not calculated.
- Farm infrastructure fields (`water_source`, `water_availability`, `irrigation_type`, `pump_rate`) stay as descriptive profile data.

## Key API Endpoints
- `GET /api/v1/farms/{farm_id}/advisory`
- `GET /api/v1/farms/{farm_id}/crop-suitability`
- `GET /api/v1/farms/{farm_id}/market-prices`
- `POST /api/v1/telegram/link-token`, `GET /api/v1/telegram/status`, `DELETE /api/v1/telegram/link`, `POST /api/v1/telegram/webhook`
- JWT authentication, tenant isolation, DPDP consent enforcement.

## Testing Commands
- **Backend regression:** `cd backend && python -m pytest tests -q`
- **Frontend unit tests:** `npm --prefix frontend test`
- **Production build:** `npm --prefix frontend run build`

## Known Limitations
- Irrigation prediction permanently omitted – no calculation engine.
- No disease‑prediction or ML components are active or planned.
- Locale files must stay in exact parity; any mismatch blocks release.

## Token‑Efficiency Rules
- Inspect only changed files (`git diff --stat`).
- Re‑use existing reports; avoid duplicating full documentation.
- Perform only the minimal checks required for verification.
