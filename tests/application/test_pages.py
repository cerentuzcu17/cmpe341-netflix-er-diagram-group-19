# General page tests

from app import database


def test_root_redirects_anonymous_user_to_login(client):
    assert client.get("/", follow_redirects=False).headers["location"] == "/login"


def test_unknown_page_shows_error_page(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert "This page does not exist." in response.text


def test_security_headers_are_set(client):
    headers = client.get("/login").headers
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"


def test_health_reports_unavailable_database(client, monkeypatch):
    monkeypatch.setattr(database, "is_available", lambda: False)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"


def test_footer_notice_is_shown(client):
   assert "CMPE341 · Atılım University · Group 19" in client.get("/login").text