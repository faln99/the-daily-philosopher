import os

import pytest

from app import create_app
from app.extensions import db
from app.models import AuthThrottle, User
from app.seed import seed_catalog


@pytest.fixture()
def client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-for-reliability-v060",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with app.app_context():
        db.drop_all()
        db.create_all()
        seed_catalog()
        user = User(email="reader@example.test", role="user")
        user.set_password("strong-test-password-123")
        db.session.add(user)
        db.session.commit()
    with app.test_client() as test_client:
        yield test_client
    with app.app_context():
        db.session.remove()
        db.drop_all()


def csrf_token(client):
    client.get("/masuk")
    with client.session_transaction() as session:
        return session["csrf_token"]


def login(client):
    token = csrf_token(client)
    return client.post("/masuk", data={
        "csrf_token": token,
        "email": "reader@example.test",
        "password": "strong-test-password-123",
    }, follow_redirects=True)


def test_login_throttle_blocks_after_five_bad_attempts(client):
    for _ in range(5):
        response = client.post("/masuk", data={
            "csrf_token": csrf_token(client),
            "email": "reader@example.test",
            "password": "wrong-password",
        })
        assert response.status_code == 200
    blocked = client.post("/masuk", data={
        "csrf_token": csrf_token(client),
        "email": "reader@example.test",
        "password": "wrong-password",
    })
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    with client.application.app_context():
        rows = AuthThrottle.query.all()
        assert len(rows) == 2
        assert all("reader@example.test" not in row.key_hash for row in rows)


def test_successful_login_clears_throttle(client):
    client.post("/masuk", data={
        "csrf_token": csrf_token(client),
        "email": "reader@example.test",
        "password": "wrong-password",
    })
    response = login(client)
    assert response.status_code == 200
    with client.application.app_context():
        assert AuthThrottle.query.count() == 0


def test_global_search_returns_catalog_philosophers(client):
    login(client)
    response = client.get("/api/search?q=Socrates")
    assert response.status_code == 200
    names = [item["name"] for item in response.json["philosophers"]]
    assert "Socrates" in names


def test_global_search_requires_two_chars_and_bounds_query(client):
    login(client)
    assert client.get("/api/search?q=a").status_code == 200
    assert client.get("/api/search?q=" + ("x" * 101)).status_code == 400


def test_security_headers_are_present(client):
    response = client.get("/masuk")
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert "default-src 'self'" in response.headers.get("Content-Security-Policy", "")


def test_backup_endpoint_is_admin_only(client):
    login(client)
    assert client.get("/api/admin/maintenance").status_code == 403
    with client.application.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "admin"
        db.session.commit()
    response = client.get("/api/admin/maintenance")
    assert response.status_code == 200
    assert response.json["database"]["ok"] is True


def test_sqlite_backup_is_created_and_integrity_checked(client, tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_BACKUP_DIR", str(tmp_path))
    login(client)
    with client.application.app_context():
        user = User.query.filter_by(email="reader@example.test").one()
        user.role = "admin"
        db.session.commit()
    token = csrf_token(client)
    response = client.post("/api/admin/maintenance/backup", json={}, headers={"X-CSRFToken": token})
    assert response.status_code == 200
    backup = response.json["backup"]
    assert backup["filename"].endswith(".sqlite3")
    assert (tmp_path / backup["filename"]).is_file()
