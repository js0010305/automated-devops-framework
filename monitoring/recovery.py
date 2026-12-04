
import json
import logging
import subprocess
import time

from datetime import datetime, timezone
from pathlib import Path

import requests


PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_DIRECTORY = PROJECT_ROOT / "logs"
INCIDENT_FILE = LOG_DIRECTORY / "incidents.json"

HEALTH_URL = "http://localhost:5000/health"

RECOVERY_TIMEOUT = 45
VERIFICATION_INTERVAL = 2

logger = logging.getLogger(__name__)


def record_incident(status, final_health):
    """Save the recovery outcome in a JSON incident file."""

    LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)

    incident = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": "application_failure",
        "recovery_action": "docker_compose_restart",
        "recovery_status": status,
        "final_health": final_health
    }

    incidents = []

    if INCIDENT_FILE.exists():
        try:
            with INCIDENT_FILE.open("r", encoding="utf-8") as file:
                incidents = json.load(file)

            if not isinstance(incidents, list):
                incidents = []

        except (json.JSONDecodeError, OSError):
            incidents = []

    incidents.append(incident)

    with INCIDENT_FILE.open("w", encoding="utf-8") as file:
        json.dump(incidents, file, indent=4)


def verify_application_health():
    """Check whether the application has recovered."""

    try:
        response = requests.get(
            HEALTH_URL,
            timeout=3
        )

        return response.status_code == 200

    except requests.RequestException:
        return False


def recover_application():
    """Restart the Docker application and verify recovery."""

    logger.warning("Starting automated recovery")

    try:
        result = subprocess.run(
            ["docker", "compose", "restart", "web"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=30,
            check=False
        )

        if result.returncode != 0:
            logger.error(
                "Docker restart failed: %s",
                result.stderr
            )

            record_incident("failed", "unhealthy")
            return False

        logger.info("Docker container restart completed")

    except (subprocess.SubprocessError, OSError) as error:
        logger.exception("Recovery command failed: %s", error)

        record_incident("failed", "unhealthy")
        return False

    start_time = time.monotonic()

    while time.monotonic() - start_time < RECOVERY_TIMEOUT:

        if verify_application_health():
            logger.info("Application recovery successful")

            record_incident("successful", "healthy")
            return True

        time.sleep(VERIFICATION_INTERVAL)

    logger.error("Application recovery verification timed out")

    record_incident("failed", "unhealthy")
    return False
