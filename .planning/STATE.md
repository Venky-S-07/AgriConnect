# GSD Project Workflow State

> **Project:** AgriConnect  
> **Master Reference:** `AgriConnect_GSD_Plan.md` (v1.3.1)  
> **Current Shipped Baseline:** Milestone 6 (Government Assistance & Subsidies Matcher) — Complete & Verified  
> **Next Milestone:** Milestone 7 (Production Scaling) — Ready for Planning  
> **Updated:** 2026-11-25  
> **Scope Directive:** Permanent exclusion of irrigation predictions (FAO-56, ET₀, pump runtimes); deferred disease vision model pending public dataset research.

---

## Current Status
- **Milestone 1:** Completed & Verified ✅
- **Milestone 2:** Completed, Audited & Archived ✅
- **Milestone 3:** Completed, Audited & Closed ✅
- **Frontend UX Redesign (Phases 1–4):** Completed & Verified ✅
- **Milestone 4:** Completed, Audited & Verified ✅
- **Milestone 5A (Market Intelligence & Mandi Prices):** Completed, Audited & Corrected ✅
  - *Phase 1 (Knowledge Bases, Service & API):* Completed ✅
  - *Phase 2 (Proximity Haversine, Benchmark Provenance & Neutral Sell-vs-Store):* Completed & Verified ✅
- **Milestone 5B (Telegram Bot Adapter):** Completed & Verified ✅
  - *Secure Linking & Webhook:* Single-use SHA-256 hashed 10-min tokens, constant-time `X-Telegram-Bot-Api-Secret-Token`, private-chat-only, `update_id` dedup, rate limiting ✅
  - *Commands & Reuse:* `/start`, `/help`, `/status`, `/farms`, `/farm`, `/weather`, `/advisory`, `/prices`, `/lang`, `/unlink` reusing existing services in EN/KN ✅
- **Milestone 6 (Government Assistance & Subsidies Matcher):** Completed & Verified ✅
  - *Phase 1 (Curated Knowledge Base, Schemas & Deterministic Matcher Service):* Completed & Verified ✅ (11/11 M6 tests)
  - *Phase 2 (FastAPI Backend Integration):* Completed & Verified ✅ (7/7 M6 API tests)
  - *Phase 3 (Frontend Integration):* Completed & Verified ✅ (`SchemesCard`, types, API client, 317-key EN/KN parity, `tsc -b` + Vite build clean)
  - *Phase 4 (Final Verification):* Completed & Verified ✅ (171/171 backend regression; 6/6 frontend tests; zero unresolved issues)

---

## Test & Acceptance Baselines
- Backend Pytest: **171 passed, 0 failed, 0 skipped** (9.27s) — 80 M1–M3 baseline + 49 M4 + 15 M5A + 9 M5B + 11 M6 Phase 1 + 7 M6 Phase 2 tests
- M6 Phase 2 Focused Pytest: **7 passed, 0 failed, 0 skipped** (0.82s)
- M6 Phase 1 Focused Pytest: **11 passed, 0 failed, 0 skipped** (0.91s)
- M5B Focused Pytest: **9 passed, 0 failed, 0 skipped** (1.97s)
- Frontend Unit/Contract Tests: **6/6 passed**
- Frontend TypeScript: **Clean strict typecheck (`tsc -b`)**
- Frontend Build: **Vite production bundle built cleanly** (0 warnings/errors)
- Bilingual Parity: **317 keys each in en.json and kn.json (100% exact match, 0 differences)**
- Proximity Ranking: **Haversine ascending order for verified APMC coordinates; unverified coordinates fallback with distance_km=null**
- Benchmark Metadata: **Explicit distinction between GOVERNMENT_MSP, GOVERNMENT_FRP, and STATE_PRICE_BULLETIN**
- Security Invariants: **JWT authentication, tenant ownership, DPDP consent guards active across advisory, market, and Telegram bot endpoints; Telegram secrets & raw link tokens excluded from logs and privacy export**

---

## Next Action
Milestone 6 (Government Assistance & Subsidies Matcher) complete and verified.
Ready for **Milestone 7: Production Scaling** planning when requested.
