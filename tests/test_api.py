import os

from fastapi.testclient import TestClient

from app.main import app


def create_client() -> TestClient:
    os.environ["ENABLE_SIMULATOR"] = "false"
    return TestClient(app)


def test_root_endpoint() -> None:
    with create_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "Smart Home Sensor Monitoring System"
    assert data["docs"] == "/docs"


def test_health_endpoint() -> None:
    with create_client() as client:
        response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] in {"ok", "degraded"}
    assert data["active_workers"] >= 0


def test_ingest_and_read_back() -> None:
    payload = {
        "sensor_id": "temp-test-01",
        "sensor_type": "temperature",
        "value": 27.5,
    }

    with create_client() as client:
        ingest = client.post("/ingest", json=payload)
        assert ingest.status_code == 200
        assert ingest.json()["status"] == "queued"

        readings = client.get("/sensors/temp-test-01/readings?limit=10")

    assert readings.status_code == 200
    assert isinstance(readings.json(), list)


def test_alerts_endpoint_shape() -> None:
    with create_client() as client:
        response = client.get("/alerts?limit=5")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
