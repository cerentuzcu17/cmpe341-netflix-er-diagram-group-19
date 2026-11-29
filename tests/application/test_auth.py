import pytest

from app import auth, database

from .conftest import ADMIN, VIEWER, csrf_token_from, log_in, post, token

ADMIN_PAGES = ["/admin", "/admin/titles", "/admin/episodes", "/admin/genres", "/admin/genre-assignments",
               "/admin/accounts", "/admin/plans", "/admin/subscriptions", "/admin/reports"]
PROFILE_PAGES = ["/home", "/browse", "/titles/9", "/my-list", "/continue-watching", "/history", "/account"]


# Login and CSRF validation

def test_login_page_contains_csrf_token_and_notice(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert csrf_token_from(response.text)
    assert "never enter your real Netflix password" in response.text


def test_login_without_csrf_token_is_rejected(client):
    assert client.post("/login", data={"username": "user_demo", "password": "x"}).status_code == 403


@pytest.mark.parametrize("forged", ["ü", "Ğİ" * 20, "token-é"])
def test_login_with_non_ascii_csrf_token_is_rejected_not_an_error(client, forged):
    client.get("/login")  # Create a session token first
    response = client.post("/login", data={"username": "user_demo", "password": "x", "csrf_token": forged})
    assert response.status_code == 403


def test_login_with_empty_fields_fails(client):
    assert log_in(client, "", "").status_code == 400


def test_database_outage_shows_a_clear_message(client, monkeypatch):
    def unavailable(username):
        raise database.DatabaseUnavailable()

    monkeypatch.setattr(auth, "find_account_by_username", unavailable)
    response = log_in(client, *VIEWER)
    assert response.status_code == 503
    assert "database is not available" in response.text


# Demo accounts and sessions

def test_demo_user_logs_in_and_is_sent_to_profile_selection(app_client):
    response = log_in(app_client, *VIEWER)
    assert response.status_code == 303
    assert response.headers["location"] == "/profiles"
    page = app_client.get("/profiles").text
    assert "Who&#39;s watching?" in page
    assert all(name in page for name in ("Deniz", "Selin", "Kids"))


def test_demo_admin_logs_in_and_is_sent_to_dashboard(app_client):
    response = log_in(app_client, *ADMIN)
    assert response.headers["location"] == "/admin"
    assert app_client.get("/admin").status_code == 200


def test_wrong_password_fails(app_client):
    response = log_in(app_client, VIEWER[0], ADMIN[1])
    assert response.status_code == 401
    assert "Incorrect username or password." in response.text


def test_unknown_user_fails_with_the_same_message(app_client):
    response = log_in(app_client, "nobody_here", VIEWER[1])
    assert response.status_code == 401
    assert "Incorrect username or password." in response.text


def test_username_is_case_sensitive(app_client):
    assert log_in(app_client, "User_Demo", VIEWER[1]).status_code == 401


def test_session_cookie_flags(app_client):
    cookie = log_in(app_client, *VIEWER).headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "password" not in cookie


def test_logout_clears_the_session(app_client):
    log_in(app_client, *VIEWER)
    response = post(app_client, "/logout")
    assert response.headers["location"] == "/login"
    assert app_client.get("/profiles", follow_redirects=False).headers["location"] == "/login"


def test_logout_requires_csrf_token(app_client):
    log_in(app_client, *VIEWER)
    assert app_client.post("/logout", data={}).status_code == 403


def test_logout_with_non_ascii_csrf_token_is_rejected(app_client):
    log_in(app_client, *VIEWER)
    assert app_client.post("/logout", data={"csrf_token": "çıkış"}).status_code == 403
    assert app_client.get("/profiles").status_code == 200


# Authorization

@pytest.mark.parametrize("path", ADMIN_PAGES + PROFILE_PAGES + ["/profiles"])
def test_anonymous_user_is_redirected_to_login(app_client, path):
    response = app_client.get(path, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


@pytest.mark.parametrize("path", ADMIN_PAGES)
def test_standard_user_cannot_open_admin_pages(viewer, path):
    response = viewer.get(path)
    assert response.status_code == 403
    assert "only available to administrators" in response.text


@pytest.mark.parametrize("path", ["/admin/titles", "/admin/genres", "/admin/titles/9/delete",
                                  "/admin/plans/1/delete", "/admin/subscriptions"])
def test_standard_user_cannot_post_to_admin_routes(viewer, path):
    assert post(viewer, path, {"title_name": "X", "genre_name": "X"}).status_code == 403
    assert database.fetch_one("SELECT COUNT(*) AS n FROM content_title WHERE title_id = 9")["n"] == 1


@pytest.mark.parametrize("path", PROFILE_PAGES)
def test_profile_pages_need_a_selected_profile(app_client, path):
    log_in(app_client, *VIEWER)
    assert app_client.get(path, follow_redirects=False).headers["location"] == "/profiles"


def test_admin_post_without_csrf_token_is_rejected(admin):
    response = admin.post("/admin/genres", data={"genre_name": "Documentary"})
    assert response.status_code == 403
    assert database.fetch_one("SELECT COUNT(*) AS n FROM genre WHERE genre_name = 'Documentary'")["n"] == 0


def test_deleted_account_loses_access(viewer):
    database.execute("DELETE FROM account WHERE username = 'user_demo'")
    assert viewer.get("/home", follow_redirects=False).headers["location"] == "/login"


def test_role_change_takes_effect_immediately(admin):
    database.execute("UPDATE account SET role = 'user' WHERE username = 'admin_demo'")
    assert admin.get("/admin").status_code == 403


# Account and profile ownership

def test_profile_of_another_account_cannot_be_selected(app_client):
    log_in(app_client, *VIEWER)
    response = post(app_client, "/profiles/select", {"profile_id": "4"})  # Ece, account 3
    assert response.status_code == 404
    assert app_client.get("/home", follow_redirects=False).headers["location"] == "/profiles"


@pytest.mark.parametrize("action", ["edit", "delete"])
def test_profile_of_another_account_cannot_be_changed(viewer, action):
    response = post(viewer, f"/profiles/4/{action}", {"profile_name": "Taken", "max_age_restriction": "18"})
    assert response.status_code == 404
    row = database.fetch_one("SELECT profile_name FROM profile WHERE profile_id = 4")
    assert row == {"profile_name": "Ece"}
    assert viewer.get("/profiles/4/edit").status_code == 404


def test_profile_deleted_elsewhere_is_deselected(viewer):
    database.execute("DELETE FROM profile WHERE profile_id = 1")
    assert viewer.get("/home", follow_redirects=False).headers["location"] == "/profiles"


def test_private_pages_show_only_the_selected_profile(viewer):
    history = viewer.get("/history").text
    assert "Interstellar" in history  # Deniz
    assert "Aşk 101" not in history  # Selin
    assert "Dubai Bling" not in viewer.get("/my-list").text  # Another account


def test_csrf_token_changes_after_login(app_client):
    before = csrf_token_from(app_client.get("/login").text)
    log_in(app_client, *VIEWER)
    assert token(app_client) != before
