
import importlib
import pytest

app_module = importlib.import_module("app.app")


@pytest.fixture
def client(monkeypatch):
    """Create a Flask test client with a clean application state."""

    monkeypatch.setattr(
        app_module,
        "ENABLE_DEMO_ENDPOINTS",
        True
    )

    monkeypatch.setattr(
        app_module,
        "failure_mode",
        False
    )

    with app_module.app.test_client() as test_client:
        yield test_client


def test_home_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json["status"] == "running"


def test_health_endpoint_healthy(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_readiness_endpoint(client):
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json["status"] == "ready"


def test_failure_simulation(client):
    failure_response = client.post("/demo/fail")

    assert failure_response.status_code == 200

    health_response = client.get("/health")

    assert health_response.status_code == 500
    assert health_response.json["status"] == "unhealthy"


def test_manual_recovery(client):
    client.post("/demo/fail")

    recovery_response = client.post("/demo/recover")

    assert recovery_response.status_code == 200

    health_response = client.get("/health")

    assert health_response.status_code == 200
    assert health_response.json["status"] == "healthy"


def test_failure_endpoint_disabled(client, monkeypatch):
    monkeypatch.setattr(
        app_module,
        "ENABLE_DEMO_ENDPOINTS",
        False
    )

    response = client.post("/demo/fail")

    assert response.status_code == 403
