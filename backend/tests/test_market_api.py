"""Integration tests for M5A Market Intelligence API with geocoding and verified APMC ranking."""

from unittest.mock import AsyncMock, patch
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.main import app
from app.models import CropOnFarm, Farm, Farmer
from app.schemas.geo import GeoReverseResponse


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
def setup_market_fixtures(db_session: Session):
    f1 = db_session.query(Farmer).filter(Farmer.phone_number == "9800000001").first()
    if not f1:
        f1 = Farmer(
            phone_number="9800000001",
            full_name="Farmer Shivaraj",
            preferred_lang="kn",
            dpdp_consent=True,
            dpdp_consent_purpose="Advisory",
            dpdp_policy_version="v1.0-dev",
        )
        db_session.add(f1)

    f2 = db_session.query(Farmer).filter(Farmer.phone_number == "9800000002").first()
    if not f2:
        f2 = Farmer(
            phone_number="9800000002",
            full_name="Farmer Withdrawn",
            preferred_lang="en",
            dpdp_consent=False,
            dpdp_consent_purpose="Advisory",
            dpdp_policy_version="v1.0-dev",
        )
        db_session.add(f2)

    f3 = db_session.query(Farmer).filter(Farmer.phone_number == "9800000003").first()
    if not f3:
        f3 = Farmer(
            phone_number="9800000003",
            full_name="Farmer Suresh",
            preferred_lang="kn",
            dpdp_consent=True,
            dpdp_consent_purpose="Advisory",
            dpdp_policy_version="v1.0-dev",
        )
        db_session.add(f3)

    db_session.commit()
    db_session.refresh(f1)
    db_session.refresh(f2)
    db_session.refresh(f3)

    farm1 = db_session.query(Farm).filter(Farm.farmer_id == f1.id).first()
    if not farm1:
        farm1 = Farm(
            farmer_id=f1.id,
            name="Shivaraj Homestead",
            latitude=13.1332,
            longitude=78.1254,
            area_acres=4.0,
            water_source="Borewell",
            water_availability="Adequate",
            irrigation_type="Drip",
            soil_type="Red Soil",
        )
        db_session.add(farm1)
        db_session.commit()
        db_session.refresh(farm1)

    farm3 = db_session.query(Farm).filter(Farm.farmer_id == f3.id).first()
    if not farm3:
        farm3 = Farm(
            farmer_id=f3.id,
            name="Suresh North Farm",
            latitude=13.2500,
            longitude=78.2000,
            area_acres=2.0,
            water_source="Borewell",
            water_availability="Adequate",
            irrigation_type="Sprinkler",
            soil_type="Red Soil",
        )
        db_session.add(farm3)
        db_session.commit()
        db_session.refresh(farm3)

    token1 = create_access_token(farmer_id=f1.id)
    token2 = create_access_token(farmer_id=f2.id)
    token3 = create_access_token(farmer_id=f3.id)

    return {
        "farmer1": f1,
        "farmer2": f2,
        "farmer3": f3,
        "farm1": farm1,
        "farm3": farm3,
        "token1": token1,
        "token2": token2,
        "token3": token3,
    }


def test_market_prices_unauthenticated(test_client: TestClient, setup_market_fixtures):
    farm_id = setup_market_fixtures["farm1"].id
    resp = test_client.get(f"/api/v1/farms/{farm_id}/market-prices")
    assert resp.status_code == 401


def test_market_prices_tenant_isolation(test_client: TestClient, setup_market_fixtures):
    farm1_id = setup_market_fixtures["farm1"].id
    headers = {"Authorization": f"Bearer {setup_market_fixtures['token3']}"}
    resp = test_client.get(f"/api/v1/farms/{farm1_id}/market-prices", headers=headers)
    assert resp.status_code == 404


def test_market_prices_consent_withdrawn(test_client: TestClient, setup_market_fixtures):
    farm1_id = setup_market_fixtures["farm1"].id
    headers = {"Authorization": f"Bearer {setup_market_fixtures['token2']}"}
    resp = test_client.get(f"/api/v1/farms/{farm1_id}/market-prices", headers=headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_market_prices_mocked_live_geo_ranked(test_client: TestClient, setup_market_fixtures):
    farm1_id = setup_market_fixtures["farm1"].id
    headers = {"Authorization": f"Bearer {setup_market_fixtures['token1']}"}

    mock_records = [
        {
            "market": "Yeshwanthpur",
            "district": "Bangalore Urban",
            "state": "Karnataka",
            "commodity": "Tomato",
            "variety": "Local",
            "min_price_inr": 1300.0,
            "max_price_inr": 1900.0,
            "modal_price_inr": 1600.0,
            "arrival_date": "2026-11-23",
        },
        {
            "market": "Kolar",
            "district": "Kolar",
            "state": "Karnataka",
            "commodity": "Tomato",
            "variety": "Local",
            "min_price_inr": 1200.0,
            "max_price_inr": 1800.0,
            "modal_price_inr": 1500.0,
            "arrival_date": "2026-11-23",
        },
    ]

    mock_geo_reverse = GeoReverseResponse(
        resolved=True,
        reason_code="SUCCESS",
        latitude=13.1332,
        longitude=78.1254,
        display_name="Kolar, Karnataka, India",
        district="Kolar",
        state="Karnataka",
        country="India",
        source="nominatim",
    )

    with patch("app.api.market.fetch_mandi_prices", new=AsyncMock(return_value=(mock_records, "live"))), \
         patch("app.api.market.nominatim_client.reverse_geocode", new=AsyncMock(return_value=mock_geo_reverse)):
        resp = test_client.get(f"/api/v1/farms/{farm1_id}/market-prices", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["farm_id"] == farm1_id
        assert data["data_provenance"] == "live"
        assert data["farm_district"] == "Kolar"
        assert len(data["nearest_mandis"]) == 2

        # Kolar is < 2 km from farm (13.1332, 78.1254), so it must be ranked first by Haversine
        assert data["nearest_mandis"][0]["market"] == "Kolar"
        assert data["nearest_mandis"][0]["proximity_status"] == "GEO_RANKED"
        assert data["nearest_mandis"][0]["distance_km"] is not None
        assert data["nearest_mandis"][0]["distance_km"] < 2.0
        assert data["nearest_mandis"][0]["coordinate_provenance"] == "verified_apmc_yard_osm"

        # Yeshwanthpur is ranked second (~64 km)
        assert data["nearest_mandis"][1]["market"] == "Yeshwanthpur"
        assert data["nearest_mandis"][1]["proximity_status"] == "GEO_RANKED"
        assert data["nearest_mandis"][1]["distance_km"] > data["nearest_mandis"][0]["distance_km"]

        # Sell vs store signal and benchmark metadata
        assert data["sell_vs_store"]["signal"] in ["ABOVE_BENCHMARK", "NEAR_BENCHMARK", "BELOW_BENCHMARK"]
        assert data["sell_vs_store"]["benchmark_type"] is not None
        assert "NOT calculated" in data["sell_vs_store"]["reasoning_en"]
        assert "Directorate of Marketing & Inspection" in data["attribution"]


@pytest.mark.asyncio
async def test_market_prices_geocoding_failure_graceful_fallback(test_client: TestClient, setup_market_fixtures):
    farm1_id = setup_market_fixtures["farm1"].id
    headers = {"Authorization": f"Bearer {setup_market_fixtures['token1']}"}

    mock_records = [
        {
            "market": "NonExistentMandi",
            "district": "UnknownDistrict",
            "state": "Karnataka",
            "commodity": "Tomato",
            "variety": "Local",
            "min_price_inr": 1200.0,
            "max_price_inr": 1800.0,
            "modal_price_inr": 1500.0,
            "arrival_date": "2026-11-23",
        }
    ]

    # Simulate Nominatim reverse geocode throwing an exception
    with patch("app.api.market.fetch_mandi_prices", new=AsyncMock(return_value=(mock_records, "live"))), \
         patch("app.api.market.nominatim_client.reverse_geocode", side_effect=Exception("Nominatim connection error")):
        resp = test_client.get(f"/api/v1/farms/{farm1_id}/market-prices", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["farm_district"] is None
        assert len(data["nearest_mandis"]) == 1
        # Proximity should safely be STATE_LEVEL because coordinates are unverified
        assert data["nearest_mandis"][0]["proximity_status"] == "STATE_LEVEL"
        assert data["nearest_mandis"][0]["distance_km"] is None


@pytest.mark.asyncio
async def test_market_prices_api_failure_fallback(test_client: TestClient, setup_market_fixtures):
    farm1_id = setup_market_fixtures["farm1"].id
    headers = {"Authorization": f"Bearer {setup_market_fixtures['token1']}"}

    with patch("app.api.market.fetch_mandi_prices", new=AsyncMock(return_value=([], "unavailable"))):
        resp = test_client.get(f"/api/v1/farms/{farm1_id}/market-prices", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["data_provenance"] == "unavailable"
        assert data["nearest_mandis"] == []
        assert data["sell_vs_store"]["signal"] == "NO_PRICE_DATA"
