
import os
from datetime import datetime, timezone

from flask import Flask, jsonify

app = Flask(__name__)

# Application state for controlled testing
failure_mode = False

# Enable failure simulation only in testing environments
ENABLE_DEMO_ENDPOINTS = (
    os.getenv("ENABLE_DEMO_ENDPOINTS", "false").lower() == "true"
)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "application": "Automated DevOps Framework",
        "status": "running",
        "message": "Application is running successfully"
    }), 200


@app.route("/health", methods=["GET"])
def health_check():
    if failure_mode:
        return jsonify({
            "status": "unhealthy",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 500

    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


@app.route("/ready", methods=["GET"])
def readiness_check():
    if failure_mode:
        return jsonify({
            "status": "not_ready"
        }), 503

    return jsonify({
        "status": "ready"
    }), 200


@app.route("/demo/fail", methods=["POST"])
def simulate_failure():
    global failure_mode

    if not ENABLE_DEMO_ENDPOINTS:
        return jsonify({"error": "Disabled"}), 403

    failure_mode = True

    return jsonify({
        "message": "Failure simulation activated"
    }), 200


@app.route("/demo/recover", methods=["POST"])
def simulate_recovery():
    global failure_mode

    if not ENABLE_DEMO_ENDPOINTS:
        return jsonify({"error": "Disabled"}), 403

    failure_mode = False

    return jsonify({
        "message": "Failure simulation deactivated"
    }), 200


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=False
    )
