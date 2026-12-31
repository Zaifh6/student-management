"""SQLite access: one connection per request, schema and demo data on first start."""

import os
import sqlite3

from flask import Flask, current_app, g

DEMO_STUDENTS = [
    ("CS-101", "Amina Yusuf", "amina.yusuf@example.edu", "Computer Science"),
    ("CS-102", "Daniel Okafor", "daniel.okafor@example.edu", "Computer Science"),
    ("SE-201", "Mei Lin", "mei.lin@example.edu", "Software Engineering"),
    ("IT-301", "Sofia Marin", "sofia.marin@example.edu", "Information Technology"),
]
DEMO_COURSES = [
    ("CC-401", "Cloud Computing", 3, 40),
    ("SE-310", "Software Engineering", 3, 35),
    ("DB-220", "Database Systems", 4, 30),
]
# (student index, course index, grade)
DEMO_ENROLMENTS = [
    (0, 0, "A"), (0, 2, "B+"), (1, 0, None), (2, 1, "A-"), (2, 0, "B"), (3, 2, None),
]


def connect(path: str) -> sqlite3.Connection:
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_error=None) -> None:
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def _seed(connection: sqlite3.Connection) -> None:
    if connection.execute("SELECT COUNT(*) FROM students").fetchone()[0]:
        return
    insert = connection.execute
    student_ids = [
        insert(
            "INSERT INTO students (roll_no, name, email, department) VALUES (?, ?, ?, ?)",
            row,
        ).lastrowid
        for row in DEMO_STUDENTS
    ]
    course_ids = [
        insert(
            "INSERT INTO courses (code, title, credits, capacity) VALUES (?, ?, ?, ?)",
            row,
        ).lastrowid
        for row in DEMO_COURSES
    ]
    for student, course, grade in DEMO_ENROLMENTS:
        insert(
            "INSERT INTO enrolments (student_id, course_id, grade) VALUES (?, ?, ?)",
            (student_ids[student], course_ids[course], grade),
        )


def init_app(app: Flask) -> None:
    path = app.config["DATABASE_PATH"]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    connection = connect(path)
    try:
        with app.open_resource("schema.sql", "r") as schema:
            connection.executescript(schema.read())
        if app.config["SEED_DEMO_DATA"]:
            _seed(connection)
        connection.commit()
    finally:
        connection.close()

    app.teardown_appcontext(close_db)
