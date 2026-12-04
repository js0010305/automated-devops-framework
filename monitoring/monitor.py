
import logging
import time
import requests

from monitoring.recovery import recover_application


HEALTH_URL = "http://localhost:5000/health"

CHECK_INTERVAL = 5
FAILURE_THRESHOLD = 3
REQUEST_TIMEOUT = 3


logging.basicConfig(
    filename="logs/monitor.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def check_application_health():
    """Check application health through its HTTP endpoint."""

    try:
        response = requests.get(
            HEALTH_URL,
            timeout=REQUEST_TIMEOUT
        )

        if response.status_code == 200:
            logger.info("Application is healthy")
            return True

        logger.warning(
            "Application unhealthy. HTTP status: %s",
            response.status_code
        )

        return False

    except requests.RequestException as error:
        logger.error("Health check failed: %s", error)
        return False


def monitor_application():
    """Continuously monitor and recover the application."""

    consecutive_failures = 0

    logger.info("Monitoring controller started")

    while True:

        if check_application_health():

            consecutive_failures = 0

            print("Application status: HEALTHY")

        else:

            consecutive_failures += 1

            print(
                f"Application failure detected: "
                f"{consecutive_failures}/{FAILURE_THRESHOLD}"
            )

        if consecutive_failures >= FAILURE_THRESHOLD:

            logger.error("Failure threshold reached")

            print("Starting automated recovery...")

            recovery_success = recover_application()

            if recovery_success:

                print("Application recovered successfully")

            else:

                print("Application recovery failed")

            consecutive_failures = 0

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    monitor_application()
