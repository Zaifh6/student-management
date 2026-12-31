"""Students module: list, search, add, edit, delete, and a transcript per student."""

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
from .grades import GRADE_POINTS, calculate_gpa

bp = Blueprint("students", __name__, url_prefix="/students")

FIELDS = ("roll_no", "name", "email", "department")


def _get_or_404(student_id: int) -> sqlite3.Row:
    row = get_db().execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    if row is None:
        abort(404)
    return row


def _read_form() -> tuple[dict, str | None]:
    data = {field: request.form.get(field, "").strip() for field in FIELDS}
    if not all(data.values()):
        return data, "All fields are required."
    if "@" not in data["email"]:
        return data, "Enter a valid email address."
    return data, None


@bp.get("/")
def index():
    search = request.args.get("q", "").strip()
    pattern = f"%{search}%"
    rows = get_db().execute(
        """SELECT * FROM students
           WHERE name LIKE ? OR roll_no LIKE ? OR department LIKE ?
           ORDER BY roll_no""",
        (pattern, pattern, pattern),
    ).fetchall()
    return render_template("students/index.html", students=rows, search=search)


@bp.get("/<int:student_id>")
def detail(student_id: int):
    student = _get_or_404(student_id)
    db = get_db()
    transcript = db.execute(
        """SELECT e.id, e.grade, c.code, c.title, c.credits
           FROM enrolments e JOIN courses c ON c.id = e.course_id
           WHERE e.student_id = ? ORDER BY c.code""",
        (student_id,),
    ).fetchall()
    available = db.execute(
        """SELECT id, code, title FROM courses
           WHERE id NOT IN (SELECT course_id FROM enrolments WHERE student_id = ?)
           ORDER BY code""",
        (student_id,),
    ).fetchall()
    return render_template(
        "students/detail.html",
        student=student,
        transcript=transcript,
        available=available,
        gpa=calculate_gpa((row["grade"], row["credits"]) for row in transcript),
        grades=GRADE_POINTS,
    )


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
                    "INSERT INTO students (roll_no, name, email, department)"
                    " VALUES (:roll_no, :name, :email, :department)",
                    data,
                )
                db.commit()
            except sqlite3.IntegrityError:
                error = "That roll number or email is already in use."
            else:
                flash(f"Added {data['name']}.", "success")
                return redirect(url_for("students.index"))
        flash(error, "error")
    return render_template("students/form.html", student=data, title="Add student")


@bp.route("/<int:student_id>/edit", methods=("GET", "POST"))
@login_required
def edit(student_id: int):
    data = dict(_get_or_404(student_id))
    if request.method == "POST":
        data, error = _read_form()
        if error is None:
            db = get_db()
            try:
                db.execute(
                    "UPDATE students SET roll_no = :roll_no, name = :name,"
                    " email = :email, department = :department WHERE id = :id",
                    {**data, "id": student_id},
                )
                db.commit()
            except sqlite3.IntegrityError:
                error = "That roll number or email is already in use."
            else:
                flash("Student updated.", "success")
                return redirect(url_for("students.detail", student_id=student_id))
        flash(error, "error")
    return render_template("students/form.html", student=data, title="Edit student")


@bp.post("/<int:student_id>/delete")
@login_required
def delete(student_id: int):
    student = _get_or_404(student_id)
    db = get_db()
    db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    flash(f"Deleted {student['name']}.", "success")
    return redirect(url_for("students.index"))
