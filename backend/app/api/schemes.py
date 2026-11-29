"""M6 Phase 2 Government Assistance & Subsidies Matcher API Router.

Endpoints:
  GET /api/v1/farms/{farm_id}/schemes
  GET /api/v1/schemes/kcc-guide

Security:
  - JWT authentication and DPDP consent via require_active_consent (401/403).
  - Tenant ownership: 404 if farm does not belong to the authenticated farmer.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_active_consent
from app.models import CropOnFarm, Farm, Farmer
from app.schemas.schemes import FarmSchemesEvaluationResult, KccGuideOut
from app.services.schemes import (
    _validate_max_age_days,
    build_kcc_guide,
    evaluate_farm_schemes,
    load_schemes_db,
)

router = APIRouter(tags=["Government Schemes"])


@router.get("/farms/{farm_id}/schemes", response_model=FarmSchemesEvaluationResult)
def get_farm_schemes(
    farm_id: int,
    current_farmer: Farmer = Depends(require_active_consent),
    db: Session = Depends(get_db),
) -> FarmSchemesEvaluationResult:
    """
    Deterministically evaluate curated government schemes for a farmer's parcel.
    Enforces tenant isolation and safe active-crop resolution (never picks an arbitrary crop).
    """
    farm = (
        db.query(Farm)
        .filter(Farm.id == farm_id, Farm.farmer_id == current_farmer.id)
        .first()
    )
    if not farm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farm parcel not found or access denied.",
        )

    active_crops = (
        db.query(CropOnFarm)
        .filter(CropOnFarm.farm_id == farm.id, CropOnFarm.is_active.is_(True))
        .all()
    )
    # Only use active_crop when there is a single unambiguous active crop record
    active_crop = active_crops[0] if len(active_crops) == 1 else None

    return evaluate_farm_schemes(farm=farm, active_crop=active_crop)


@router.get("/schemes/kcc-guide", response_model=KccGuideOut)
def get_kcc_guide(
    current_farmer: Farmer = Depends(require_active_consent),
) -> KccGuideOut:
    """
    Return the informational Kisan Credit Card (KCC) document checklist and guidance
    with source verification and freshness safeguards.
    """
    data = load_schemes_db()
    meta = data.get("_metadata") or {}
    age_ok, max_age_days = _validate_max_age_days(meta.get("max_verification_age_days", 365))
    effective_max_age = max_age_days if age_ok else 0

    global_disclaimer_en = meta.get(
        "disclaimer_en",
        "Informational guidance only. Always verify eligibility and terms on official government portals.",
    )
    global_disclaimer_kn = meta.get(
        "disclaimer_kn",
        "ಇದು ಮಾಹಿತಿ ಮಾರ್ಗದರ್ಶನಕ್ಕಾಗಿ ಮಾತ್ರ. ಯಾವಾಗಲೂ ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್‌ಗಳಲ್ಲಿ ಅರ್ಹತೆ ಮತ್ತು ನಿಯಮಗಳನ್ನು ದೃಢೀಕರಿಸಿ.",
    )

    kcc_record = next(
        (rec for rec in (data.get("schemes") or []) if rec.get("scheme_id") == "kcc"),
        None,
    )
    return build_kcc_guide(
        kcc_record=kcc_record,
        global_disclaimer_en=global_disclaimer_en,
        global_disclaimer_kn=global_disclaimer_kn,
        max_age_days=effective_max_age,
    )
