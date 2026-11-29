import re

import pytest
from fastapi.testclient import TestClient

from app import database
from app.config import Settings
from app.main import create_app

ADMIN = ("admin_demo", "AdminDemo#2026")
VIEWER = ("user_demo", "UserDemo#2026")


def csrf_token_from(html):
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


@pytest.fixture
def client():
    return TestClient(create_app(Settings(secret_key="test-secret")))


@pytest.fixture
def app_client(database_url, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_URL", database_url)
    return TestClient(create_app(Settings(secret_key="test-secret")))


def log_in(client, username, password):
    data = {
        "username": username,
        "password": password,
        "csrf_token": csrf_token_from(client.get("/login").text)
    }
    return client.post("/login", data=data, follow_redirects=False)


def token(client):
    return csrf_token_from(client.get("/no-such-page").text)


def post(client, path, data=None):
    return client.post(path, data={**(data or {}), "csrf_token": token(client)},
                       follow_redirects=False)


@pytest.fixture
def admin(app_client):
    assert log_in(app_client, *ADMIN).status_code == 303
    return app_client


@pytest.fixture
def viewer(app_client):
    assert log_in(app_client, *VIEWER).status_code == 303
    assert post(app_client, "/profiles/select", {"profile_id": "1"}).headers["location"] == "/home"
    return app_client