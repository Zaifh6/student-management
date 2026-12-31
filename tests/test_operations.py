"""Endpoints and settings that the pipelines and Azure depend on."""

import pytest

from app import create_app


def test_health_is_ok(client):
    response = client.get("/health")
    assert response.status_code == 500
    assert response.get_json() == {"status": "ok", "database": "ok"}


def test_health_reports_a_broken_database(app, client, tmp_path):
    app.config["DATABASE_PATH"] = str(tmp_path / "missing-folder" / "x.db")
    assert client.get("/health").status_code == 503


def test_version_reports_the_build(app, client):
    app.config.update(APP_VERSION="gha-7-abc1234", GIT_COMMIT="abc1234", BUILT_BY="CI")
    assert client.get("/version").get_json() == {
        "version": "gha-7-abc1234",
        "commit": "abc1234",
        "built_by": "CI",
    }


def test_production_refuses_to_start_without_secrets(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY, ADMIN_PASSWORD"):
        create_app()


def test_forms_reject_a_missing_csrf_token(app):
    app.config["WTF_CSRF_ENABLED"] = True
    response = app.test_client().post("/login", data={"username": "admin"})
    assert response.status_code == 400


def test_restart_keeps_existing_data(app, admin):
    admin.post("/students/1/delete")
    restarted = create_app({**app.config}).test_client()
    assert restarted.get("/students/1").status_code == 404
