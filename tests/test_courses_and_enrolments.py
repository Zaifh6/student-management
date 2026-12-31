import pytest

from app.grades import calculate_gpa

NEW = {"code": "AI-500", "title": "Artificial Intelligence", "credits": "3", "capacity": "1"}


@pytest.mark.parametrize(
    ("results", "expected"),
    [
        ([("A", 3), ("B", 3)], 3.5),
        ([("A", 3), ("B+", 4)], 3.6),  # weighted: (12 + 13.2) / 7
        ([("A", 3), (None, 4)], 4.0),  # ungraded courses do not count
        ([("F", 3)], 0.0),
        ([(None, 3)], None),
        ([], None),
    ],
)
def test_gpa(results, expected):
    assert calculate_gpa(results) == expected


def test_transcript_shows_gpa(client):
    assert b"3.60" in client.get("/students/1").data


def test_add_course(admin):
    page = admin.post("/courses/new", data=NEW, follow_redirects=True).data
    assert b"Artificial Intelligence" in page


@pytest.mark.parametrize("change", [{"credits": "9"}, {"capacity": "0"}, {"credits": "x"}])
def test_invalid_course_is_rejected(admin, change):
    admin.post("/courses/new", data={**NEW, **change})
    assert b"AI-500" not in admin.get("/courses/").data


def test_a_full_course_takes_no_more_students(admin):
    admin.post("/courses/new", data=NEW)
    first = admin.post(
        "/enrolments/", data={"student_id": 1, "course_id": 4}, follow_redirects=True
    )
    second = admin.post(
        "/enrolments/", data={"student_id": 2, "course_id": 4}, follow_redirects=True
    )
    assert b"Enrolled in Artificial Intelligence." in first.data
    assert b"is full" in second.data
    assert b"1 of 1 seats taken" in admin.get("/courses/4").data


def test_grade_and_withdraw(admin):
    page = admin.post("/enrolments/3/grade", data={"grade": "A-"}, follow_redirects=True)
    assert b"3.70" in page.data
    admin.post("/enrolments/3/delete")
    assert b"Not enrolled in any course yet." in admin.get("/students/2").data


def test_unknown_grade_is_rejected(admin):
    page = admin.post("/enrolments/3/grade", data={"grade": "Z"}, follow_redirects=True)
    assert b"Choose a grade from the list." in page.data
