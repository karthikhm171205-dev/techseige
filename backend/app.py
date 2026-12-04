"""CareBridge Flask Application Factory"""

import os
from flask import Flask, jsonify
from flask_cors import CORS


def create_app(test_config=None):
    """Application factory pattern for CareBridge backend."""
    app = Flask(__name__)
    app.config["STRICT_SLASHES"] = False

    # Configuration
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
    app.config["MONGODB_URI"] = os.getenv("MONGODB_URI", "mongodb://localhost:27017/carebridge")
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", "3600"))

    # CORS configuration - allow all origins for development
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Ensure instance folder exists
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    # Register blueprints
    register_blueprints(app)

    # Health check endpoint
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "message": "CareBridge API is running"}), 200

    # Generic error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "not_found", "message": "Resource not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"error": "method_not_allowed", "message": "Method not allowed on this route"}), 405

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({"error": "internal_error", "message": "Internal server error"}), 500

    return app


def register_blueprints(app):
    """Register all API blueprints."""
    from .api.auth import auth_bp
    from .api.patients import patients_bp
    from .api.caregivers import caregivers_bp
    from .api.medications import medications_bp
    from .api.appointments import appointments_bp
    from .api.care_plans import care_plans_bp
    from .api.notifications import notifications_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth", strict_slashes=False)
    app.register_blueprint(patients_bp, url_prefix="/api/patients", strict_slashes=False)
    app.register_blueprint(caregivers_bp, url_prefix="/api/caregivers", strict_slashes=False)
    app.register_blueprint(medications_bp, url_prefix="/api/medications", strict_slashes=False)
    app.register_blueprint(appointments_bp, url_prefix="/api/appointments", strict_slashes=False)
    app.register_blueprint(care_plans_bp, url_prefix="/api/care-plans", strict_slashes=False)
    app.register_blueprint(notifications_bp, url_prefix="/api/notifications", strict_slashes=False)


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)