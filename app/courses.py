"""Courses module: list, add, edit, delete, and a class roster per course."""

import sqlite3

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from .auth import login_required
from .db import get_db

bp = Blueprint("courses", __name__, url_prefix="/courses")


def _get_or_404(course_id: int) -> sqlite3.Row:
    row = get_db().execute(
        "SELECT * FROM courses WHERE id = ?", (course_id,)
    ).fetchone()
    if row is None:
        abort(404)
    return row


def _read_form() -> tuple[dict, str | None]:
    data = {
        field: request.form.get(field, "").strip()
        for field in ("code", "title", "credits", "capacity")
    }
    if not all(data.values()):
        return data, "All fields are required."
    try:
        credits, capacity = int(data["credits"]), int(data["capacity"])
    except ValueError:
        return data, "Credits and capacity must be whole numbers."
    if not 1 <= credits <= 6:
        return data, "Credits must be between 1 and 6."
    if not 1 <= capacity <= 500:
        return data, "Capacity must be between 1 and 500."
    return {**data, "credits": credits, "capacity": capacity}, None


@bp.get("/")
def index():
    rows = get_db().execute(
        """SELECT c.*, COUNT(e.id) AS enrolled
           FROM courses c LEFT JOIN enrolments e ON e.course_id = c.id
           GROUP BY c.id ORDER BY c.code"""
    ).fetchall()
    return render_template("courses/index.html", courses=rows)


@bp.get("/<int:course_id>")
def detail(course_id: int):
    course = _get_or_404(course_id)
    roster = get_db().execute(
        """SELECT s.id, s.roll_no, s.name, s.department, e.grade
           FROM enrolments e JOIN students s ON s.id = e.student_id
           WHERE e.course_id = ? ORDER BY s.roll_no""",
        (course_id,),
    ).fetchall()
    return render_template("courses/detail.html", course=course, roster=roster)


@bp.route("/new", methods=("GET", "POST"))
@login_required
def create():
    data = {}
    if request.method == "POST":
        data, error = _read_form()
        if error is None:
            db = get_db()
            try:
                db.execute(
                    "INSERT INTO courses (code, title, credits, capacity)"
                    " VALUES (:code, :title, :credits, :capacity)",
                    data,
                )
                db.commit()
            except sqlite3.IntegrityError:
                error = "That course code is already in use."
            else:
                flash(f"Added {data['title']}.", "success")
                return redirect(url_for("courses.index"))
        flash(error, "error")
    return render_template("courses/form.html", course=data, title="Add course")


@bp.route("/<int:course_id>/edit", methods=("GET", "POST"))
@login_required
def edit(course_id: int):
    data = dict(_get_or_404(course_id))
    if request.method == "POST":
        data, error = _read_form()
        if error is None:
            db = get_db()
            try:
                db.execute(
                    "UPDATE courses SET code = :code, title = :title,"
                    " credits = :credits, capacity = :capacity WHERE id = :id",
                    {**data, "id": course_id},
                )
                db.commit()
            except sqlite3.IntegrityError:
                error = "That course code is already in use."
            else:
                flash("Course updated.", "success")
                return redirect(url_for("courses.detail", course_id=course_id))
        flash(error, "error")
    return render_template("courses/form.html", course=data, title="Edit course")


@bp.post("/<int:course_id>/delete")
@login_required
def delete(course_id: int):
    course = _get_or_404(course_id)
    db = get_db()
    db.execute("DELETE FROM courses WHERE id = ?", (course_id,))
    db.commit()
    flash(f"Deleted {course['title']}.", "success")
    return redirect(url_for("courses.index"))
