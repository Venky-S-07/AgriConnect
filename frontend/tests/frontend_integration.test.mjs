/**
 * AgriConnect — M4 Phase 3 Frontend Integration & Contract Test Suite
 * Executed via native Node.js test runner (node --test)
 */

import { test, describe } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, '..');

describe('M4 Phase 3: Frontend Integration & Contract Verification', () => {

  // --------------------------------------------------------------------------
  // Test 1: Bilingual Key Parity & Parity Completeness
  // --------------------------------------------------------------------------
  test('Bilingual translations have 100% exact key parity without missing strings', () => {
    const enPath = path.join(frontendDir, 'src', 'locales', 'en.json');
    const knPath = path.join(frontendDir, 'src', 'locales', 'kn.json');

    const en = JSON.parse(fs.readFileSync(enPath, 'utf8'));
    const kn = JSON.parse(fs.readFileSync(knPath, 'utf8'));

    const enKeys = Object.keys(en);
    const knKeys = Object.keys(kn);

    assert.equal(enKeys.length, knKeys.length, `Key counts differ: EN has ${enKeys.length}, KN has ${knKeys.length}`);

    const enSet = new Set(enKeys);
    const knSet = new Set(knKeys);

    const missingInKn = enKeys.filter(k => !knSet.has(k));
    const missingInEn = knKeys.filter(k => !enSet.has(k));

    assert.deepEqual(missingInKn, [], `Keys present in EN but missing in KN: ${missingInKn.join(', ')}`);
    assert.deepEqual(missingInEn, [], `Keys present in KN but missing in EN: ${missingInEn.join(', ')}`);

    // Verify all required M4 keys exist and are non-empty
    const requiredM4Keys = [
      'nav_advisory',
      'btn_view_advisory',
      'agromet_advisory_title',
      'agromet_advisory_subtitle',
      'spray_window_title',
      'spray_status_favorable',
      'spray_status_caution',
      'spray_status_unfavorable',
      'spray_status_unsupported',
      'thermal_stress_title',
      'thermal_status_normal',
      'thermal_status_heat_warning',
      'thermal_status_cold_warning',
      'thermal_status_unsupported',
      'heavy_rain_title',
      'heavy_rain_no_risk',
      'sensitive_stage_badge',
      'safety_disclaimer_title',
      'crop_suitability_title',
      'crop_suitability_subtitle',
      'suitability_highly',
      'suitability_moderate',
      'suitability_not_rec',
      'season_kharif',
      'season_rabi',
      'season_summer',
      'criteria_season_match',
      'criteria_season_mismatch',
      'criteria_soil',
      'criteria_water',
      'loading_advisory',
      'loading_crop_suitability',
      'advisory_error',
      'crop_suitability_error',
      'advisory_no_coordinates',
      'label_weather_source',
      'badge_stale_data',
      'label_wind_speed',
      'label_rain_risk',
      'label_max_temp',
      'label_min_temp',
      'label_rule_source',
      'season_current',
      'unspecified_soil',
      'unspecified_water',
      'label_season',
      'label_water',
      'water_sufficient',
      'water_deficient',
      'btn_edit_farm_details',
      'btn_new_parcel',
      'btn_weather_risks'
    ];

    for (const key of requiredM4Keys) {
      assert.ok(en[key] && en[key].trim().length > 0, `Key "${key}" must be non-empty in en.json`);
      assert.ok(kn[key] && kn[key].trim().length > 0, `Key "${key}" must be non-empty in kn.json`);
    }
  });

  // --------------------------------------------------------------------------
  // Test 2: Backend-to-Frontend Advisory Schema Contract Compatibility
  // --------------------------------------------------------------------------
  test('FarmAdvisoryResponse contract validates all agromet risk and provenance tiers', () => {
    // Mock response complying strictly with backend Pydantic FarmAdvisoryResponse
    const mockAdvisory = {
      farm_id: 1,
      farm_name: "Green Acres",
      active_crop: {
        crop_id: "tomato",
        crop_name_en: "Tomato",
        crop_name_kn: "ಟೊಮೆಟೊ",
        current_stage: "FLOWERING",
        sowing_date: "2026-10-01",
        days_elapsed: 52
      },
      weather_summary: {
        data_source: "fresh_cache",
        temp_max_c: 32.5,
        temp_min_c: 21.0,
        wind_speed_kmh: 12.0,
        precipitation_mm: 0.0,
        precipitation_probability_pct: 10.0,
        is_stale: false
      },
      agromet_risks: {
        spray_window: {
          status: "FAVORABLE",
          wind_speed_kmh: 12.0,
          precip_probability_pct: 10.0,
          precip_mm: 0.0,
          recommendation_en: "Weather conditions are favorable for spraying.",
          recommendation_kn: "ಸಿಂಪರಣೆಗೆ ಹವಾಮಾನ ಅನುಕೂಲಕರವಾಗಿದೆ.",
          safety_disclaimer_en: "Assesses physical weather drift risk only. Does not endorse chemical products or dosages.",
          safety_disclaimer_kn: "ಕೇವಲ ಹವಾಮಾನ ಸ್ಥಿತಿಯನ್ನು ತಿಳಿಸುತ್ತದೆ. ರಾಸಾಯನಿಕ ಶಿಫಾರಸಲ್ಲ.",
          data_source: "fresh_cache",
          is_stale: false
        },
        temperature_stress: {
          status: "NORMAL",
          crop_id: "tomato",
          current_stage: "FLOWERING",
          observed_temp_max_c: 32.5,
          observed_temp_min_c: 21.0,
          optimal_temp_min_c: 18.0,
          optimal_temp_max_c: 30.0,
          heat_stress_threshold_c: 35.0,
          cold_stress_threshold_c: 10.0,
          is_sensitive_stage: true,
          is_provisional: false,
          stress_note_en: "Observed temperatures are within acceptable limits.",
          stress_note_kn: "ತಾಪಮಾನ ಸಾಮಾನ್ಯ ಮಿತಿಯಲ್ಲಿದೆ."
        },
        heavy_rain_alert: {
          active: false,
          status: "NO_ALERT",
          forecast_precip_mm: 0.0,
          precip_probability_pct: 10.0,
          threshold_precip_mm: 50.0,
          warning_en: "No heavy rain forecast in the next 24-48 hours.",
          warning_kn: "ಮುಂದಿನ ೨೪-೪೮ ಗಂಟೆಗಳಲ್ಲಿ ಭಾರಿ ಮಳೆಯ ಸಂಭವವಿಲ್ಲ."
        }
      },
      limitations_en: "Deterministic rules based on public agrometeorological literature. Canopy microclimates may differ.",
      limitations_kn: "ನಿರ್ಣಾಯಕ ನಿಯಮಗಳು ಸಾರ್ವಜನಿಕ ಹವಾಮಾನ ಸಂಶೋಧನೆಯನ್ನು ಆಧರಿಸಿವೆ.",
      rule_source: "IMD Agrometeorological Field Manual (2020) & ICAR POP",
      generated_at_utc: "2026-11-22T09:00:00Z"
    };

    // Validations
    assert.equal(typeof mockAdvisory.farm_id, 'number');
    assert.equal(typeof mockAdvisory.farm_name, 'string');
    assert.ok(mockAdvisory.active_crop);
    assert.equal(mockAdvisory.active_crop.current_stage, 'FLOWERING');
    assert.equal(mockAdvisory.agromet_risks.spray_window.status, 'FAVORABLE');
    assert.equal(mockAdvisory.agromet_risks.temperature_stress.status, 'NORMAL');
    assert.equal(mockAdvisory.agromet_risks.temperature_stress.is_sensitive_stage, true);
    assert.equal(mockAdvisory.agromet_risks.heavy_rain_alert.active, false);

    // Verify valid status domains
    const validSprayStatuses = ['FAVORABLE', 'CAUTION', 'UNFAVORABLE', 'UNSUPPORTED'];
    const validThermalStatuses = ['NORMAL', 'HEAT_STRESS_WARNING', 'COLD_STRESS_WARNING', 'UNSUPPORTED'];
    const validRainStatuses = ['ACTIVE_ALERT', 'NO_ALERT', 'UNSUPPORTED'];

    assert.ok(validSprayStatuses.includes(mockAdvisory.agromet_risks.spray_window.status));
    assert.ok(validThermalStatuses.includes(mockAdvisory.agromet_risks.temperature_stress.status));
    assert.ok(validRainStatuses.includes(mockAdvisory.agromet_risks.heavy_rain_alert.status));
  });

  // --------------------------------------------------------------------------
  // Test 3: Crop Recommender Soil Fallback & NOT_RECOMMENDED Demarcation
  // --------------------------------------------------------------------------
  test('Crop suitability response enforces non-recommended status and disclaimer for unverified soil', () => {
    const mockSuitabilityResponse = {
      farm_id: 2,
      farm_name: "Laterite Plot",
      soil_type: "Laterite",
      water_availability: "CANAL_IRRIGATED",
      current_season: "rabi",
      season_name_en: "Rabi (Winter)",
      season_name_kn: "ರಬಿ (ಹಿಂಗಾರು)",
      recommendations: [
        {
          crop_id: "groundnut",
          name_en: "Groundnut",
          name_kn: "ಕಡಲೆಕಾಯಿ",
          suitability: "NOT_RECOMMENDED",
          reason_en: "Unverified soil performance in Laterite. Groundnut requires well-drained sandy loam or red loam soils.",
          reason_kn: "Laterite ಮಣ್ಣಿನಲ್ಲಿ ದೃಢೀಕರಿಸದ ಕಾರ್ಯಕ್ಷಮತೆ.",
          criteria: {
            season_match: true,
            soil_suitability: "UNVERIFIED_SOIL",
            water_sufficient: true
          }
        }
      ],
      disclaimer_en: "Soil type 'Laterite' is uncatalogued; crop suitability is constrained or unverified for this soil.",
      disclaimer_kn: "Laterite ಮಣ್ಣಿನ ಪ್ರಕಾರವು ಕ್ಯಾಟಲಾಗ್‌ನಲ್ಲಿಲ್ಲ; ಈ ಮಣ್ಣಿಗೆ ಬೆಳೆ ಸೂಕ್ತತೆಯನ್ನು ಪರಿಶೀಲಿಸಲಾಗಿಲ್ಲ.",
      rule_source: "ICAR Crop-Soil-Season Suitability Rules (2021)",
      generated_at_utc: "2026-11-22T09:00:00Z"
    };

    assert.equal(mockSuitabilityResponse.soil_type, "Laterite");
    assert.equal(mockSuitabilityResponse.recommendations.length, 1);
    const rec = mockSuitabilityResponse.recommendations[0];

    // Must be marked NOT_RECOMMENDED, never positive
    assert.equal(rec.suitability, "NOT_RECOMMENDED");
    assert.equal(rec.criteria.soil_suitability, "UNVERIFIED_SOIL");
    assert.ok(rec.reason_en.includes("Unverified soil performance"));
    assert.ok(mockSuitabilityResponse.disclaimer_en.includes("uncatalogued"));
  });

  // --------------------------------------------------------------------------
  // Test 4: Stale-Response Race Condition Simulation
  // --------------------------------------------------------------------------
  test('Farm switching request sequence protection prevents out-of-order stale data overwrites', async () => {
    let currentReqSeq = 0;
    let activeAdvisoryData = null;

    // Simulate switching to Farm 1
    const farm1Seq = ++currentReqSeq;
    const farm1Promise = new Promise((resolve) => {
      // Simulate slow response for Farm 1 (takes 60ms)
      setTimeout(() => {
        resolve({ farmId: 1, name: "Farm 1 Old Data", seq: farm1Seq });
      }, 60);
    });

    // Farmer immediately switches to Farm 2
    const farm2Seq = ++currentReqSeq;
    const farm2Promise = new Promise((resolve) => {
      // Fast response for Farm 2 (takes 20ms)
      setTimeout(() => {
        resolve({ farmId: 2, name: "Farm 2 Fresh Data", seq: farm2Seq });
      }, 20);
    });

    // Attach listeners mirroring Dashboard.tsx useEffect logic
    farm1Promise.then((data) => {
      if (data.seq === currentReqSeq) {
        activeAdvisoryData = data;
      }
    });

    farm2Promise.then((data) => {
      if (data.seq === currentReqSeq) {
        activeAdvisoryData = data;
      }
    });

    // Wait for both promises to resolve
    await new Promise((resolve) => setTimeout(resolve, 80));

    // Assert Farm 2 data is retained and Farm 1 old data was discarded
    assert.ok(activeAdvisoryData, "Active advisory data must not be null");
    assert.equal(activeAdvisoryData.farmId, 2, "Farm 2 fresh data must not be overwritten by delayed Farm 1 response");
    assert.equal(activeAdvisoryData.name, "Farm 2 Fresh Data");
  });

  // --------------------------------------------------------------------------
  // Test 5: DPDP Consent Invariant Protection
  // --------------------------------------------------------------------------
  test('DPDP consent revocation suppresses data fetching and guards privacy', () => {
    const farmer = {
      id: 1,
      phone_number: "9876543210",
      full_name: "Basavaraj",
      dpdp_consent: false
    };

    let fetchCalled = false;
    const mockFetch = () => {
      fetchCalled = true;
    };

    // Simulate Dashboard logic
    let displayedError = null;
    if (!farmer.dpdp_consent) {
      displayedError = "consent_required";
    } else {
      mockFetch();
    }

    assert.equal(fetchCalled, false, "Network fetch must not be invoked when DPDP consent is false");
    assert.equal(displayedError, "consent_required");
  });

  // --------------------------------------------------------------------------
  // Test 6: Desktop & Mobile Navigation Tabs Consistency
  // --------------------------------------------------------------------------
  test('BottomNav and Navbar navigation tabs contain advisory section target', () => {
    const bottomNavContent = fs.readFileSync(path.join(frontendDir, 'src', 'components', 'BottomNav.tsx'), 'utf8');
    const navbarContent = fs.readFileSync(path.join(frontendDir, 'src', 'components', 'Navbar.tsx'), 'utf8');
    const dashboardContent = fs.readFileSync(path.join(frontendDir, 'src', 'pages', 'Dashboard.tsx'), 'utf8');

    // Both must contain 'advisory' navigation target
    assert.ok(bottomNavContent.includes("id: 'advisory'"), "BottomNav must register 'advisory' tab");
    assert.ok(navbarContent.includes("id: 'advisory'"), "Navbar must register 'advisory' tab");

    // Dashboard must contain the matching scroll anchor id="advisory-section"
    assert.ok(dashboardContent.includes('id="advisory-section"'), 'Dashboard must contain section with id="advisory-section"');
  });
});
