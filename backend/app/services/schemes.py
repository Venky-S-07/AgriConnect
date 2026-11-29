"""Deterministic Government Assistance & Subsidies Matcher Service (Milestone 6 Phase 1).

Strict Invariants:
1. Deterministic rule evaluation only; zero LLM guessing or ML heuristics.
2. Never infers missing farmer attributes (family landholding, RoR, Aadhaar, KYC, bank status).
3. MATCHED never implies government approval or guaranteed financial benefit.
4. Empty rules, unknown scheme IDs, unsupported rules, future/outdated/malformed dates, or
   missing source metadata always evaluate to VERIFICATION_REQUIRED.
5. Contextual farm attributes (irrigation_type, water_source) are kept separate from
   eligibility matched_conditions.
6. Zero irrigation predictions, loan-limit predictions, or speculative profit claims.
"""

from datetime import date, datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from app.models import CropOnFarm, Farm
from app.schemas.schemes import (
    FarmSchemesEvaluationResult,
    KccGuideOut,
    MatchStatus,
    SchemeDocumentItem,
    SchemeEvaluation,
    VerificationStatus,
)

SCHEMES_DB_PATH = Path(__file__).resolve().parent.parent / "knowledge" / "schemes_db.json"

_SCHEMES_CACHE: Optional[Dict[str, Any]] = None

KNOWN_SCHEME_IDS: Set[str] = {
    "pm_kisan",
    "pmfby",
    "pmksy_pdmc",
    "kcc",
    "karnataka_krishi_bhagya",
}

BOOLEAN_RULE_MISSING_MAP: Dict[str, str] = {
    "requires_landholding": "verified_landholding_ror",
    "requires_family_exclusion_check": "statutory_exclusion_criteria_declaration",
    "requires_land_record_verification": "land_record_ror_verification",
    "requires_notified_crop_and_area": "state_notified_crop_and_area",
    "requires_insurable_interest_proof": "insurable_interest_ror_lpc_or_lease",
    "requires_bank_kyc_and_cultivation_proof": "bank_kyc_and_cultivation_proof",
    "requires_official_verification": "current_official_scheme_guidelines_and_notification",
    "requires_fruits_id": "fruits_id",
}

BOUND_RULE_KEYS: Set[str] = {"min_area_acres", "max_area_acres"}

SUPPORTED_RULE_KEYS: Set[str] = BOUND_RULE_KEYS | set(BOOLEAN_RULE_KEYS := set(BOOLEAN_RULE_MISSING_MAP.keys()))

REQUIRED_SCHEME_FIELDS = (
    "scheme_id",
    "name_en",
    "name_kn",
    "scope",
    "authority_en",
    "authority_kn",
    "issuing_authority",
    "source_title",
    "description_en",
    "description_kn",
    "official_url",
    "source_document_url",
    "last_verified_date",
    "verification_status",
    "verification_instructions_en",
    "verification_instructions_kn",
)


def load_schemes_db(path: Optional[Path] = None) -> Dict[str, Any]:
    """Load curated government schemes catalog from JSON."""
    global _SCHEMES_CACHE
    if path is None and _SCHEMES_CACHE is not None:
        return _SCHEMES_CACHE

    target = path or SCHEMES_DB_PATH
    if not target.exists():
        raise FileNotFoundError(f"Schemes knowledge base not found at {target}")
    with open(target, "r", encoding="utf-8") as f:
        data = json.load(f)

    if path is None:
        _SCHEMES_CACHE = data
    return data


def _validate_max_age_days(raw_max_age: Any) -> Tuple[bool, int]:
    """Safely validate configured maximum verification age in days."""
    if isinstance(raw_max_age, bool) or not isinstance(raw_max_age, int) or raw_max_age <= 0:
        return False, 0
    return True, raw_max_age


def validate_scheme_record(
    record: Dict[str, Any],
    reference_date: Optional[date] = None,
    max_age_days: int = 365,
) -> Tuple[bool, Optional[str]]:
    """
    Validate structural completeness, URLs, and metadata freshness of a scheme record.
    Rejects missing fields, non-HTTPS URLs, malformed dates, future dates, and outdated dates.
    """
    age_ok, valid_age = _validate_max_age_days(max_age_days)
    if not age_ok:
        return False, "invalid_max_verification_age"

    for field in REQUIRED_SCHEME_FIELDS:
        val = record.get(field)
        if not isinstance(val, str) or not val.strip():
            return False, f"missing_or_empty:{field}"

    if record.get("scope") not in ("central", "state"):
        return False, "invalid_scope"

    if record.get("verification_status") not in ("verified", "verification_required"):
        return False, "invalid_verification_status"

    if not record["official_url"].startswith("https://") or not record["source_document_url"].startswith("https://"):
        return False, "invalid_https_url"

    pub_date = record.get("source_publication_date")
    if pub_date is not None:
        if not isinstance(pub_date, str):
            return False, "invalid_source_publication_date"
        try:
            date.fromisoformat(pub_date)
        except ValueError:
            return False, "invalid_source_publication_date"

    try:
        verified_dt = date.fromisoformat(record["last_verified_date"])
    except ValueError:
        return False, "invalid_last_verified_date"

    today = reference_date or datetime.now(timezone.utc).date()
    if verified_dt > today:
        return False, "future_verification_date"

    if (today - verified_dt).days > valid_age:
        return False, "outdated_verification_date"

    return True, None


def _validate_eligibility_rules(rules: Any) -> Tuple[bool, Optional[str]]:
    """Require explicit, non-empty, structurally valid, and supported eligibility rules."""
    if not isinstance(rules, dict) or len(rules) == 0:
        return False, "empty_or_missing_eligibility_rules"

    unsupported = set(rules.keys()) - SUPPORTED_RULE_KEYS
    if unsupported:
        return False, f"unsupported_rule_keys:{','.join(sorted(unsupported))}"

    for bool_key in BOOLEAN_RULE_KEYS:
        if bool_key in rules and not isinstance(rules[bool_key], bool):
            return False, f"invalid_boolean_rule:{bool_key}"

    min_area = rules.get("min_area_acres")
    max_area = rules.get("max_area_acres")
    for bound_name, bound_val in (("min_area_acres", min_area), ("max_area_acres", max_area)):
        if bound_val is not None:
            if isinstance(bound_val, bool) or not isinstance(bound_val, (int, float)) or bound_val < 0:
                return False, f"invalid_{bound_name}"

    if min_area is not None and max_area is not None and float(min_area) > float(max_area):
        return False, "inconsistent_area_bounds"

    return True, None


def _build_documents(raw_docs: Any, is_source_verified: bool = True) -> List[SchemeDocumentItem]:
    """
    Parse document items safely. Never defaults missing/invalid categories to 'documented_mandatory'.
    Only explicitly verified sources may retain 'documented_mandatory'.
    """
    if not isinstance(raw_docs, list):
        return []
    docs: List[SchemeDocumentItem] = []
    valid_cats = ("documented_mandatory", "bank_variable", "general_preparation")
    for item in raw_docs:
        if not isinstance(item, dict):
            continue
        name_en = item.get("name_en")
        name_kn = item.get("name_kn")
        if not isinstance(name_en, str) or not name_en.strip() or not isinstance(name_kn, str) or not name_kn.strip():
            continue
        cat = item.get("requirement_category")
        if cat not in valid_cats:
            cat = "general_preparation"
        if not is_source_verified and cat == "documented_mandatory":
            cat = "general_preparation"
        docs.append(
            SchemeDocumentItem(
                name_en=name_en.strip(),
                name_kn=name_kn.strip(),
                requirement_category=cat,
            )
        )
    return docs


def _verification_required_response(
    record: Dict[str, Any],
    docs: List[SchemeDocumentItem],
    reason_en: str,
    reason_kn: str,
    missing_information: List[str],
    contextual_notes: List[str],
    disclaimer_en: str,
    disclaimer_kn: str,
    ver_status: VerificationStatus = "verification_required",
) -> SchemeEvaluation:
    return SchemeEvaluation(
        scheme_id=str(record.get("scheme_id") or "unknown"),
        name_en=str(record.get("name_en") or "Unknown Scheme"),
        name_kn=str(record.get("name_kn") or "ತಿಳಿಯದ ಯೋಜನೆ"),
        scope=record.get("scope") if record.get("scope") in ("central", "state") else "central",
        authority_en=str(record.get("authority_en") or "Verify official authority"),
        authority_kn=str(record.get("authority_kn") or "ಅಧಿಕೃತ ಪ್ರಾಧಿಕಾರವನ್ನು ಪರಿಶೀಲಿಸಿ"),
        issuing_authority=str(record.get("issuing_authority") or "Verify official issuing authority"),
        source_title=str(record.get("source_title") or "Unverified source"),
        source_publication_date=(
            record.get("source_publication_date")
            if isinstance(record.get("source_publication_date"), str)
            else None
        ),
        description_en=str(record.get("description_en") or ""),
        description_kn=str(record.get("description_kn") or ""),
        official_url=str(record.get("official_url") or ""),
        source_document_url=str(record.get("source_document_url") or ""),
        last_verified_date=str(record.get("last_verified_date") or ""),
        verification_status=ver_status,
        status="VERIFICATION_REQUIRED",
        reason_en=reason_en,
        reason_kn=reason_kn,
        matched_conditions=[],
        contextual_farm_notes=contextual_notes,
        missing_information=missing_information,
        required_documents=docs,
        verification_instructions_en=str(
            record.get("verification_instructions_en") or "Verify directly on the official government portal."
        ),
        verification_instructions_kn=str(
            record.get("verification_instructions_kn") or "ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಿ."
        ),
        disclaimer_en=disclaimer_en,
        disclaimer_kn=disclaimer_kn,
    )


def _evaluate_single_scheme(
    record: Dict[str, Any],
    farm: Optional[Farm],
    active_crop: Optional[CropOnFarm],
    global_disclaimer_en: str,
    global_disclaimer_kn: str,
    reference_date: Optional[date],
    max_age_days: int,
    allowed_scheme_ids: Set[str],
) -> SchemeEvaluation:
    is_valid, invalid_reason = validate_scheme_record(
        record,
        reference_date=reference_date,
        max_age_days=max_age_days,
    )
    disclaimer_en = record.get("limitations_en") or global_disclaimer_en
    disclaimer_kn = record.get("limitations_kn") or global_disclaimer_kn

    # Guard 1: Invalid/missing/outdated/future metadata forces VERIFICATION_REQUIRED & suppresses unverified docs
    if not is_valid:
        return _verification_required_response(
            record=record,
            docs=[],
            reason_en=(
                f"Scheme metadata requires official verification ({invalid_reason}). "
                "Do not rely on unverified, future-dated, or outdated scheme rules."
            ),
            reason_kn=(
                f"ಯೋಜನೆಯ ಮಾಹಿತಿಗೆ ಅಧಿಕೃತ ಪರಿಶೀಲನೆ ಅಗತ್ಯವಿದೆ ({invalid_reason}). "
                "ಪರಿಶೀಲಿಸದ ಅಥವಾ ಹಳೆಯ ನಿಯಮಗಳನ್ನು ಅವಲಂಬಿಸಬೇಡಿ."
            ),
            missing_information=[f"source_metadata:{invalid_reason}"],
            contextual_notes=[],
            disclaimer_en=disclaimer_en,
            disclaimer_kn=disclaimer_kn,
        )

    scheme_id = record["scheme_id"]
    ver_status: VerificationStatus = record["verification_status"]
    rules = record.get("eligibility_rules")

    # Guard 2: Unknown scheme IDs must never return MATCHED
    if scheme_id not in allowed_scheme_ids:
        return _verification_required_response(
            record=record,
            docs=[],
            reason_en=(
                f"Scheme '{scheme_id}' is not in the verified deterministic rule registry and requires official verification."
            ),
            reason_kn=(
                f"'{scheme_id}' ಯೋಜನೆಯು ಪರಿಶೀಲಿಸಿದ ನಿಯಮ ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ; ಅಧಿಕೃತ ಪರಿಶೀಲನೆ ಅಗತ್ಯವಿದೆ."
            ),
            missing_information=["unknown_scheme_id"],
            contextual_notes=[],
            disclaimer_en=disclaimer_en,
            disclaimer_kn=disclaimer_kn,
        )

    # Guard 3: Empty, missing, unsupported, or inconsistent rules must return VERIFICATION_REQUIRED
    rules_ok, rules_err = _validate_eligibility_rules(rules)
    if not rules_ok:
        return _verification_required_response(
            record=record,
            docs=[],
            reason_en=(
                f"Eligibility rules are incomplete or unsupported ({rules_err}). "
                "Verify requirements on the official government portal."
            ),
            reason_kn=(
                f"ಅರ್ಹತಾ ನಿಯಮಗಳು ಅಪೂರ್ಣ ಅಥವಾ ಬೆಂಬಲಿತವಾಗಿಲ್ಲ ({rules_err}). "
                "ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ."
            ),
            missing_information=[f"eligibility_rules:{rules_err}"],
            contextual_notes=[],
            disclaimer_en=disclaimer_en,
            disclaimer_kn=disclaimer_kn,
        )

    docs = _build_documents(
        record.get("required_documents", []),
        is_source_verified=(ver_status == "verified"),
    )

    # Guard 4: Schemes marked verification_required keep contextual farm notes separate from eligibility
    if ver_status == "verification_required" or rules.get("requires_official_verification"):
        contextual_notes: List[str] = []
        missing: List[str] = ["current_official_scheme_guidelines_and_notification"]
        if scheme_id == "karnataka_krishi_bhagya":
            if farm and farm.water_source:
                contextual_notes.append(f"farm_water_source_context:{farm.water_source}")
            missing.extend(["fruits_id", "active_taluk_allocation_confirmation"])
        elif scheme_id == "pmksy_pdmc":
            if farm and farm.irrigation_type:
                contextual_notes.append(f"farm_irrigation_context:{farm.irrigation_type}")
            if farm and farm.water_source:
                contextual_notes.append(f"farm_water_source_context:{farm.water_source}")
            missing.append("state_pdmc_subsidy_eligibility_verification")

        return _verification_required_response(
            record=record,
            docs=[],  # Do not present unverified document requirements as confirmed
            reason_en=(
                "Official current-year guidelines or departmental notification could not be definitively verified "
                "from stored farm data alone. Contextual farm attributes do not establish eligibility."
            ),
            reason_kn=(
                "ಲಭ್ಯವಿರುವ ತೋಟದ ಮಾಹಿತಿಯಿಂದ ಪ್ರಸ್ತುತ ವರ್ಷದ ಅಧಿಕೃತ ಮಾರ್ಗಸೂಚಿಗಳನ್ನು ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ. "
                "ತೋಟದ ಸಂದರ್ಭೋಚಿತ ವಿವರಗಳು ಅರ್ಹತೆಯನ್ನು ನಿರ್ಧರಿಸುವುದಿಲ್ಲ."
            ),
            missing_information=missing,
            contextual_notes=contextual_notes,
            disclaimer_en=disclaimer_en,
            disclaimer_kn=disclaimer_kn,
            ver_status=ver_status,
        )

    # Deterministic rule evaluation for verified schemes
    matched_conditions: List[str] = []
    contextual_notes: List[str] = []
    missing_information: List[str] = []
    not_matched_reasons_en: List[str] = []
    not_matched_reasons_kn: List[str] = []

    min_area = rules.get("min_area_acres")
    max_area = rules.get("max_area_acres")
    if min_area is not None:
        if farm is None:
            missing_information.append("farm_area_acres")
        elif farm.area_acres < float(min_area):
            not_matched_reasons_en.append(f"Farm area ({farm.area_acres} acres) is below minimum ({min_area} acres).")
            not_matched_reasons_kn.append(f"ತೋಟದ ವಿಸ್ತೀರ್ಣ ({farm.area_acres} ಎಕರೆ) ಕನಿಷ್ಠ ಮಿತಿಗಿಂತ ({min_area} ಎಕರೆ) ಕಡಿಮೆಯಿದೆ.")
        else:
            matched_conditions.append(f"area_acres_gte_{min_area}")

    if max_area is not None:
        if farm is None:
            missing_information.append("farm_area_acres")
        elif farm.area_acres > float(max_area):
            not_matched_reasons_en.append(f"Farm area ({farm.area_acres} acres) exceeds maximum ({max_area} acres).")
            not_matched_reasons_kn.append(f"ತೋಟದ ವಿಸ್ತೀರ್ಣ ({farm.area_acres} ಎಕರೆ) ಗರಿಷ್ಠ ಮಿತಿಯನ್ನು ({max_area} ಎಕರೆ) ಮೀರಿದೆ.")
        else:
            matched_conditions.append(f"area_acres_lte_{max_area}")

    status: MatchStatus
    reason_en: str
    reason_kn: str

    if not_matched_reasons_en:
        status = "NOT_MATCHED"
        reason_en = " ".join(not_matched_reasons_en)
        reason_kn = " ".join(not_matched_reasons_kn)
    elif scheme_id == "pm_kisan":
        if farm is not None and farm.area_acres is not None and farm.area_acres > 0:
            matched_conditions.append("parcel_land_area_recorded")
        else:
            missing_information.append("parcel_land_area_acres")
        missing_information.extend(
            [
                "farmer_family_total_landholding_and_ror",
                "statutory_exclusion_criteria_declaration",
                "aadhaar_ekyc_and_bank_seeding",
            ]
        )
        if matched_conditions:
            status = "PARTIAL"
            reason_en = (
                "Farm parcel area is recorded, but PM-KISAN eligibility cannot be confirmed from parcel area alone. "
                "Farmer-family landholding records and statutory higher-income/occupational exclusions must be verified on pmkisan.gov.in."
            )
            reason_kn = (
                "ತೋಟದ ವಿಸ್ತೀರ್ಣ ದಾಖಲಾಗಿದೆ, ಆದರೆ ವಿಸ್ತೀರ್ಣದಿಂದ ಮಾತ್ರ PM-KISAN ಅರ್ಹತೆಯನ್ನು ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ. "
                "ಕುಟುಂಬದ ಭೂ ದಾಖಲೆಗಳು ಮತ್ತು ಶಾಸನಬದ್ಧ ಹೊರಗಿಡುವಿಕೆ ಮಾನದಂಡಗಳನ್ನು pmkisan.gov.in ನಲ್ಲಿ ಪರಿಶೀಲಿಸಬೇಕು."
            )
        else:
            status = "VERIFICATION_REQUIRED"
            reason_en = "Landholding parcel details and PM-KISAN exclusion checks are required on pmkisan.gov.in."
            reason_kn = "pmkisan.gov.in ನಲ್ಲಿ ಭೂ ಹಿಡುವಳಿ ವಿವರಗಳು ಮತ್ತು ಹೊರಗಿಡುವಿಕೆ ಪರಿಶೀಲನೆ ಅಗತ್ಯವಿದೆ."

    elif scheme_id == "pmfby":
        if active_crop is not None and active_crop.is_active:
            contextual_notes.append(f"active_crop_context:{active_crop.crop_id}")
        else:
            missing_information.append("active_crop_context")
        missing_information.extend(
            [
                "state_notified_crop_for_current_season",
                "notified_insurance_unit_district_taluk_gp",
                "insurable_interest_ror_lpc_or_lease",
            ]
        )
        status = "VERIFICATION_REQUIRED"
        reason_en = (
            "PMFBY operates on an area-approach basis and requires verifying that your crop and exact insurance unit "
            "(district/taluk/gram panchayat) are notified by the state for the current season, along with valid land/tenancy interest."
        )
        reason_kn = (
            "PMFBY ಪ್ರದೇಶಾಧಾರಿತ ಯೋಜನೆಯಾಗಿದ್ದು, ಪ್ರಸ್ತುತ ಹಂಗಾಮಿನಲ್ಲಿ ನಿಮ್ಮ ಬೆಳೆ ಮತ್ತು ವಿಮಾ ಘಟಕ (ಜಿಲ್ಲೆ/ತಾಲ್ಲೂಕು/ಗ್ರಾಮ ಪಂಚಾಯಿತಿ) "
            "ರಾಜ್ಯದಿಂದ ಅಧಿಸೂಚಿಸಲ್ಪಟ್ಟಿದೆಯೇ ಮತ್ತು ಮಾನ್ಯ ಭೂ/ಗೇಣಿ ದಾಖಲೆ ಇದೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸುವುದು ಅಗತ್ಯವಿದೆ."
        )

    elif scheme_id == "kcc":
        if farm is not None:
            matched_conditions.append("farm_parcel_and_acreage_recorded")
        else:
            missing_information.append("farm_parcel_and_acreage")
        if active_crop is not None and active_crop.is_active:
            matched_conditions.append(f"cropping_pattern_recorded:{active_crop.crop_id}")
        else:
            missing_information.append("cropping_pattern_details")
        missing_information.extend(
            [
                "bank_kyc_identity_and_address_proof",
                "certified_land_or_tenancy_record",
                "lending_bank_credit_assessment",
            ]
        )
        if matched_conditions:
            status = "PARTIAL"
            reason_en = (
                "Farm and/or crop details are available for the KCC checklist, but bank KYC, certified land/lease proof, "
                "and lending-bank assessment are required. Bank-specific rules differ and AgriConnect does not predict approval or credit limits."
            )
            reason_kn = (
                "KCC ಪರಿಶೀಲನಾ ಪಟ್ಟಿಗೆ ತೋಟ ಮತ್ತು/ಅಥವಾ ಬೆಳೆ ವಿವರಗಳು ಲಭ್ಯವಿವೆ, ಆದರೆ ಬ್ಯಾಂಕ್ KYC, ಪ್ರಮಾಣೀಕೃತ ಭೂ/ಗೇಣಿ ದಾಖಲೆ ಮತ್ತು "
                "ಬ್ಯಾಂಕ್ ಮೌಲ್ಯಮಾಪನ ಅಗತ್ಯವಿದೆ. ಬ್ಯಾಂಕ್ ನಿಯಮಗಳು ಭಿನ್ನವಾಗಿರುತ್ತವೆ; ಅನುಮೋದನೆ ಅಥವಾ ಸಾಲದ ಮಿತಿಯನ್ನು ಊಹಿಸಲಾಗುವುದಿಲ್ಲ."
            )
        else:
            status = "VERIFICATION_REQUIRED"
            reason_en = "Provide farm/cropping details and verify KYC and land/tenancy documents with a participating bank."
            reason_kn = "ತೋಟ/ಬೆಳೆ ವಿವರಗಳನ್ನು ನೀಡಿ ಮತ್ತು ಭಾಗವಹಿಸುವ ಬ್ಯಾಂಕ್‌ನಲ್ಲಿ KYC ಹಾಗೂ ಭೂ/ಗೇಣಿ ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."

    else:
        # Explicitly evaluate every supported boolean rule so none are silently ignored
        for bool_key, missing_key in BOOLEAN_RULE_MISSING_MAP.items():
            if rules.get(bool_key) is True:
                if bool_key == "requires_landholding":
                    if farm is not None and farm.area_acres is not None and farm.area_acres > 0:
                        matched_conditions.append("parcel_land_area_recorded")
                    else:
                        missing_information.append("parcel_land_area_acres")
                if missing_key not in missing_information:
                    missing_information.append(missing_key)

        # Only reachable with explicit verified rules, all conditions evaluated, and zero missing info
        if missing_information or not matched_conditions:
            status = "PARTIAL" if matched_conditions else "VERIFICATION_REQUIRED"
            reason_en = "Some criteria match stored data, but additional official or farmer verification is required."
            reason_kn = "ಕೆಲವು ಮಾನದಂಡಗಳು ಹೊಂದಾಣಿಕೆಯಾಗುತ್ತವೆ, ಆದರೆ ಹೆಚ್ಚುವರಿ ಅಧಿಕೃತ ಅಥವಾ ರೈತ ಪರಿಶೀಲನೆ ಅಗತ್ಯವಿದೆ."
        else:
            status = "MATCHED"
            reason_en = (
                "Stored farm data satisfies all explicitly assessed baseline criteria. "
                "This is informational only and does not guarantee government approval or benefits."
            )
            reason_kn = (
                "ದಾಖಲಾದ ತೋಟದ ಮಾಹಿತಿಯು ಪರಿಶೀಲಿಸಿದ ಮೂಲ ಮಾನದಂಡಗಳನ್ನು ಪೂರೈಸುತ್ತದೆ. "
                "ಇದು ಮಾಹಿತಿಗಾಗಿ ಮಾತ್ರ; ಸರ್ಕಾರಿ ಅನುಮೋದನೆ ಅಥವಾ ಸೌಲಭ್ಯವನ್ನು ಖಾತರಿಪಡಿಸುವುದಿಲ್ಲ."
            )

    return SchemeEvaluation(
        scheme_id=scheme_id,
        name_en=record["name_en"],
        name_kn=record["name_kn"],
        scope=record["scope"],
        authority_en=record["authority_en"],
        authority_kn=record["authority_kn"],
        issuing_authority=record["issuing_authority"],
        source_title=record["source_title"],
        source_publication_date=record.get("source_publication_date"),
        description_en=record["description_en"],
        description_kn=record["description_kn"],
        official_url=record["official_url"],
        source_document_url=record["source_document_url"],
        last_verified_date=record["last_verified_date"],
        verification_status=ver_status,
        status=status,
        reason_en=reason_en,
        reason_kn=reason_kn,
        matched_conditions=matched_conditions,
        contextual_farm_notes=contextual_notes,
        missing_information=missing_information,
        required_documents=docs,
        verification_instructions_en=record["verification_instructions_en"],
        verification_instructions_kn=record["verification_instructions_kn"],
        disclaimer_en=disclaimer_en,
        disclaimer_kn=disclaimer_kn,
    )


def build_kcc_guide(
    kcc_record: Optional[Dict[str, Any]],
    global_disclaimer_en: str,
    global_disclaimer_kn: str,
    reference_date: Optional[date] = None,
    max_age_days: int = 365,
) -> KccGuideOut:
    """
    Build the informational Kisan Credit Card (KCC) document checklist and guidance.
    Validates source freshness before presenting the checklist as current verified guidance.
    """
    rec = kcc_record or {}
    is_valid, invalid_reason = (
        validate_scheme_record(rec, reference_date=reference_date, max_age_days=max_age_days)
        if rec
        else (False, "missing_kcc_record")
    )
    is_verified = is_valid and rec.get("verification_status") == "verified"

    docs = _build_documents(rec.get("required_documents", []), is_source_verified=is_verified) if is_verified else []
    warning_en = (
        None
        if is_verified
        else f"KCC source metadata is unverified or outdated ({invalid_reason or 'verification_required'}). Verify current document requirements directly with a participating bank or RBI Master Directions."
    )
    warning_kn = (
        None
        if is_verified
        else f"KCC ಮೂಲ ಮಾಹಿತಿಯು ಪರಿಶೀಲಿಸಲ್ಪಡದ ಅಥವಾ ಹಳೆಯದಾಗಿದೆ ({invalid_reason or 'verification_required'}). ಪ್ರಸ್ತುತ ದಾಖಲೆಗಳ ಅಗತ್ಯತೆಗಳನ್ನು ಬ್ಯಾಂಕ್ ಅಥವಾ RBI ಮಾರ್ಗಸೂಚಿಗಳಲ್ಲಿ ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಿ."
    )

    return KccGuideOut(
        scheme_id="kcc",
        title_en=rec.get("name_en", "Kisan Credit Card (KCC)"),
        title_kn=rec.get("name_kn", "ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ (KCC)"),
        authority_en=rec.get("authority_en", "Reserve Bank of India (RBI), NABARD & Participating Banks"),
        authority_kn=rec.get("authority_kn", "ಭಾರತೀಯ ರಿಸರ್ವ್ ಬ್ಯಾಂಕ್ (RBI), ನಬಾರ್ಡ್ ಮತ್ತು ಭಾಗವಹಿಸುವ ಬ್ಯಾಂಕುಗಳು"),
        issuing_authority=rec.get("issuing_authority", "Reserve Bank of India (RBI)"),
        source_title=rec.get("source_title", "Reserve Bank of India Master Directions — KCC Scheme"),
        source_publication_date=(
            rec.get("source_publication_date")
            if isinstance(rec.get("source_publication_date"), str)
            else None
        ),
        official_url=rec.get("official_url", "https://www.myscheme.gov.in"),
        source_document_url=rec.get("source_document_url", "https://rbi.org.in/Scripts/BS_ViewMasterDirections.aspx"),
        last_verified_date=rec.get("last_verified_date", ""),
        is_source_verified=is_verified,
        verification_warning_en=warning_en,
        verification_warning_kn=warning_kn,
        required_documents=docs,
        guidance_notes_en=[
            "Document categories distinguish officially documented core items from bank-variable KYC/collateral requirements and general offline preparation.",
            "Bank-specific documentation, collateral norms, interest rates, and credit limits differ by bank and borrower profile.",
            "AgriConnect never collects Aadhaar, PAN, or bank account numbers and never predicts loan approval, credit limits, interest rates, or sanction amounts.",
        ],
        guidance_notes_kn=[
            "ದಾಖಲೆ ವರ್ಗಗಳು ಅಧಿಕೃತವಾಗಿ ದಾಖಲಾದ ಅಗತ್ಯ ದಾಖಲೆಗಳನ್ನು ಬ್ಯಾಂಕ್-ಆಧಾರಿತ KYC/ಭದ್ರತೆ ಮತ್ತು ಸಾಮಾನ್ಯ ಸಿದ್ಧತೆಯಿಂದ ಪ್ರತ್ಯೇಕಿಸುತ್ತವೆ.",
            "ಬ್ಯಾಂಕ್‌ಗೆ ಅನುಗುಣವಾಗಿ ದಾಖಲೆಗಳು, ಭದ್ರತಾ ನಿಯಮಗಳು, ಬಡ್ಡಿ ದರಗಳು ಮತ್ತು ಸಾಲದ ಮಿತಿಗಳು ಭಿನ್ನವಾಗಿರುತ್ತವೆ.",
            "AgriConnect ಆಧಾರ್, ಪ್ಯಾನ್ ಅಥವಾ ಬ್ಯಾಂಕ್ ಖಾತೆ ಸಂಖ್ಯೆಗಳನ್ನು ಸಂಗ್ರಹಿಸುವುದಿಲ್ಲ ಮತ್ತು ಸಾಲದ ಅನುಮೋದನೆ, ಮಿತಿ ಅಥವಾ ಬಡ್ಡಿ ದರವನ್ನು ಊಹಿಸುವುದಿಲ್ಲ.",
        ],
        disclaimer_en=rec.get("limitations_en") or global_disclaimer_en,
        disclaimer_kn=rec.get("limitations_kn") or global_disclaimer_kn,
    )


def evaluate_farm_schemes(
    farm: Optional[Farm] = None,
    active_crop: Optional[CropOnFarm] = None,
    db_data: Optional[Dict[str, Any]] = None,
    reference_date: Optional[date] = None,
    allowed_scheme_ids: Optional[Set[str]] = None,
) -> FarmSchemesEvaluationResult:
    """
    Deterministically evaluate curated government schemes for a farm and active crop context.
    Never infers missing farmer attributes or predicts financial approvals.
    """
    data = db_data if db_data is not None else load_schemes_db()
    meta = data.get("_metadata") or {}
    age_ok, max_age_days = _validate_max_age_days(meta.get("max_verification_age_days", 365))
    effective_max_age = max_age_days if age_ok else 0

    data_min_en = meta.get(
        "data_minimization_note_en",
        "AgriConnect never collects Aadhaar numbers, PAN, bank account numbers, or caste details.",
    )
    data_min_kn = meta.get(
        "data_minimization_note_kn",
        "AgriConnect ಆಧಾರ್ ಸಂಖ್ಯೆ, ಪ್ಯಾನ್, ಬ್ಯಾಂಕ್ ಖಾತೆ ಸಂಖ್ಯೆ ಅಥವಾ ಜಾತಿ ವಿವರಗಳನ್ನು ಸಂಗ್ರಹಿಸುವುದಿಲ್ಲ.",
    )
    global_disclaimer_en = meta.get(
        "disclaimer_en",
        "Informational guidance only. Always verify eligibility and terms on official government portals.",
    )
    global_disclaimer_kn = meta.get(
        "disclaimer_kn",
        "ಇದು ಮಾಹಿತಿ ಮಾರ್ಗದರ್ಶನಕ್ಕಾಗಿ ಮಾತ್ರ. ಯಾವಾಗಲೂ ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್‌ಗಳಲ್ಲಿ ಅರ್ಹತೆ ಮತ್ತು ನಿಯಮಗಳನ್ನು ದೃಢೀಕರಿಸಿ.",
    )

    registry = allowed_scheme_ids if allowed_scheme_ids is not None else KNOWN_SCHEME_IDS
    raw_schemes = data.get("schemes") or []
    evaluations: List[SchemeEvaluation] = []
    kcc_record: Optional[Dict[str, Any]] = None

    for rec in raw_schemes:
        if rec.get("scheme_id") == "kcc":
            kcc_record = rec
        evaluations.append(
            _evaluate_single_scheme(
                record=rec,
                farm=farm,
                active_crop=active_crop,
                global_disclaimer_en=global_disclaimer_en,
                global_disclaimer_kn=global_disclaimer_kn,
                reference_date=reference_date,
                max_age_days=effective_max_age,
                allowed_scheme_ids=registry,
            )
        )

    kcc_guide = build_kcc_guide(
        kcc_record=kcc_record,
        global_disclaimer_en=global_disclaimer_en,
        global_disclaimer_kn=global_disclaimer_kn,
        reference_date=reference_date,
        max_age_days=effective_max_age,
    )

    return FarmSchemesEvaluationResult(
        farm_id=farm.id if farm else None,
        farm_name=farm.name if farm else None,
        evaluated_at_utc=datetime.now(timezone.utc).isoformat(),
        schemes=evaluations,
        kcc_guide=kcc_guide,
        data_minimization_note_en=data_min_en,
        data_minimization_note_kn=data_min_kn,
        global_disclaimer_en=global_disclaimer_en,
        global_disclaimer_kn=global_disclaimer_kn,
    )
