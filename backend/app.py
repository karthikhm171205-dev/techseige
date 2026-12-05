"""CareBridge Flask Application Factory."""

import os

from flask import Flask, jsonify, request
from flask_cors import CORS
from pymongo.errors import PyMongoError
from vercel.blob import BlobError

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
from database.blob_store import persist_blob_database, sync_blob_database
from database.connection import (
    DatabaseConfigurationError,
    get_database_name,
    get_storage_backend,
    is_database_configured,
)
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

    @app.before_request
    def _sync_blob_before_api():
        if (
            app.config.get("DB") is None
            and request.path.startswith("/api/")
            and request.path != "/api/health"
            and get_storage_backend() == "vercel_blob"
        ):
            sync_blob_database(get_database_name())

    @app.after_request
    def _persist_blob_after_mutation(response):
        if (
            app.config.get("DB") is None
            and request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and request.path.startswith("/api/")
            and response.status_code < 500
            and get_storage_backend() == "vercel_blob"
        ):
            persist_blob_database(get_database_name())
        return response

    @app.route("/api/health", methods=["GET"])
    def health():
        return (
            jsonify(
                {
                    "status": "ok",
                    "message": "CareBridge API is running",
                    "database_configured": is_database_configured(),
                    "storage_backend": get_storage_backend(),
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
    @app.errorhandler(BlobError)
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
