# AgriConnect — Frontend UX Audit & Evidence-Based Redesign Plan

**Document Version:** 1.0  
**Date:** 2026-11-19  
**Status:** Architecture & Design Plan (Approved for Planning — Implementation Pending Approval)  
**Deliverable Path:** `.planning/FRONTEND_UX_REDESIGN_PLAN.md`  
**Target Platform:** Mobile-First Responsive Web Application (React 18 + Tailwind CSS + Lucide Icons)

---

## 1. Current-State Audit

A comprehensive code-level inspection was performed across all frontend components, pages, routing, styling, localization dictionaries, and API service integrations under `frontend/src/`.

### 1.1 Source Files Audited
- `frontend/src/App.tsx`: Top-level application shell, state-based view switching (`home` | `dashboard` | `wizard`), authenticated session restoration, localization state.
- `frontend/src/components/Navbar.tsx`: Fixed header, language toggle (`en` / `kn`), farmer name badge, login trigger, logout button.
- `frontend/src/components/WeatherCard.tsx`: Unified weather presentation, 4-tier provenance badge, current observed weather, 24h (3h slices) forecast, 7-day daily forecast, IMD climatological normals disclosure, manual assessment checklist.
- `frontend/src/components/GpsButton.tsx`: HTML5 Geolocation API trigger with error/success status text.
- `frontend/src/components/StatusBadge.tsx`: Technical backend health polling component (`http://localhost:8000/api/v1/health`).
- `frontend/src/pages/Home.tsx`: Landing page, hero banner, feature roadmap cards, backend health widget.
- `frontend/src/pages/AuthModal.tsx`: Modal dialog for 10-digit mobile login/registration with OTP and DPDP consent checkboxes.
- `frontend/src/pages/FarmSetupWizard.tsx`: Two-step modal wizard for farm parcel infrastructure (coordinates, GPS, geocoding search, soil, water source, pump discharge rate) and active crop registration.
- `frontend/src/pages/Dashboard.tsx`: Monolithic cockpit containing farm selector tabs, weather card, farm parcels grid with crop management, consent management panel, and three separate modal forms (Edit Farm, Subsequent Crop, Update Stage).
- `frontend/src/services/api.ts`: Typed Fetch client interfacing with FastAPI backend (`/auth`, `/farms`, `/crops`, `/geo`, `/privacy`).
- `frontend/src/types/weather.ts` & `frontend/src/types/geo.ts`: TypeScript contracts mirroring backend Pydantic schemas.
- `frontend/src/locales/en.json` & `frontend/src/locales/kn.json`: Bilingual localization dictionaries with 156 keys each.
- `frontend/src/index.css` & `frontend/tailwind.config.js`: Tailwind typography, palette (`agri: 50..900`), and basic base styles.

### 1.2 Inventory of Supported Backend Capabilities
The frontend currently integrates with the following live, verified backend contracts:
1. **Authentication & Identity (`/api/v1/auth`)**:
   - `POST /auth/dev-login`: 10-digit Indian phone number (`^[6-9]\d{9}$`), fixed dev OTP (`123456`), mandatory DPDP consent, optional image training consent.
   - `GET /auth/me`: Profile retrieval (`phone_number`, `full_name`, `preferred_lang`, `dpdp_consent`, `has_farms`).
   - `PATCH /auth/consent`: Update DPDP general consent and image training consent.
2. **Farm Management (`/api/v1/farms`)**:
   - `POST /farms`: Create farm parcel with coordinates, area, soil texture, water source, irrigation type, and optional pump discharge rate with provenance.
   - `GET /farms`: List all parcels belonging to the authenticated farmer.
   - `GET /farms/{farm_id}`: Retrieve detailed farm record with associated crop cycles.
   - `PUT /farms/{farm_id}`: Update farm name and coordinates.
   - `DELETE /farms/{farm_id}`: Delete farm parcel (cascades to crops).
3. **Crops & Agronomic Stages (`/api/v1/crops` & `/api/v1/farms/{farm_id}/crops`)**:
   - `GET /crops/catalog`: Catalog of regional crops (Ragi, Maize, Tomato, Groundnut, etc.) with validated stage lists (`stage_id`, `label_en`, `label_kn`) and typical duration days.
   - `POST /farms/{farm_id}/crops`: Register crop cycle with `sowing_date` and initial `current_stage`.
   - `PUT /farms/{farm_id}/crops/{crop_record_id}`: Update crop stage or sowing date.
   - `PATCH /farms/{farm_id}/crops/{crop_record_id}/deactivate`: Mark active crop as harvested/dormant.
4. **Geocoding & Location (`/api/v1/geo`)**:
   - `GET /geo/search?q={query}`: Forward village/taluk search (Nominatim with Karnataka bounding box bias, 24h cache, 1.0s rate-limit).
   - `GET /geo/reverse?lat={lat}&lon={lon}`: Reverse geocoding to village, taluk, district, state.
5. **Weather & Provenance (`/api/v1/farms/{farm_id}/weather`)**:
   - `GET /farms/{farm_id}/weather`: 4-tier fallback engine (Tier 1: Live Open-Meteo, Tier 2: Fresh Cache $\le 3\text{h}$, Tier 3: Stale Cache $3\text{h} < t \le 24\text{h}$, Tier 4: Climatological Normals / Unavailable) providing current conditions, next 24h (3h slices), and 7-day daily forecast.
6. **Privacy & Data Governance (`/api/v1/privacy`)**:
   - `GET /privacy/export`: Full JSON data export excluding secrets.
   - `DELETE /privacy/delete-account`: Permanent account, farm, and crop purge.

---

## 2. Problems Discovered

The audit revealed major usability, visual, and architectural deficiencies that make the application feel like an internal engineering dashboard rather than a high-trust agricultural advisory tool.

### 2.1 Visual Design & Typography
- **Microscopic and Strained Typography:** Critical metrics and descriptions use `text-[9px]`, `text-[10px]`, `text-[11px]`, and `text-xs` (12px). Under outdoor field conditions with bright ambient sunlight and screen glare, these are virtually unreadable.
- **Low Contrast Elements:** Extensive reliance on `text-slate-400`, `text-slate-500`, and muted borders (`border-slate-100`) creates poor accessibility (fails WCAG AA 4.5:1 contrast standards for small text).
- **Inconsistent Palette & Hierarchy:** The UI alternates arbitrarily between Emerald (`emerald-700`), Slate (`slate-800`), Green, Amber, Blue, and Purple without a unified hierarchy.
- **Cramped Forecast Grid:** The 24-hour forecast renders up to 8 intervals across an 8-column grid (`lg:grid-cols-8`) on desktop and an awkward 2-column wrapping grid on mobile, compressing text and truncating condition labels.
- **Excessive Technical Clutter:** Internal engineering terms such as `"Deterministic FAO-56"`, `"Open-Meteo + IMD"`, `"Source Document: Climatological Normals 1981-2010"`, `"Verified by: Agricultural Met Staff"` are exposed directly to farmers.

### 2.2 Navigation & Routing
- **No Client-Side Router:** Navigation is handled via a single `view` string in `App.tsx` (`'home' | 'dashboard' | 'wizard'`).
- **No Back Button Support:** Clicking the browser back button or mobile Android back gesture exits the application completely rather than returning to the previous view.
- **No Mobile Navigation Bar:** On mobile devices, there is no bottom tab bar or sticky drawer. Farmers must endlessly scroll through a single monolithic dashboard page.
- **Hidden Flows in Modals:** Farm editing, subsequent crop registration, stage updates, and onboarding are all implemented as floating modal dialogs on top of blurred overlays. On mobile screens, modal content exceeds the viewport and creates awkward nested scrolling.

### 2.3 Dashboard Deficiencies (Evaluation Against 7 Core Questions)
1. *Which farm am I viewing?*
   - **Deficiency:** Selected farm is chosen via a tiny horizontal pill bar above the weather card, while the farm cards with detailed infrastructure are rendered at the bottom of the page. Clicking "Select Farm" at the bottom causes a jarring jump back to the top weather widget with zero visual continuity.
2. *What crop am I growing?*
   - **Deficiency:** The active crop is displayed in two separate, disconnected places: as a secondary green sub-banner inside the Weather Card, and inside a card at the bottom. If a farm has no crop, the weather card simply omits the crop banner without explaining that an active crop is required for agronomic calibration.
3. *What crop stage is it in?*
   - **Deficiency:** The stage is displayed as an uppercase programmatic enum code (e.g., `FLOWERING`, `GRAIN_FILLING`) without indicating the sowing date duration, total expected days, or what percentage of the crop lifecycle has elapsed.
4. *What is the current weather?*
   - **Deficiency:** Current weather displays raw meteorological values (wind speed in km/h, pressure, humidity percentage) without translating them into practical agricultural impact (e.g., "Good window for spraying", "High evaporation risk — irrigate in early morning").
5. *Is anything important requiring attention? (Alerts)*
   - **Deficiency:** There is no dedicated Alert / Attention Feed. The only warning is an amber banner if DPDP consent is withdrawn. Stale weather or unmapped coordinates do not surface as actionable notifications.
6. *What can I do next? (Quick Actions)*
   - **Deficiency:** Action buttons (`+ Add Crop`, `Update Stage`, `Edit Farm`, `Export Data`) are scattered across different cards and buried inside modals. There is no unified quick-action speed dial or toolbar.
7. *Where can I access important farm information?*
   - **Deficiency:** Farm infrastructure parameters (water source, irrigation method, pump discharge rate, soil texture) are packed into a tiny 4-cell table with grayed-out labels, making them look like static metadata rather than vital farm parameters.

### 2.4 Farm Workflow Disconnect
- The logical agricultural mental model follows:
  $$\text{Farm Parcel} \longrightarrow \text{Active Crop} \longrightarrow \text{Growth Stage} \longrightarrow \text{Local Weather} \longrightarrow \text{Daily Farm Decision}$$
- The current UI reverses this:
  $$\text{Top Weather Widget} \longrightarrow \text{Bottom Farm Cards} \longrightarrow \text{Modal Stage Dropdown} \longrightarrow \text{Separate Consent Panel}$$
- Updating a crop stage requires 4 clicks: Scroll to bottom $\to$ Click "Update Stage" $\to$ Select dropdown in modal $\to$ Click Save $\to$ Modal dismisses $\to$ Scroll back to top to see if weather changed.

### 2.5 Empty, Loading, and Error States
- **StatusBadge Flaw:** Hardcodes `fetch('http://localhost:8000/api/v1/health')` directly in `StatusBadge.tsx`, completely bypassing `API_BASE` in `services/api.ts`. On any mobile device or non-localhost deployment, this fails and renders a red connection warning. Furthermore, displaying technical API health to farmers is poor UX.
- **Empty Farm State:** When a farmer has no farms, `App.tsx` forces `view = 'wizard'`. If the farmer cancels, it drops them onto a barren dashboard with a dashed box saying "No farm parcels registered yet."
- **Raw Technical Errors:** In several catch blocks, `err.message` is rendered verbatim (e.g., `"Request failed with status 422"` or `"Geocoding provider unavailable"`), giving the farmer zero actionable guidance.

### 2.6 Localization & Bilingual Architecture
- `FarmSetupWizard.tsx` lines 446–450, 466–471, 483–487, 500–505 hardcode combined English/Kannada strings in `<option>` values (e.g. `Red Soil (ಕೆಂಪು ಮಣ್ಣು)`), bypassing the localization dictionary `t()` helper.
- `Home.tsx` contains hardcoded English strings: `"Milestone 2 — Farmer Onboarding & Farm Setup"` and `"Bilingual (EN / ಕನ್ನಡ) • Privacy-Preserving DPDP Consent"`.
- `Dashboard.tsx` contains hardcoded English text: `"Loading farm cockpit..."`, `"Permanent Data Deletion"`, `"Purges account, farms, crops, and consent records permanently."`.

---

## 3. Product Positioning & Farmer UX Goals

### 3.1 Positioning Shift
| Current Reality (Internal CRUD Prototype) | Target Positioning (Trusted Agricultural Platform) |
|---|---|
| Admin table feel with gray slate borders | Warm, organic, modern agri-tech aesthetic with high-contrast emerald and earth tones |
| Tiny 10px–11px text unreadable in sunlight | Minimum 14px body text, 18px–24px key figures, high-contrast WCAG AAA compliance |
| Disjointed weather widget above separate farm cards | Unified "Farm Focus" cockpit centering on one farm with seamless parcel switching |
| Uppercase enum badges (`FLOWERING`) | Visual crop timeline showing days since sowing, active stage, and lifecycle progress |
| Technical provenance disclaimers | Transparent, trustworthy data freshness indicators with plain-language explanations |
| Modal popups for every single action | In-context sheet drawers and dedicated mobile-friendly input panels |
| Developer health status on home page | Immediate value proposition: today's farm weather, crop stage care, and field tasks |

### 3.2 Farmer Persona & Context Constraints
- **Primary Device:** Budget to mid-range Android smartphones (360px to 412px viewport width).
- **Usage Environment:** Outdoor farm fields with direct sunlight, high glare, dusty screens, and single-handed thumb operation.
- **Language Preference:** Kannada (KN) as primary for rural Karnataka farmers, English (EN) for progressive/commercial growers and agri-officers.
- **Cognitive Load:** High mental load during farming activities. UI must deliver instant answers in less than 3 seconds without requiring cognitive decoding of weather charts or engineering terminology.

---

## 4. Proposed Information Architecture

### 4.1 Navigation Structure & Item Classification
The proposed architecture introduces a persistent mobile bottom navigation bar (and desktop top-app-bar) structured around the farmer's mental model:

```mermaid
flowchart TD
    Shell["AgriConnect Application Shell (App.tsx)"]
    Shell --> TopNav["Top App Bar (Farm Switcher + Language + Profile)"]
    Shell --> MainContent["Active View Content"]
    Shell --> BottomNav["Mobile Bottom Nav / Desktop Nav Tabs"]

    BottomNav --> Tab1["1. Dashboard / ನನ್ನ ಹೊಲ (Implemented)"]
    BottomNav --> Tab2["2. Weather & Forecast / ಹವಾಮಾನ (Implemented)"]
    BottomNav --> Tab3["3. Farm Parcels / ಹೊಲಗಳು (Implemented)"]
    BottomNav --> Tab4["4. Advisory & Irrigation / ಸಲಹೆ (Partially Implemented - M4)"]
    BottomNav --> Tab5["5. Mandi & Market / ಮಾರುಕಟ್ಟೆ (Planned/Future - M5)"]
```

### 4.2 Feature Status Matrix

| Navigation Item / Screen | Kannada Label | Current Implementation Status | Data Source / Underlying Backend Support |
|---|---|---|---|
| **Dashboard (Overview)** | ನನ್ನ ಹೊಲ (ಮುಖಪುಟ) | **Currently Implemented** | Combines `/farms`, `/crops`, `/weather`, and `/auth/me` into a cohesive daily summary. |
| **Weather & Forecast** | ಹವಾಮಾನ ಮತ್ತು ಮುನ್ಸೂಚನೆ | **Currently Implemented** | Full 4-tier Open-Meteo & IMD climatology engine (`/farms/{id}/weather`). |
| **Farm Parcels & Infrastructure** | ನನ್ನ ಹೊಲಗಳು ಮತ್ತು ಬೆಳೆಗಳು | **Currently Implemented** | Farm CRUD, soil, irrigation, pump discharge rate, geocoding search (`/farms`, `/geo`). |
| **Crop Lifecycle & Stages** | ಬೆಳೆ ಹಂತ ಮತ್ತು ಚಕ್ರ | **Currently Implemented** | Crop catalog, stage progression, sowing date, crop deactivation (`/crops/catalog`, `/farms/{id}/crops`). |
| **Irrigation Advisory** | ನೀರಾವರಿ ಸಲಹೆ (FAO-56) | **Partially Implemented** | Farm infrastructure and weather ready; deterministic FAO-56 balance is Milestone 4. Clearly marked as *"Milestone 4 In-Progress"*. |
| **Crop Disease Diagnosis** | ಬೆಳೆ ರೋಗ ಪತ್ತೆ (ICAR) | **Planned / Future** | Image consent toggle is implemented; vision AI is Milestone 5. Clearly marked as *"Coming Soon in Milestone 5"*. |
| **Mandi Market Intelligence** | ಮಾರುಕಟ್ಟೆ ದರಗಳು (APMC) | **Planned / Future** | Agmarknet price feed integration is Milestone 6. Placeholder card with informative regional market scope. |
| **Settings, Privacy & DPDP** | ಗೌಪ್ಯತೆ ಮತ್ತು ಸೆಟ್ಟಿಂಗ್ಸ್ | **Currently Implemented** | DPDP consent toggle, image consent, data export JSON, permanent account purge (`/auth/consent`, `/privacy`). |

---

## 5. Proposed Dashboard Structure

The redesigned Dashboard operates on the **"One Farm Focus"** paradigm: the entire dashboard dynamically reflects the currently selected farm parcel, with a prominent farm selector at the top.

```mermaid
flowchart TD
    subgraph DashboardStructure["Proposed Farmer Dashboard Layout"]
        A["1. Header & Farm Selector (Sticky Hero)"]
        B["2. Attention & Agromet Alerts Banner (If Any)"]
        C["3. Active Crop & Growth Stage Card (Visual Timeline)"]
        D["4. Today's Weather & Field Operating Conditions"]
        E["5. Quick Action Hub (Touch-First Buttons)"]
        F["6. 24-Hour & 7-Day Agricultural Forecast"]
        G["7. Farm Infrastructure & Soil Summary"]
        H["8. Secondary / Dormant Actions (Collapsible Settings)"]
    end
    A --> B --> C --> D --> E --> F --> G --> H
```

### 5.1 Detailed Section Specifications

#### Section 1: Sticky Header & Farm Selector
- **Purpose:** Instantly answer *"Which farm am I viewing?"* and allow 1-tap switching.
- **Elements:**
  - Farmer greeting: `"ನಮಸ್ಕಾರ, {Farmer Name}"` / `"Welcome, {Farmer Name}"`.
  - Active Farm Dropdown / Horizontal Pill Selector: Farm Name, Village/Taluk name (from geocoding), Area in Acres.
  - `+ Add Parcel` quick trigger.
- **Data Source:** `GET /farms` + `GET /auth/me`.
- **Empty State:** If 0 farms, render a welcoming "Welcome to AgriConnect! Let's set up your first farm parcel in 2 minutes" card with a large green button.

#### Section 2: Attention & Agromet Alerts Banner
- **Purpose:** Instantly answer *"Is anything urgent requiring my attention today?"*.
- **Alert Types (Priority Order):**
  1. *Consent Warning:* If DPDP consent is withdrawn $\to$ high-contrast amber banner with 1-click re-enable button.
  2. *Location Missing:* If farm has 0,0 or placeholder coordinates $\to$ "Set farm location to unlock weather".
  3. *No Crop Registered:* If parcel has no active crop $\to$ "Register what you're cultivating to receive stage-specific advisories".
  4. *Stale Weather Notice:* If weather provenance is `stale_cache` ($>3\text{h}$) $\to$ non-blocking notice with last updated time.
  5. *Rain Alert:* If precipitation probability in next 24h is $>60\%$ $\to$ "Rain expected today (XX mm). Hold irrigation and pesticide sprays."
- **Data Source:** Computed client-side from `weather.provenance`, `weather.forecast`, `farmer.dpdp_consent`, and `farm.crops`.

#### Section 3: Active Crop & Growth Stage Card
- **Purpose:** Instantly answer *"What crop am I growing and what stage is it in?"*.
- **Elements:**
  - Crop Icon + Localized Name (e.g. ರಾಗಿ / Finger Millet).
  - Sowing Date with Days Elapsed (e.g., "Sown 42 days ago • Oct 8, 2026").
  - Visual Stepper / Progress Bar: Visual nodes showing all catalog stages (e.g. Sowing $\to$ Vegetative $\to$ Flowering $\to$ Grain Filling $\to$ Maturity), highlighting the current active stage.
  - Quick button: `"ಹಂತ ಬದಲಾಯಿಸಿ"` / `"Update Stage"` (opens bottom sheet with catalog stages).
- **Empty State:** Clean card with sprout icon: `"No active crop registered on this parcel. Click to register your crop."` + Green button `+ Register Crop`.

#### Section 4: Today's Weather & Field Operating Conditions
- **Purpose:** Instantly answer *"What is the weather right now and can I work in the field?"*.
- **Elements:**
  - Current Temperature (large 32px high-contrast number, e.g. `28.5°C`).
  - Condition Icon + Localized WMO description (e.g. ⛅ ಭಾಗಶಃ ಮೋಡ ಕವಿದಿದೆ / Partly Cloudy).
  - Provenance Pill: `Live` (emerald), `Cached` (sky), `Historical Normals` (purple), `Unavailable` (rose).
  - 4 Key Farmer Indicators:
    1. Rain Today / Precipitation (mm)
    2. Relative Humidity (%)
    3. Wind Speed (km/h) with Spraying Feasibility Indicator ($<15\text{ km/h}$: Good for spraying; $>20\text{ km/h}$: High spray drift risk)
    4. Rain Probability (%)
- **Data Source:** `weather.current` & `weather.provenance` from `GET /farms/{id}/weather`.

#### Section 5: Quick Action Hub
- **Purpose:** Instantly answer *"What can I do next?"* with zero friction.
- **Buttons (Touch-Optimized Grid, min 48px height):**
  1. `🌱 Update Crop Stage` (Opens stage switcher sheet)
  2. `📍 Edit Parcel Location` (Opens GPS/Village locator)
  3. `🌾 New Crop Cycle` (Add subsequent crop after harvest)
  4. `⚙️ Farm Details` (View soil, water, pump rate)

#### Section 6: Agricultural Forecast (Next 24h & 7 Days)
- **Purpose:** Plan irrigation, weeding, harvesting, and fertilizer application over the next week.
- **Elements:**
  - *Next 24h (3-hour intervals):* Horizontal scrolling cards with time, temperature, condition icon, rainfall amount, and rain probability bar.
  - *7-Day Outlook:* Clean vertical list or tabbed cards showing Day, Date, Min/Max Temp, Rain (mm), and Rain Chance.
  - *Historical IMD Normals:* Rendered cleanly as an informative comparison card when Tier 4 normals are active.

#### Section 7: Farm Infrastructure & Soil Summary
- **Purpose:** Quick reference for parcel characteristics.
- **Elements:** Soil type, water source & availability, irrigation method, pump discharge rate with provenance badge (`MEASURED` / `ESTIMATED`).
- **Data Source:** `farm` record.

#### Section 8: Privacy & Data Governance (De-cluttered)
- **Purpose:** Ensure 100% DPDP compliance without cluttering daily farm operations.
- **Implementation:** Moved into a clean dedicated "Settings & Privacy" drawer/sub-view rather than sprawling at the bottom of the main dashboard.

---

## 6. Page-by-Page Redesign Plan

### 6.1 Landing Page (`Home.tsx`)
- **Changes:**
  - **Remove:** Remove the developer-centric `StatusBadge` polling `localhost:8000`.
  - **Remove:** Remove the technical badge `"Milestone 2 — Farmer Onboarding & Farm Setup"` and technical acronyms (`FAO-56`, `ICAR SOPs`).
  - **Redesign Hero:** High-impact, warm farmer hero: `"Smart Farming Decisions for Your Land / ನಿಮ್ಮ ಹೊಲಕ್ಕೆ ವೈಜ್ಞಾನಿಕ ಕೃಷಿ ಸಲಹೆ"`.
  - **Visual Benefits:** 4 farmer-friendly cards:
    1. *Weather & Rain Forecast:* Know exactly when rain is coming before spraying or irrigating.
    2. *Scientific Water Management:* Save pump electricity and water tailored to your soil.
    3. *Crop Stage Tracking:* Personalized guidance from sowing to harvest.
    4. *Privacy First:* Your farm data belongs to you under DPDP rules.
  - **Prominent Primary CTA:** Large, thumb-friendly green button `"Get Started / ಪ್ರಾರಂಭಿಸಿ"` opening the login flow.

### 6.2 Authentication Dialog (`AuthModal.tsx`)
- **Changes:**
  - Transform from floating desktop modal into a smooth bottom sheet on mobile devices.
  - Add Indian flag icon `+91` prefix before the 10-digit phone input.
  - Large numeric keypad optimization (`inputMode="numeric"`).
  - Clear, plain-language consent summary with a collapsible "Read Full DPDP Policy" toggle.
  - Development OTP helper chip: tap once to auto-fill `123456`.
  - Full touch targets ($48\text{px}$ height for buttons and inputs).

### 6.3 Farm Onboarding & Setup Wizard (`FarmSetupWizard.tsx`)
- **Changes:**
  - Replace the desktop modal with a full-screen, step-by-step focused wizard with a top progress bar ($50\% \to 100\%$).
  - **Step 1: Farm Parcel & Location:**
    - Single unified location finder: A large button `"📍 Use My Current Location (GPS)"` alongside a clean village/taluk search box.
    - Verified location pill: Displays `"ಚಿಂತಾಮಣಿ, ಕೋಲಾರ, ಕರ್ನಾಟಕ (Chintamani, Kolar)"` once resolved.
    - Soil Texture: Visual cards with representative color indicators (Red Soil, Black Cotton Soil, Sandy Loam, Clay) rather than a plain dropdown.
    - Water & Irrigation: Interactive toggle tiles (Borewell, Canal, Rainfed) that automatically handle rainfed/pump logic.
  - **Step 2: Crop Cultivation:**
    - Visual crop selector with crop cards (e.g., Ragi, Tomato, Maize, Groundnut) displaying bilingual names and typical duration.
    - Calendar date picker with "Today" / "Yesterday" quick chips for sowing date.
    - Stage picker with descriptive stage labels and visual icons.
  - **Localization Clean-Up:** Completely remove hardcoded mixed strings (`Red Soil (ಕೆಂಪು ಮಣ್ಣು)`) and replace with localized keys.

### 6.4 Farm Dashboard (`Dashboard.tsx`)
- **Changes:**
  - Refactor from an 816-line monolith into composable, clean sub-components:
    - `FarmHeader`: Farm switcher and farmer greeting.
    - `AlertFeed`: Actionable weather, consent, and crop notifications.
    - `ActiveCropTimeline`: Visual crop progress bar and stage updater.
    - `WeatherCockpit`: Current conditions and 24h/7d forecast.
    - `FarmInfraCard`: Soil, water, and pump specs.
    - `SettingsDrawer`: Collapsible sheet for DPDP consent, data export, and account deletion.
  - Modals replaced with mobile-friendly slide-over drawers or bottom sheets.

---

## 7. Component & Design System Plan

A lightweight design system utilizing the existing Tailwind CSS and Lucide-React stack without adding heavy external UI libraries.

### 7.1 Typography Scale
Designed for outdoor legibility and Kannada font rendering:

| Token | Class | Size / Line Height | Primary Usage |
|---|---|---|---|
| **Display** | `text-2xl sm:text-3xl font-extrabold` | 24px / 32px (sm: 30px / 36px) | Hero titles, temperature figures |
| **Heading 1** | `text-xl sm:text-2xl font-bold` | 20px / 28px | Page titles, farm names |
| **Heading 2** | `text-lg sm:text-xl font-bold` | 18px / 26px | Section headers (Weather, Crop, Alerts) |
| **Heading 3** | `text-base font-semibold` | 16px / 24px | Card titles, metric labels |
| **Body Large** | `text-base font-medium` | 16px / 24px | Primary text, button labels |
| **Body Standard** | `text-sm font-normal` | 14px / 20px | Descriptions, secondary values |
| **Caption / Badge** | `text-xs font-semibold` | 12px / 16px | Badges, timestamps, small tags (minimum size allowed) |

*Rule:* Zero usage of `text-[9px]`, `text-[10px]`, or `text-[11px]`. All text must be $\ge 12\text{px}$, with body text at $14\text{px}–16\text{px}$.

### 7.2 Color Palette (Agri-First Theme)
Extending the existing `agri` palette in `tailwind.config.js`:

```javascript
colors: {
  agri: {
    50: '#f0fdf4',   // Background tint
    100: '#dcfce7',  // Light accents, success badges
    200: '#bbf7d0',  // Borders, dividers
    500: '#22c55e',  // Active indicators
    600: '#16a34a',  // Primary brand green
    700: '#15803d',  // Primary buttons, high-contrast text
    800: '#166534',  // Headers, dark text on light green
    900: '#14532d',  // Dark hero background
    950: '#052e16',  // Deep forest green
  },
  earth: {
    50: '#fdf8f4',   // Soil warm background
    100: '#f7eee4',  // Soil card tint
    600: '#b45309',  // Soil accent
    800: '#78350f',  // Soil headers
  },
  sky: { ... },      // Weather and water accents
  amber: { ... },    // Stale cache and warning alerts
  rose: { ... },     // Critical alerts and errors
}
```

### 7.3 Core Reusable Components

```mermaid
graph TD
    subgraph DesignSystem["Lightweight Design System Components"]
        Button["AgriButton (Primary, Secondary, Outline, Danger)"]
        Card["AgriCard (Elevated, Bordered, Interactive)"]
        Badge["AgriBadge (Live, Cached, Normals, Stage, Status)"]
        Input["AgriInput (Text, Number, Date, Select with Label)"]
        Drawer["AgriBottomSheet (Mobile Slide-Over / Desktop Dialog)"]
        Timeline["CropStageTimeline (Interactive Stage Progress)"]
        WeatherMetric["WeatherMetricTile (Icon, Value, Unit, Context)"]
    end
```

1. **`AgriButton`**:
   - Minimum tap target $48\text{px}$ height on mobile (`min-h-[48px]`).
   - Active state feedback (`active:scale-[0.98] transition-transform`).
   - Distinct variants: `primary` (emerald solid), `secondary` (emerald light), `outline` (slate border), `danger` (rose soft).
2. **`AgriCard`**:
   - Crisp border (`border border-slate-200/80`), subtle shadow (`shadow-sm hover:shadow`), rounded corners (`rounded-2xl`).
   - Generous internal padding (`p-4 sm:p-6`).
3. **`CropStageTimeline`**:
   - Horizontal step bar for desktop; vertical or scrollable step bar for mobile.
   - Completed stages marked with checkmarks; active stage highlighted with glowing emerald badge; upcoming stages dimmed.
4. **`WeatherMetricTile`**:
   - Card containing Lucide weather icon, large bold metric value, unit, and localized agricultural interpretation tag.

---

## 8. Responsive Strategy (Mobile-First)

### 8.1 Viewport Breakpoints
- **Mobile (`< 640px` - `sm`):** Single-column vertical flow. Sticky top farm switcher. Floating or sticky bottom navigation bar. Slide-up bottom sheets for all actions. Touch targets $\ge 48\text{px}$.
- **Tablet (`640px` to `1024px` - `md`):** Two-column card grid. 4-column weather forecast intervals.
- **Desktop (`> 1024px` - `lg`):** Two-column layout with left sticky "Farm & Crop Overview" column and right "Weather & Forecasting" column. Top navigation bar.

### 8.2 Touch Ergonomics for Field Use
- Primary action buttons placed in the **"Thumb Zone"** (bottom third of mobile screen).
- Number inputs configured with `inputMode="decimal"` or `inputMode="numeric"` to trigger native numeric keypads automatically.
- Date picker supplemented with 1-tap quick buttons: `"ಇಂದು (Today)"`, `"ನಿನ್ನೆ (Yesterday)"`, `"1 ವಾರದ ಹಿಂದೆ (1 Week Ago)"`.

---

## 9. Localization Plan

### 9.1 Architecture Preservation
- Maintain the existing zero-dependency JSON dictionary structure:
  - `frontend/src/locales/en.json`
  - `frontend/src/locales/kn.json`
- Preserve existing key parity (all keys present in both files).
- Keep `currentLang` toggle in top navigation with instant reactivity.

### 9.2 Audit of Missing Keys & Hardcoded Strings
The following 32 new localization keys must be added to both `en.json` and `kn.json` to eliminate all hardcoded text:

| Key | Proposed English (`en.json`) | Proposed Kannada (`kn.json`) |
|---|---|---|
| `nav_dashboard` | "My Farm" | "ನನ್ನ ಹೊಲ" |
| `nav_weather` | "Weather" | "ಹವಾಮಾನ" |
| `nav_farms` | "All Parcels" | "ಹೊಲಗಳು" |
| `nav_advisory` | "Advisory (M4)" | "ಸಲಹೆ (ಮೈಲಿಗಲ್ಲು 4)" |
| `nav_settings` | "Settings" | "ಸೆಟ್ಟಿಂಗ್ಸ್" |
| `soil_red` | "Red Soil" | "ಕೆಂಪು ಮಣ್ಣು" |
| `soil_black` | "Black Soil" | "ಕಪ್ಪು ಮಣ್ಣು" |
| `soil_clay` | "Clay Soil" | "ಜೇಡಿ ಮಣ್ಣು" |
| `soil_sandy_loam` | "Sandy Loam" | "ಮರಳು ಮಿಶ್ರಿತ ಗೋಡು" |
| `soil_alluvial` | "Alluvial Soil" | "ಮೆಕ್ಕಲು ಮಣ್ಣು" |
| `soil_loam` | "Loam Soil" | "ಗೋಡು ಮಣ್ಣು" |
| `water_borewell` | "Borewell" | "ಕೊಳವೆಬಾವಿ" |
| `water_canal` | "Canal" | "ಕಾಲುವೆ" |
| `water_rainfed` | "Rainfed" | "ಮಳೆ ಆಶ್ರಿತ" |
| `water_pond` | "Farm Pond" | "ಕೃಷಿ ಹೊಂಡ" |
| `water_open_well` | "Open Well / River" | "ಬಾವಿ / ನದಿ" |
| `water_abundant` | "Abundant" | "ಧಾರಾಳ ನೀರು" |
| `water_adequate` | "Adequate" | "ಸಾಕಷ್ಟು ನೀರು" |
| `water_limited` | "Limited" | "ಮಿತ ನೀರು" |
| `water_scarce` | "Scarce" | "ವಿರಳ ನೀರು" |
| `irr_drip` | "Drip Irrigation" | "ಹನಿ ನೀರಾವರಿ" |
| `irr_sprinkler` | "Sprinkler Irrigation" | "ತುಂತುರು ನೀರಾವರಿ" |
| `irr_flood` | "Flood Irrigation" | "ಕಾಲುವೆ ಹರಿವು" |
| `irr_furrow` | "Furrow Irrigation" | "ಸಾಲು ನೀರಾವರಿ" |
| `irr_none` | "None (Rainfed)" | "ಯಾವುದೂ ಇಲ್ಲ (ಮಳೆ ಆಶ್ರಿತ)" |
| `crop_sown_days_ago` | "Sown {days} days ago" | "{days} ದಿನಗಳ ಹಿಂದೆ ಬಿತ್ತನೆ ಮಾಡಲಾಗಿದೆ" |
| `crop_stage_progress` | "Stage Progress" | "ಬೆಳೆ ಹಂತದ ಪ್ರಗತಿ" |
| `spray_window_good` | "Favorable for spraying (Low wind)" | "ಔಷಧ ಸಿಂಪಡಣೆಗೆ ಸೂಕ್ತ (ಕಡಿಮೆ ಗಾಳಿ)" |
| `spray_window_poor` | "Avoid spraying (High wind/drift)" | "ಔಷಧ ಸಿಂಪಡಣೆ ಬೇಡ (ಹೆಚ್ಚು ಗಾಳಿ)" |
| `quick_actions_title` | "Quick Field Actions" | "ತ್ವರಿತ ಕೃಷಿ ಕಾರ್ಯಗಳು" |
| `farm_selector_title` | "Active Farm Parcel" | "ಪ್ರಸ್ತುತ ಹೊಲದ ವಿವರ" |
| `alert_consent_withdrawn` | "Advisory suspended: Data consent is inactive." | "ಸಲಹೆಗಳನ್ನು ಸ್ಥಗಿತಗೊಳಿಸಲಾಗಿದೆ: ಒಪ್ಪಿಗೆ ನಿಷ್ಕ್ರಿಯವಾಗಿದೆ." |

---

## 10. Reuse Before Replacement Strategy

To prevent code bloat, regressions, or unnecessary rewrites:

### 10.1 Components Retained As-Is
- `frontend/src/services/api.ts`: 100% retained. The API contract is clean, robust, and correctly typed.
- `frontend/src/types/weather.ts` & `frontend/src/types/geo.ts`: 100% retained.
- `frontend/src/components/GpsButton.tsx`: Retained and wrapped into the unified location picker.

### 10.2 Components to Refactor
- `frontend/src/components/WeatherCard.tsx`: Refactor layout to improve outdoor legibility (larger fonts, cleaner 24h forecast carousel/scroll, simplified provenance explanation).
- `frontend/src/components/Navbar.tsx`: Refactor to support mobile responsive drawer and top farm switcher.
- `frontend/src/pages/AuthModal.tsx`: Refactor into a mobile bottom sheet with numeric keypad optimizations.
- `frontend/src/pages/FarmSetupWizard.tsx`: Refactor from modal into full-screen 2-step focused flow; eliminate hardcoded strings.

### 10.3 Components to Redesign / Split
- `frontend/src/pages/Dashboard.tsx`: Split monolithic 816-line file into:
  - `FarmHeader.tsx` (Farm selector + quick stats)
  - `CropTimeline.tsx` (Visual crop progress)
  - `WeatherSection.tsx` (Refactored WeatherCard integration)
  - `FarmInfraCard.tsx` (Soil & irrigation summary)
  - `SettingsDrawer.tsx` (Privacy, consent, export, account deletion)

### 10.4 Components to Deprecate / Remove
- `frontend/src/components/StatusBadge.tsx`: **Remove from farmer views**. It polls `localhost:8000` with hardcoded URL and exposes internal engineering milestones. Internal system health belongs in developer consoles or test suites, not on a farmer's homepage.

---

## 11. Backend & API Dependencies

The proposed frontend redesign requires **ZERO** backend code modifications:
- All required farm parcel, crop cycle, weather, geocoding, and consent endpoints already exist in FastAPI.
- All response schemas (Pydantic v2) and status codes (200, 201, 400, 403, 404, 503) are preserved.
- Local storage token management (`agriconnect_token`) remains identical.
- Zero new backend dependencies (no Redis, no Celery, no new database tables).

---

## 12. Implementation Phases

```mermaid
gantt
    title Frontend UX Redesign Implementation Order
    dateFormat  X
    axisFormat Phase %s
    section Phase 1: Foundation
    Design System & Tailwind tokens       :p1_1, 0, 1
    Localization additions (32 keys)      :p1_2, 0, 1
    section Phase 2: Navigation & Shell
    App.tsx shell & Mobile Bottom Nav     :p2_1, 1, 2
    Navbar refactor & Top Farm Selector   :p2_2, 1, 2
    section Phase 3: Dashboard Redesign
    Dashboard decomposition               :p3_1, 2, 3
    CropStageTimeline & WeatherCard polish:p3_2, 2, 3
    Alert feed & Quick Action hub         :p3_3, 2, 3
    section Phase 4: Onboarding & Dialogs
    FarmSetupWizard 2-step flow           :p4_1, 3, 4
    AuthModal mobile bottom sheet         :p4_2, 3, 4
    SettingsDrawer for DPDP & Privacy     :p4_3, 3, 4
    section Phase 5: Verification & Audit
    TypeScript strict compilation         :p5_1, 4, 5
    Responsive & Mobile audit             :p5_2, 4, 5
    Bilingual key parity verification     :p5_3, 4, 5
```

### Detailed Phase Breakdown:
1. **Phase 1 — Design System & Localization Foundation:**
   - Update `tailwind.config.js` with typography and high-contrast color tokens.
   - Add the 32 missing localization keys to `en.json` and `kn.json` ensuring 100% key parity (188 keys each).
   - Create lightweight primitive UI components (`AgriButton`, `AgriCard`, `AgriBadge`).
2. **Phase 2 — Navigation Shell & Header Architecture:**
   - Update `App.tsx` and create `BottomNav.tsx` for mobile and desktop tab navigation.
   - Create persistent top `FarmSwitcher` allowing seamless parcel context switching.
   - Deprecate `StatusBadge.tsx` from user landing page.
3. **Phase 3 — Dashboard Cockpit Decomposition & Visual Polish:**
   - Decompose `Dashboard.tsx` into modular components (`FarmHeader`, `CropTimeline`, `WeatherSection`, `FarmInfraCard`, `QuickActions`).
   - Implement visual `CropStageTimeline` with days elapsed and stage progression.
   - Refactor `WeatherCard.tsx` with high-contrast typography ($\ge 14\text{px}$) and touch-friendly horizontal forecast scroll.
4. **Phase 4 — Onboarding Wizard & Input Dialogs:**
   - Refactor `FarmSetupWizard.tsx` into a full-screen 2-step experience with progress bar.
   - Clean up soil and irrigation option values to use pure localization keys.
   - Refactor `AuthModal.tsx` into a responsive mobile bottom sheet with numeric keypad support.
   - Move consent, export, and account deletion into `SettingsDrawer.tsx`.
5. **Phase 5 — Full Regression Testing & Verification:**
   - Run TypeScript typecheck (`tsc -b`).
   - Run Vite production build (`npm run build`).
   - Verify English/Kannada key parity and absence of duplicate keys.
   - Execute backend E2E verification suite (`python verify_m3_e2e.py`) to confirm zero API regressions.

---

## 13. Testing & Acceptance Criteria

1. **Typographic & Readability Verification:**
   - All body text is $\ge 14\text{px}$; all caption text is $\ge 12\text{px}$. Zero occurrences of `text-[9px]`, `text-[10px]`, or `text-[11px]`.
   - Contrast ratio of all text against backgrounds meets WCAG AA ($>4.5:1$).
2. **Mobile Touch Ergonomics:**
   - All primary buttons and form inputs have a minimum tap target height of $48\text{px}$.
   - Number inputs trigger numeric keypad on iOS and Android devices (`inputMode="numeric"`).
3. **Dashboard 7-Question Validation:**
   - Farmer can determine active farm, active crop, growth stage, current weather, and next actions within 3 seconds of page load.
4. **Bilingual Parity:**
   - Exactly identical key count in `en.json` and `kn.json`. Zero missing keys and zero duplicate keys.
   - Zero hardcoded English or Kannada strings in components.
5. **State Handling Integrity:**
   - Clean empty states when farmer has 0 farms, when a farm has 0 active crops, or when weather is in Tier 3/4 fallback.
   - Non-blocking error messages with clear farmer guidance rather than raw HTTP error codes.
6. **Backend Contract Preservation:**
   - Zero changes to backend FastAPI code.
   - 80/80 backend tests continue to pass cleanly.
   - 25/25 E2E scenarios continue to pass cleanly.

---

## 14. Explicitly Deferred Features

To maintain strict scope control and avoid feature creep, the following capabilities are explicitly deferred to their respective planned milestones:

1. **Deterministic FAO-56 Irrigation Water Balance (Milestone 4):**
   - The UI will display a placeholder banner: *"Scientific irrigation advisory engine (FAO-56) will activate in Milestone 4."* No simulated or fake irrigation schedules will be displayed.
2. **Computer Vision Disease Detection (Milestone 5):**
   - The UI will retain the image training consent checkbox, but camera capture and pest diagnosis will not be rendered until Milestone 5.
3. **Mandi Market Feeds (Milestone 6):**
   - APMC Agmarknet prices, mandi distance calculations, and trade-off calculators are deferred to Milestone 6.
4. **Offline PWA / Service Worker Caching:**
   - In-memory and browser caching are supported; offline background sync and full service-worker caching are deferred until core advisory milestones stabilize.
5. **Heavy UI Component Libraries:**
   - No addition of external heavy component libraries (e.g. Material UI, Ant Design, Chakra UI). The app remains 100% lightweight React + Tailwind.
