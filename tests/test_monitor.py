
import subprocess
import json

from monitoring import monitor, recovery


def test_health_check_success(monkeypatch):
    class MockResponse:
        status_code = 200

    monkeypatch.setattr(
        monitor.requests,
        "get",
        lambda *args, **kwargs: MockResponse()
    )

    assert monitor.check_application_health() is True


def test_health_check_failure(monkeypatch):
    class MockResponse:
        status_code = 500

    monkeypatch.setattr(
        monitor.requests,
        "get",
        lambda *args, **kwargs: MockResponse()
    )

    assert monitor.check_application_health() is False


def test_health_check_connection_error(monkeypatch):
    def raise_error(*args, **kwargs):
        raise monitor.requests.ConnectionError("Connection failed")

    monkeypatch.setattr(
        monitor.requests,
        "get",
        raise_error
    )

    assert monitor.check_application_health() is False


def test_recovery_success(monkeypatch, tmp_path):
    monkeypatch.setattr(
        recovery,
        "LOG_DIRECTORY",
        tmp_path
    )

    monkeypatch.setattr(
        recovery,
        "INCIDENT_FILE",
        tmp_path / "incidents.json"
    )

    mock_result = subprocess.CompletedProcess(
        args=["docker", "compose", "restart", "web"],
        returncode=0,
        stdout="Restart successful",
        stderr=""
    )

    monkeypatch.setattr(
        recovery.subprocess,
        "run",
        lambda *args, **kwargs: mock_result
    )

    monkeypatch.setattr(
        recovery,
        "verify_application_health",
        lambda: True
    )

    result = recovery.recover_application()

    assert result is True

    with (tmp_path / "incidents.json").open() as file:
        incidents = json.load(file)

    assert incidents[0]["recovery_status"] == "successful"
    assert incidents[0]["final_health"] == "healthy"


def test_recovery_command_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(
        recovery,
        "LOG_DIRECTORY",
        tmp_path
    )

    monkeypatch.setattr(
        recovery,
        "INCIDENT_FILE",
        tmp_path / "incidents.json"
    )

    mock_result = subprocess.CompletedProcess(
        args=["docker", "compose", "restart", "web"],
        returncode=1,
        stdout="",
        stderr="Docker restart failed"
    )

    monkeypatch.setattr(
        recovery.subprocess,
        "run",
        lambda *args, **kwargs: mock_result
    )

    result = recovery.recover_application()

    assert result is False

    with (tmp_path / "incidents.json").open() as file:
        incidents = json.load(file)

    assert incidents[0]["recovery_status"] == "failed"
    assert incidents[0]["final_health"] == "unhealthy"
