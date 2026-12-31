"""Student Management System - application factory."""

import os
import secrets

from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

from . import auth, courses, db, enrolments, main, students

csrf = CSRFProtect()


def _flag(name: str, default: str = "false") -> bool:
    return os.environ.get(name, default).strip().lower() in {"1", "true", "yes"}


def _load_config(app: Flask) -> None:
    """Read every setting from environment variables, so no secret lives in the code."""
    production = os.environ.get("APP_ENV", "development") == "production"

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        ADMIN_USERNAME=os.environ.get("ADMIN_USERNAME", "admin"),
        ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD"),
        DATABASE_PATH=os.environ.get(
            "DATABASE_PATH", os.path.join(app.instance_path, "app.db")
        ),
        SEED_DEMO_DATA=_flag("SEED_DEMO_DATA", "true"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=_flag("COOKIE_SECURE"),
        # Baked into the image by the pipeline (see Dockerfile).
        APP_VERSION=os.environ.get("APP_VERSION", "dev"),
        GIT_COMMIT=os.environ.get("GIT_COMMIT", "unknown"),
        BUILT_BY=os.environ.get("BUILT_BY", "local"),
    )

    if production:
        missing = [k for k in ("SECRET_KEY", "ADMIN_PASSWORD") if not app.config[k]]
        if missing:
            # Stop here instead of running a public site with a guessable password.
            raise RuntimeError(f"Missing required settings: {', '.join(missing)}")
    else:
        app.config["SECRET_KEY"] = app.config["SECRET_KEY"] or secrets.token_hex(32)
        app.config["ADMIN_PASSWORD"] = app.config["ADMIN_PASSWORD"] or "admin"


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    _load_config(app)
    if test_config:
        app.config.update(test_config)

    # Azure App Service terminates HTTPS and forwards plain HTTP to the container.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    csrf.init_app(app)
    db.init_app(app)
    for module in (main, auth, students, courses, enrolments):
        app.register_blueprint(module.bp)

    @app.context_processor
    def build_info() -> dict:
        return {
            "app_version": app.config["APP_VERSION"],
            "built_by": app.config["BUILT_BY"],
        }

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", message="That page does not exist."), 404

    return app
