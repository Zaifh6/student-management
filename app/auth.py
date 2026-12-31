"""Sign-in. Anyone can read; only the administrator can change data."""

import functools
import hmac

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

bp = Blueprint("auth", __name__)


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            flash("Please sign in to make changes.", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def _matches(given: str, expected: str) -> bool:
    """Compare in constant time so response time reveals nothing."""
    return hmac.compare_digest(given.encode(), expected.encode())


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        user_ok = _matches(
            request.form.get("username", ""), current_app.config["ADMIN_USERNAME"]
        )
        password_ok = _matches(
            request.form.get("password", ""), current_app.config["ADMIN_PASSWORD"]
        )
        if user_ok and password_ok:
            session.clear()
            session["admin"] = True
            flash("Signed in.", "success")
            return redirect(url_for("main.dashboard"))
        current_app.logger.warning("Failed sign-in attempt")
        flash("Wrong username or password.", "error")
        return render_template("login.html"), 401
    return render_template("login.html")


@bp.post("/logout")
def logout():
    session.clear()
    flash("Signed out.", "success")
    return redirect(url_for("main.dashboard"))
