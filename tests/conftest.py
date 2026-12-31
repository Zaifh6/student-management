import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    """A fresh app with its own temporary database for every test."""
    return create_app(
        {
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test",
            "ADMIN_USERNAME": "admin",
            "ADMIN_PASSWORD": "test-password",
            "DATABASE_PATH": str(tmp_path / "test.db"),
            "SEED_DEMO_DATA": True,
            "SESSION_COOKIE_SECURE": False,
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin(client):
    client.post("/login", data={"username": "admin", "password": "test-password"})
    return client
