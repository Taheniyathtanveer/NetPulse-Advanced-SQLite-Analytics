from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.analytics import device_analytics
from app.database import Base, get_db
from app.main import app
from app.models import Alert, Device


@pytest.fixture
def session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def test_empty_analytics(session):
    result = device_analytics(session)
    assert result["total_devices"] == result["total_alerts"] == 0
    assert result["by_type"] == result["alerts_per_device"] == result["latest_alerts"] == []


def test_grouping_joins_repeated_and_latest(session):
    router = Device(name="RTR-103", ip_address="10.0.0.1", device_type="router", status="offline")
    switch = Device(name="SW-01", ip_address="10.0.0.2", device_type="switch", status="online")
    session.add_all([router, switch])
    session.flush()
    session.add_all([
        Alert(device_id=router.id, severity="warning", message="Old", created_at=datetime(2024, 1, 1)),
        Alert(device_id=router.id, severity="critical", message="Latest", created_at=datetime(2024, 1, 2)),
    ])
    session.commit()
    result = device_analytics(session)
    assert (result["total_devices"], result["online_devices"], result["offline_devices"], result["total_alerts"]) == (2, 1, 1, 2)
    assert result["by_type"] == [{"device_type": "router", "total": 1, "online": 0, "offline": 1}, {"device_type": "switch", "total": 1, "online": 1, "offline": 0}]
    assert [row["alert_count"] for row in result["alerts_per_device"]] == [2, 0]
    assert result["repeated_alert_devices"][0]["name"] == "RTR-103"
    assert len(result["latest_alerts"]) == 1 and result["latest_alerts"][0]["message"] == "Latest"


def test_endpoint_and_registration(session, monkeypatch):
    monkeypatch.setattr("app.main.engine", session.get_bind())
    app.dependency_overrides[get_db] = lambda: session
    try:
        with TestClient(app) as client:
            response = client.post("/devices", json={"name": "SRV-01", "ip_address": "10.0.0.3", "device_type": "server"})
            assert response.status_code == 201
            assert client.get("/analytics/devices").json()["online_devices"] == 1
            assert client.get("/devices").json()[0]["name"] == "SRV-01"
            assert "x-request-id" in response.headers
    finally:
        app.dependency_overrides.clear()