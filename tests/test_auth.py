import pytest


def test_wrong_password_is_rejected(client):
    response = client.post("/login", data={"username": "admin", "password": "nope"})
    assert response.status_code == 401


def test_sign_in_and_out(admin):
    assert b"Sign out" in admin.get("/").data
    admin.post("/logout")
    assert b"Sign out" not in admin.get("/").data


@pytest.mark.parametrize(
    "path",
    [
        "/students/new",
        "/students/1/edit",
        "/students/1/delete",
        "/courses/new",
        "/courses/1/edit",
        "/courses/1/delete",
        "/enrolments/",
        "/enrolments/1/grade",
        "/enrolments/1/delete",
    ],
)
def test_visitors_cannot_change_data(client, path):
    response = client.post(path)
    assert response.status_code == 302
    assert response.location == "/login"
