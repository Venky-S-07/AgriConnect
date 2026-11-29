"""Unit tests for Milestone 6 Phase 1 Government Schemes & KCC Matcher Service."""

from copy import deepcopy
from datetime import date, timedelta

from app.models import CropOnFarm, Farm, Farmer
from app.services.schemes import (
    _build_documents,
    evaluate_farm_schemes,
    load_schemes_db,
    validate_scheme_record,
)


def _sample_farm(**overrides) -> Farm:
    defaults = {
        "id": 1,
        "farmer_id": 1,
        "name": "Test Farm",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "area_acres": 2.0,
        "water_source": "Rainfed",
        "water_availability": "Limited",
        "irrigation_type": "None (Rainfed)",
        "soil_type": "Red Soil",
    }
    defaults.update(overrides)
    return Farm(**defaults)


def _sample_crop(**overrides) -> CropOnFarm:
    defaults = {
        "id": 1,
        "farm_id": 1,
        "crop_id": "ragi",
        "sowing_date": date.today() - timedelta(days=25),
        "current_stage": "VEGETATIVE",
        "is_active": True,
    }
    defaults.update(overrides)
    return CropOnFarm(**defaults)


def _synthetic_rule_record(**overrides):
    rec = {
        "scheme_id": "synthetic_small_farm_test",
        "name_en": "Synthetic Test Scheme",
        "name_kn": "ಪರೀಕ್ಷಾ ಯೋಜನೆ",
        "scope": "state",
        "authority_en": "Test Authority",
        "authority_kn": "ಪರೀಕ್ಷಾ ಪ್ರಾಧಿಕಾರ",
        "issuing_authority": "Test Issuing Authority",
        "source_title": "Test Official Guideline",
        "source_publication_date": "2026-11-01",
        "description_en": "Test rule.",
        "description_kn": "ಪರೀಕ್ಷಾ ನಿಯಮ.",
        "official_url": "https://example.gov.in",
        "source_document_url": "https://example.gov.in/doc",
        "last_verified_date": "2026-11-25",
        "verification_status": "verified",
        "eligibility_rules": {"min_area_acres": 1.0, "max_area_acres": 5.0},
        "required_documents": [],
        "verification_instructions_en": "Verify on official portal.",
        "verification_instructions_kn": "ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
    }
    rec.update(overrides)
    return rec


def test_curated_schemes_db_valid_and_complete():
    data = load_schemes_db()
    schemes = data["schemes"]
    ids = {s["scheme_id"] for s in schemes}
    assert {"pm_kisan", "pmfby", "pmksy_pdmc", "kcc", "karnataka_krishi_bhagya"}.issubset(ids)

    for s in schemes:
        ok, reason = validate_scheme_record(s, reference_date=date(2026, 11, 25))
        assert ok is True, f"{s['scheme_id']} failed validation: {reason}"
        assert s["issuing_authority"]
        assert s["source_title"]


def test_validate_scheme_record_rejects_invalid_future_and_outdated_metadata():
    data = load_schemes_db()
    valid_rec = deepcopy(data["schemes"][0])

    # Non-HTTPS URL
    bad_url = deepcopy(valid_rec)
    bad_url["official_url"] = "http://insecure.example.com"
    ok, reason = validate_scheme_record(bad_url, reference_date=date(2026, 11, 25))
    assert ok is False and reason == "invalid_https_url"

    # Future verification date rejected
    future = deepcopy(valid_rec)
    future["last_verified_date"] = "2027-01-01"
    ok_f, reason_f = validate_scheme_record(future, reference_date=date(2026, 11, 25))
    assert ok_f is False and reason_f == "future_verification_date"

    # Outdated verification date rejected
    outdated = deepcopy(valid_rec)
    outdated["last_verified_date"] = "2024-01-01"
    ok2, reason2 = validate_scheme_record(outdated, reference_date=date(2026, 11, 25), max_age_days=365)
    assert ok2 is False and reason2 == "outdated_verification_date"

    # Invalid max_age_days rejected
    ok_age, reason_age = validate_scheme_record(valid_rec, reference_date=date(2026, 11, 25), max_age_days=0)
    assert ok_age is False and reason_age == "invalid_max_verification_age"

    # Missing source_title rejected
    missing_title = deepcopy(valid_rec)
    missing_title["source_title"] = ""
    ok3, reason3 = validate_scheme_record(missing_title, reference_date=date(2026, 11, 25))
    assert ok3 is False and reason3 == "missing_or_empty:source_title"


def test_empty_unknown_and_unsupported_rules_cannot_produce_matched():
    base_db = deepcopy(load_schemes_db())
    base_db["schemes"] = [
        _synthetic_rule_record(scheme_id="unknown_unregistered_scheme"),
        _synthetic_rule_record(scheme_id="synthetic_small_farm_test", eligibility_rules={}),
        _synthetic_rule_record(
            scheme_id="synthetic_small_farm_test",
            eligibility_rules={"unsupported_custom_flag": True},
        ),
        _synthetic_rule_record(
            scheme_id="synthetic_small_farm_test",
            eligibility_rules={"min_area_acres": 10.0, "max_area_acres": 2.0},
        ),
        _synthetic_rule_record(
            scheme_id="synthetic_small_farm_test",
            source_document_url="",
        ),
    ]

    res = evaluate_farm_schemes(
        farm=_sample_farm(area_acres=2.5),
        db_data=base_db,
        reference_date=date(2026, 11, 25),
        allowed_scheme_ids={"synthetic_small_farm_test"},
    )
    for evaluation in res.schemes:
        assert evaluation.status == "VERIFICATION_REQUIRED"
        assert evaluation.status != "MATCHED"


def test_pm_kisan_incomplete_info_and_exclusion_uncertainty():
    farm = _sample_farm(area_acres=1.5)
    res = evaluate_farm_schemes(farm=farm, active_crop=None, reference_date=date(2026, 11, 25))
    pm_kisan = next(s for s in res.schemes if s.scheme_id == "pm_kisan")

    assert pm_kisan.status == "PARTIAL"
    assert "statutory_exclusion_criteria_declaration" in pm_kisan.missing_information
    assert "farmer_family_total_landholding_and_ror" in pm_kisan.missing_information
    assert pm_kisan.reason_en and pm_kisan.reason_kn
    assert "pmkisan.gov.in" in pm_kisan.official_url


def test_pmfby_crop_match_without_notification_returns_verification_required():
    farm = _sample_farm()
    crop = _sample_crop(crop_id="ragi", is_active=True)
    res = evaluate_farm_schemes(farm=farm, active_crop=crop, reference_date=date(2026, 11, 25))
    pmfby = next(s for s in res.schemes if s.scheme_id == "pmfby")

    assert pmfby.status == "VERIFICATION_REQUIRED"
    assert pmfby.matched_conditions == []
    assert "active_crop_context:ragi" in pmfby.contextual_farm_notes
    assert "state_notified_crop_for_current_season" in pmfby.missing_information
    assert "notified_insurance_unit_district_taluk_gp" in pmfby.missing_information
    assert pmfby.reason_en and pmfby.reason_kn


def test_pmksy_and_krishi_bhagya_separate_context_from_eligibility():
    farm = _sample_farm(water_source="Rainfed", irrigation_type="Drip")
    res = evaluate_farm_schemes(farm=farm, active_crop=None, reference_date=date(2026, 11, 25))

    pmksy = next(s for s in res.schemes if s.scheme_id == "pmksy_pdmc")
    assert pmksy.verification_status == "verification_required"
    assert pmksy.status == "VERIFICATION_REQUIRED"
    assert pmksy.matched_conditions == []
    assert any("irrigation_context:Drip" in c for c in pmksy.contextual_farm_notes)
    assert pmksy.required_documents == []

    kb = next(s for s in res.schemes if s.scheme_id == "karnataka_krishi_bhagya")
    assert kb.verification_status == "verification_required"
    assert kb.status == "VERIFICATION_REQUIRED"
    assert kb.matched_conditions == []
    assert any("water_source_context:Rainfed" in c for c in kb.contextual_farm_notes)
    assert kb.required_documents == []


def test_kcc_checklist_categories_and_outdated_kcc_source_guard():
    farm = _sample_farm()
    crop = _sample_crop()
    res = evaluate_farm_schemes(farm=farm, active_crop=crop, reference_date=date(2026, 11, 25))

    assert res.kcc_guide.is_source_verified is True
    assert res.kcc_guide.verification_warning_en is None
    assert res.kcc_guide.source_document_url == "https://www.rbi.org.in/scripts/BS_ViewMasDirections.aspx?id=13522"
    assert res.kcc_guide.source_publication_date == "2026-06-19"
    assert "2027-01-01" in res.kcc_guide.disclaimer_en
    categories = {d.requirement_category for d in res.kcc_guide.required_documents}
    assert {"documented_mandatory", "bank_variable", "general_preparation"}.issubset(categories)

    # Outdated KCC source metadata must not produce a verified current checklist
    stale_db = deepcopy(load_schemes_db())
    for s in stale_db["schemes"]:
        if s["scheme_id"] == "kcc":
            s["last_verified_date"] = "2024-01-01"

    stale_res = evaluate_farm_schemes(farm=farm, active_crop=crop, db_data=stale_db, reference_date=date(2026, 11, 25))
    assert stale_res.kcc_guide.is_source_verified is False
    assert stale_res.kcc_guide.required_documents == []
    assert stale_res.kcc_guide.verification_warning_en is not None
    assert stale_res.kcc_guide.verification_warning_kn is not None


def test_data_minimization_no_sensitive_identifiers_collected():
    farmer_cols = set(Farmer.__table__.columns.keys())
    farm_cols = set(Farm.__table__.columns.keys())
    for forbidden in ("aadhaar", "aadhar", "pan_number", "bank_account", "ifsc", "caste"):
        assert all(forbidden not in c for c in farmer_cols)
        assert all(forbidden not in c for c in farm_cols)

    res = evaluate_farm_schemes(farm=_sample_farm(), reference_date=date(2026, 11, 25))
    assert "never collects aadhaar" in res.data_minimization_note_en.lower()
    assert res.data_minimization_note_kn


def test_matched_and_not_matched_with_explicit_verified_rules():
    base_db = deepcopy(load_schemes_db())
    base_db["schemes"] = [
        _synthetic_rule_record(scheme_id="synthetic_small_farm_test"),
    ]

    res_ok = evaluate_farm_schemes(
        farm=_sample_farm(area_acres=2.5),
        db_data=base_db,
        reference_date=date(2026, 11, 25),
        allowed_scheme_ids={"synthetic_small_farm_test"},
    )
    assert res_ok.schemes[0].status == "MATCHED"
    assert "does not guarantee" in res_ok.schemes[0].reason_en.lower()
    assert res_ok.schemes[0].reason_kn

    res_fail = evaluate_farm_schemes(
        farm=_sample_farm(area_acres=10.0),
        db_data=base_db,
        reference_date=date(2026, 11, 25),
        allowed_scheme_ids={"synthetic_small_farm_test"},
    )
    assert res_fail.schemes[0].status == "NOT_MATCHED"
    assert res_fail.schemes[0].reason_en and res_fail.schemes[0].reason_kn


def test_boolean_rule_type_validation_and_partial_when_extra_condition_unevaluated():
    base_db = deepcopy(load_schemes_db())
    # 1. Non-boolean value for boolean rule must return VERIFICATION_REQUIRED
    bad_type_db = deepcopy(base_db)
    bad_type_db["schemes"] = [
        _synthetic_rule_record(
            scheme_id="synthetic_small_farm_test",
            eligibility_rules={"min_area_acres": 1.0, "requires_landholding": "yes"},
        )
    ]
    res_bad = evaluate_farm_schemes(
        farm=_sample_farm(area_acres=2.5),
        db_data=bad_type_db,
        reference_date=date(2026, 11, 25),
        allowed_scheme_ids={"synthetic_small_farm_test"},
    )
    assert res_bad.schemes[0].status == "VERIFICATION_REQUIRED"

    # 2. Satisfied area condition + unevaluated boolean condition must NOT produce MATCHED
    partial_db = deepcopy(base_db)
    partial_db["schemes"] = [
        _synthetic_rule_record(
            scheme_id="synthetic_small_farm_test",
            eligibility_rules={
                "min_area_acres": 1.0,
                "max_area_acres": 5.0,
                "requires_family_exclusion_check": True,
            },
        )
    ]
    res_partial = evaluate_farm_schemes(
        farm=_sample_farm(area_acres=2.5),
        db_data=partial_db,
        reference_date=date(2026, 11, 25),
        allowed_scheme_ids={"synthetic_small_farm_test"},
    )
    assert res_partial.schemes[0].status == "PARTIAL"
    assert res_partial.schemes[0].status != "MATCHED"
    assert "statutory_exclusion_criteria_declaration" in res_partial.schemes[0].missing_information


def test_document_category_validation_and_malformed_entries():
    raw_docs = [
        {"name_en": "Valid Mandatory", "name_kn": "ಕಡ್ಡಾಯ", "requirement_category": "documented_mandatory"},
        {"name_en": "Valid Bank", "name_kn": "ಬ್ಯಾಂಕ್", "requirement_category": "bank_variable"},
        {"name_en": "Missing Category", "name_kn": "ವರ್ಗ ಇಲ್ಲ"},
        {"name_en": "Invalid Category", "name_kn": "ಅಮಾನ್ಯ ವರ್ಗ", "requirement_category": "invented_category"},
        {"name_en": "", "name_kn": "ಖಾಲಿ"},
        "malformed_string_entry",
    ]
    docs_verified = _build_documents(raw_docs, is_source_verified=True)
    assert len(docs_verified) == 4
    assert docs_verified[0].requirement_category == "documented_mandatory"
    assert docs_verified[1].requirement_category == "bank_variable"
    assert docs_verified[2].requirement_category == "general_preparation"
    assert docs_verified[3].requirement_category == "general_preparation"

    # Unverified source downgrades documented_mandatory -> general_preparation
    docs_unverified = _build_documents(raw_docs, is_source_verified=False)
    assert docs_unverified[0].requirement_category == "general_preparation"
