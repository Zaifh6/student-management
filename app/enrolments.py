"""Enrolments module: enrol a student, record a grade, withdraw."""

from flask import Blueprint, abort, flash, redirect, request, url_for

from .auth import login_required
from .db import get_db
from .grades import GRADE_POINTS

bp = Blueprint("enrolments", __name__, url_prefix="/enrolments")


def _get_or_404(enrolment_id: int):
    row = get_db().execute(
        "SELECT * FROM enrolments WHERE id = ?", (enrolment_id,)
    ).fetchone()
    if row is None:
        abort(404)
    return row


def _back_to(student_id: int):
    return redirect(url_for("students.detail", student_id=student_id))


@bp.post("/")
@login_required
def create():
    student_id = request.form.get("student_id", type=int)
    course_id = request.form.get("course_id", type=int)
    db = get_db()
    student = db.execute(
        "SELECT id FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    course = db.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
    if student is None or course is None:
        abort(404)

    # One statement checks for a free seat and inserts, so two requests cannot
    # both take the last seat.
    cursor = db.execute(
        """INSERT OR IGNORE INTO enrolments (student_id, course_id)
           SELECT :student, :course
           WHERE (SELECT COUNT(*) FROM enrolments WHERE course_id = :course) < :capacity""",
        {"student": student_id, "course": course_id, "capacity": course["capacity"]},
    )
    db.commit()
    if cursor.rowcount:
        flash(f"Enrolled in {course['title']}.", "success")
    else:
        flash(f"{course['title']} is full, or already on this transcript.", "error")
    return _back_to(student_id)


@bp.post("/<int:enrolment_id>/grade")
@login_required
def grade(enrolment_id: int):
    enrolment = _get_or_404(enrolment_id)
    value = request.form.get("grade", "")
    if value and value not in GRADE_POINTS:
        flash("Choose a grade from the list.", "error")
        return _back_to(enrolment["student_id"])
    db = get_db()
    db.execute(
        "UPDATE enrolments SET grade = ? WHERE id = ?", (value or None, enrolment_id)
    )
    db.commit()
    flash("Grade saved.", "success")
    return _back_to(enrolment["student_id"])


@bp.post("/<int:enrolment_id>/delete")
@login_required
def delete(enrolment_id: int):
    enrolment = _get_or_404(enrolment_id)
    db = get_db()
    db.execute("DELETE FROM enrolments WHERE id = ?", (enrolment_id,))
    db.commit()
    flash("Withdrawn from the course.", "success")
    return _back_to(enrolment["student_id"])
