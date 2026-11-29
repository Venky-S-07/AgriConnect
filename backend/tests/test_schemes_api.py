"""Integration tests for M6 Phase 2 Government Schemes & KCC Guide API."""

from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.main import app
from app.models import CropOnFarm, Farm, Farmer


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def test_client():
    return TestClient(app)


@pytest.fixture
def setup_schemes_fixtures(db_session: Session):
    f1 = db_session.query(Farmer).filter(Farmer.phone_number == "9810000001").first()
    if not f1:
        f1 = Farmer(
            phone_number="9810000001",
            full_name="Schemes Farmer Active",
            preferred_lang="kn",
            dpdp_consent=True,
            dpdp_consent_purpose="Advisory",
            dpdp_policy_version="v1.0-dev",
        )
        db_session.add(f1)

    f2 = db_session.query(Farmer).filter(Farmer.phone_number == "9810000002").first()
    if not f2:
        f2 = Farmer(
            phone_number="9810000002",
            full_name="Schemes Farmer Withdrawn",
            preferred_lang="en",
            dpdp_consent=False,
            dpdp_consent_purpose="Advisory",
            dpdp_policy_version="v1.0-dev",
        )
        db_session.add(f2)

    f3 = db_session.query(Farmer).filter(Farmer.phone_number == "9810000003").first()
    if not f3:
        f3 = Farmer(
            phone_number="9810000003",
            full_name="Schemes Farmer Other",
            preferred_lang="en",
            dpdp_consent=True,
            dpdp_consent_purpose="Advisory",
            dpdp_policy_version="v1.0-dev",
        )
        db_session.add(f3)

    db_session.commit()
    db_session.refresh(f1)
    db_session.refresh(f2)
    db_session.refresh(f3)

    farm_with_crop = db_session.query(Farm).filter(Farm.name == "Schemes Farm With Crop").first()
    if not farm_with_crop:
        farm_with_crop = Farm(
            farmer_id=f1.id,
            name="Schemes Farm With Crop",
            latitude=12.9716,
            longitude=77.5946,
            area_acres=2.5,
            water_source="Rainfed",
            water_availability="Limited",
            irrigation_type="None (Rainfed)",
            soil_type="Red Soil",
        )
        db_session.add(farm_with_crop)
        db_session.commit()
        db_session.refresh(farm_with_crop)

    existing_crop = (
        db_session.query(CropOnFarm)
        .filter(CropOnFarm.farm_id == farm_with_crop.id, CropOnFarm.is_active.is_(True))
        .first()
    )
    if not existing_crop:
        db_session.add(
            CropOnFarm(
                farm_id=farm_with_crop.id,
                crop_id="ragi",
                sowing_date=date.today() - timedelta(days=20),
                current_stage="VEGETATIVE",
                is_active=True,
            )
        )
        db_session.commit()

    farm_no_crop = db_session.query(Farm).filter(Farm.name == "Schemes Farm No Crop").first()
    if not farm_no_crop:
        farm_no_crop = Farm(
            farmer_id=f1.id,
            name="Schemes Farm No Crop",
            latitude=12.9716,
            longitude=77.5946,
            area_acres=1.5,
            water_source="Borewell",
            water_availability="Adequate",
            irrigation_type="Drip",
            soil_type="Black Soil",
        )
        db_session.add(farm_no_crop)
        db_session.commit()
        db_session.refresh(farm_no_crop)

    farm_multi_crop = db_session.query(Farm).filter(Farm.name == "Schemes Farm Multi Active Crop").first()
    if not farm_multi_crop:
        farm_multi_crop = Farm(
            farmer_id=f1.id,
            name="Schemes Farm Multi Active Crop",
            latitude=12.9716,
            longitude=77.5946,
            area_acres=3.0,
            water_source="Canal",
            water_availability="Adequate",
            irrigation_type="Sprinkler",
            soil_type="Red Soil",
        )
        db_session.add(farm_multi_crop)
        db_session.commit()
        db_session.refresh(farm_multi_crop)

    active_multi = (
        db_session.query(CropOnFarm)
        .filter(CropOnFarm.farm_id == farm_multi_crop.id, CropOnFarm.is_active.is_(True))
        .all()
    )
    if len(active_multi) < 2:
        for cid in ("ragi", "maize"):
            db_session.add(
                CropOnFarm(
                    farm_id=farm_multi_crop.id,
                    crop_id=cid,
                    sowing_date=date.today() - timedelta(days=15),
                    current_stage="VEGETATIVE",
                    is_active=True,
                )
            )
        db_session.commit()

    return {
        "f1": f1,
        "f2": f2,
        "f3": f3,
        "farm_with_crop": farm_with_crop,
        "farm_no_crop": farm_no_crop,
        "farm_multi_crop": farm_multi_crop,
    }


def test_schemes_unauthenticated_rejected(test_client: TestClient, setup_schemes_fixtures):
    farm_id = setup_schemes_fixtures["farm_with_crop"].id
    r1 = test_client.get(f"/api/v1/farms/{farm_id}/schemes")
    r2 = test_client.get("/api/v1/schemes/kcc-guide")
    assert r1.status_code == 401
    assert r2.status_code == 401


def test_schemes_withdrawn_consent_rejected(test_client: TestClient, setup_schemes_fixtures):
    f2 = setup_schemes_fixtures["f2"]
    farm_id = setup_schemes_fixtures["farm_with_crop"].id
    token = create_access_token(farmer_id=f2.id)
    headers = {"Authorization": f"Bearer {token}"}

    r1 = test_client.get(f"/api/v1/farms/{farm_id}/schemes", headers=headers)
    r2 = test_client.get("/api/v1/schemes/kcc-guide", headers=headers)
    assert r1.status_code == 403
    assert r2.status_code == 403


def test_schemes_cross_tenant_farm_rejected(test_client: TestClient, setup_schemes_fixtures):
    f3 = setup_schemes_fixtures["f3"]
    farm_id = setup_schemes_fixtures["farm_with_crop"].id
    token = create_access_token(farmer_id=f3.id)
    headers = {"Authorization": f"Bearer {token}"}

    r = test_client.get(f"/api/v1/farms/{farm_id}/schemes", headers=headers)
    assert r.status_code == 404


def test_schemes_farm_with_active_crop(test_client: TestClient, setup_schemes_fixtures):
    f1 = setup_schemes_fixtures["f1"]
    farm = setup_schemes_fixtures["farm_with_crop"]
    token = create_access_token(farmer_id=f1.id)
    headers = {"Authorization": f"Bearer {token}"}

    r = test_client.get(f"/api/v1/farms/{farm.id}/schemes", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["farm_id"] == farm.id
    assert body["farm_name"] == farm.name
    assert body["data_minimization_note_en"] and body["data_minimization_note_kn"]
    assert body["global_disclaimer_en"] and body["global_disclaimer_kn"]

    pmfby = next(s for s in body["schemes"] if s["scheme_id"] == "pmfby")
    assert pmfby["status"] == "VERIFICATION_REQUIRED"
    assert pmfby["matched_conditions"] == []
    assert "active_crop_context:ragi" in pmfby["contextual_farm_notes"]


def test_schemes_farm_without_active_crop(test_client: TestClient, setup_schemes_fixtures):
    f1 = setup_schemes_fixtures["f1"]
    farm = setup_schemes_fixtures["farm_no_crop"]
    token = create_access_token(farmer_id=f1.id)
    headers = {"Authorization": f"Bearer {token}"}

    r = test_client.get(f"/api/v1/farms/{farm.id}/schemes", headers=headers)
    assert r.status_code == 200
    body = r.json()
    pmfby = next(s for s in body["schemes"] if s["scheme_id"] == "pmfby")
    assert pmfby["status"] == "VERIFICATION_REQUIRED"
    assert "active_crop_context" in pmfby["missing_information"]


def test_schemes_farm_inconsistent_multiple_active_crops_safe(test_client: TestClient, setup_schemes_fixtures):
    f1 = setup_schemes_fixtures["f1"]
    farm = setup_schemes_fixtures["farm_multi_crop"]
    token = create_access_token(farmer_id=f1.id)
    headers = {"Authorization": f"Bearer {token}"}

    r = test_client.get(f"/api/v1/farms/{farm.id}/schemes", headers=headers)
    assert r.status_code == 200
    body = r.json()
    pmfby = next(s for s in body["schemes"] if s["scheme_id"] == "pmfby")
    assert pmfby["status"] == "VERIFICATION_REQUIRED"
    assert "active_crop_context" in pmfby["missing_information"]
    assert pmfby["contextual_farm_notes"] == []


def test_kcc_guide_endpoint(test_client: TestClient, setup_schemes_fixtures):
    f1 = setup_schemes_fixtures["f1"]
    token = create_access_token(farmer_id=f1.id)
    headers = {"Authorization": f"Bearer {token}"}

    r = test_client.get("/api/v1/schemes/kcc-guide", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["scheme_id"] == "kcc"
    assert body["is_source_verified"] is True
    assert body["verification_warning_en"] is None
    assert body["title_en"] and body["title_kn"]
    assert body["disclaimer_en"] and body["disclaimer_kn"]
    assert len(body["required_documents"]) > 0
