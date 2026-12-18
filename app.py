# =============================================================
#  JSP – Job Spectrum Platform
#  app.py  –  Application factory
#
#  Run with:
#      flask --app app run --debug
#  or:
#      python app.py
# =============================================================

import os
from flask import Flask, render_template


def create_app(config_object="config.Config") -> Flask:
    """
    Application factory.  Import and call this in tests or
    with `flask --app app` on the CLI.
    """
    app = Flask(__name__, static_folder="static", template_folder="templates")

    # ── Load configuration ────────────────────────────────────
    app.config.from_object(config_object)

    # ── Initialise extensions ─────────────────────────────────
    from models import db
    db.init_app(app)

    from utils.auth_helpers import login_manager
    login_manager.init_app(app)

    # ── Register blueprints ───────────────────────────────────
    from routes.auth import auth
    app.register_blueprint(auth)

    # Blueprints for seeker, employer, admin are registered here
    # as they are completed in later stages:
    
    from routes.seeker   import seeker
    app.register_blueprint(seeker)

    from routes.employer import employer
    app.register_blueprint(employer)

    from routes.admin    import admin_bp
    app.register_blueprint(admin_bp)

    # ── Temporary landing route (replaced in Stage 5) ─────────
    from flask import Blueprint
    main_bp = Blueprint("main", __name__)

    @main_bp.route("/")
    def landing():
        return render_template(
        "landing.html",
        total_jobs="A",
        total_companies="B",
        total_seekers="C",
        platform_rating="D"
     )

    app.register_blueprint(main_bp)

    # ── Create upload directories ──────────────────────────────
    for subfolder in ("resumes", "photos", "transcripts", "logos"):
        path = os.path.join(app.static_folder, "uploads", subfolder)
        os.makedirs(path, exist_ok=True)

    # ── Global error handlers ─────────────────────────────────
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    return app


# ── Direct execution ──────────────────────────────────────────
app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)