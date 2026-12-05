"""CareBridge Flask Application Factory."""

import os

from flask import Flask, jsonify
from flask_cors import CORS
from pymongo.errors import PyMongoError

from api.appointments import appointments_bp
from api.assistant import assistant_bp
from api.auth import auth_bp
from api.care_plans import care_plans_bp
from api.caregivers import caregivers_bp
from api.medications import medications_bp
from api.notifications import notifications_bp
from api.patients import patients_bp
from api.reports import reports_bp
from api.uploads import uploads_bp
from database.connection import DatabaseConfigurationError
from security import init_security


def create_app(test_config=None):
    """Application factory pattern for the CareBridge backend."""
    app = Flask(__name__)
    app.config["STRICT_SLASHES"] = False

    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRES", "3600")
    )

    if test_config:
        app.config.update(test_config)

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    init_security(app)
    register_blueprints(app)

    @app.route("/api/health", methods=["GET"])
    def health():
        return (
            jsonify(
                {
                    "status": "ok",
                    "message": "CareBridge API is running",
                    "database_configured": bool(
                        os.getenv("MONGO_URI") or os.getenv("MONGODB_URI")
                    ),
                }
            ),
            200,
        )

    @app.errorhandler(400)
    def bad_request(_error):
        return jsonify({"error": "bad_request", "message": "Bad request"}), 400

    @app.errorhandler(401)
    def unauthorized(_error):
        return jsonify(
            {"error": "unauthorized", "message": "Authentication required"}
        ), 401

    @app.errorhandler(403)
    def forbidden(_error):
        return jsonify(
            {"error": "forbidden", "message": "You do not have access to this resource"}
        ), 403

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "not_found", "message": "Resource not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify(
            {"error": "method_not_allowed", "message": "Method not allowed on this route"}
        ), 405

    @app.errorhandler(409)
    def conflict(_error):
        return jsonify({"error": "conflict", "message": "Resource conflict"}), 409

    @app.errorhandler(DatabaseConfigurationError)
    @app.errorhandler(PyMongoError)
    def database_unavailable(_error):
        return (
            jsonify(
                {
                    "error": "database_unavailable",
                    "message": (
                        "Database is not configured or unreachable. "
                        "Set a valid MONGO_URI in your server environment variables."
                    ),
                }
            ),
            503,
        )

    @app.errorhandler(500)
    def internal_error(_error):
        return jsonify(
            {"error": "internal_error", "message": "Internal server error"}
        ), 500

    return app


def register_blueprints(app):
    """Register all API blueprints."""
    app.register_blueprint(auth_bp, url_prefix="/api/auth", strict_slashes=False)
    app.register_blueprint(patients_bp, url_prefix="/api/patients", strict_slashes=False)
    app.register_blueprint(
        caregivers_bp, url_prefix="/api/caregivers", strict_slashes=False
    )
    app.register_blueprint(
        medications_bp, url_prefix="/api/medications", strict_slashes=False
    )
    app.register_blueprint(
        appointments_bp, url_prefix="/api/appointments", strict_slashes=False
    )
    app.register_blueprint(
        care_plans_bp, url_prefix="/api/care-plans", strict_slashes=False
    )
    app.register_blueprint(
        notifications_bp, url_prefix="/api/notifications", strict_slashes=False
    )
    app.register_blueprint(reports_bp, url_prefix="/api/reports", strict_slashes=False)
    app.register_blueprint(uploads_bp, url_prefix="/api/uploads", strict_slashes=False)
    app.register_blueprint(
        assistant_bp, url_prefix="/api/assistant", strict_slashes=False
    )


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
