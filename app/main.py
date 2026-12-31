"""Dashboard, plus the two endpoints the pipelines and Azure use: /health and /version."""

import sqlite3

from flask import Blueprint, current_app, jsonify, render_template

from .db import get_db

bp = Blueprint("main", __name__)


@bp.get("/")
def dashboard():
    db = get_db()
    totals = db.execute(
        """SELECT (SELECT COUNT(*) FROM students)   AS students,
                  (SELECT COUNT(*) FROM courses)    AS courses,
                  (SELECT COUNT(*) FROM enrolments) AS enrolments,
                  (SELECT COUNT(*) FROM enrolments WHERE grade IS NULL) AS ungraded"""
    ).fetchone()
    courses = db.execute(
        """SELECT c.id, c.code, c.title, c.capacity, COUNT(e.id) AS enrolled
           FROM courses c LEFT JOIN enrolments e ON e.course_id = c.id
           GROUP BY c.id ORDER BY enrolled DESC, c.code LIMIT 5"""
    ).fetchall()
    return render_template("dashboard.html", totals=totals, courses=courses)


@bp.get("/health")
def health():
    """200 when the app and its database work, 503 when they do not."""
    try:
        get_db().execute("SELECT 1 FROM students LIMIT 1")
    except sqlite3.Error:
        current_app.logger.exception("Health check failed")
        return jsonify(status="error", database="unavailable"), 503
    return jsonify(status="ok", database="ok")


@bp.get("/version")
def version():
    """Which build is live. The pipelines read this to confirm a deployment."""
    return jsonify(
        version=current_app.config["APP_VERSION"],
        commit=current_app.config["GIT_COMMIT"],
        built_by=current_app.config["BUILT_BY"],
    )
