import pytest

from app.database import fetch_one

from .conftest import post

ADMIN_PAGES = ["/admin", "/admin/titles", "/admin/titles?edit=9", "/admin/episodes", "/admin/episodes?series=9",
               "/admin/episodes?edit=14", "/admin/genres", "/admin/genres?edit=1", "/admin/genre-assignments",
               "/admin/accounts", "/admin/plans", "/admin/plans?edit=1", "/admin/subscriptions",
               "/admin/subscriptions?edit=1", "/admin/reports"]

NEW_MOVIE = {"title_name": "Yeni Film", "description": "A short test film.", "content_type": "movie",
             "release_year": "2026", "age_restriction": "13", "movie_duration_seconds": "5400"}


def flash_after(client, response):
    return client.get(response.headers["location"]).text


@pytest.mark.parametrize("path", ADMIN_PAGES)
def test_admin_pages_render(admin, path):
    assert admin.get(path).status_code == 200


def test_dashboard_counts_come_from_the_database(admin):
    page = admin.get("/admin").text
    assert "<dd>38</dd>" in page and "<dd>41</dd>" in page


def test_accounts_page_never_shows_password_hashes(admin):
    page = admin.get("/admin/accounts").text
    assert "user_demo@example.com" in page
    assert "argon2" not in page


# Titles

def test_title_create_update_delete(admin):
    response = post(admin, "/admin/titles", NEW_MOVIE)
    assert "Yeni Film was added." in flash_after(admin, response)
    title = fetch_one("SELECT * FROM content_title WHERE title_name = 'Yeni Film'")
    assert title["movie_duration_seconds"] == 5400 and title["age_restriction"] == 13
    assert title["title_id"] == 39  # SERIAL continues after the seed

    post(admin, f"/admin/titles/{title['title_id']}/edit", {**NEW_MOVIE, "title_name": "Yeni Film 2", "release_year": "2025"})
    assert fetch_one("SELECT title_name, release_year FROM content_title WHERE title_id = 39") == {
        "title_name": "Yeni Film 2", "release_year": 2025}

    post(admin, "/admin/titles/39/delete")
    assert fetch_one("SELECT 1 FROM content_title WHERE title_id = 39") is None


@pytest.mark.parametrize("change", [{"content_type": "series", "movie_duration_seconds": "600"},
                                    {"movie_duration_seconds": ""},
                                    {"age_restriction": "12"},
                                    {"release_year": "abc"},
                                    {"title_name": "  "}])
def test_invalid_title_is_rejected(admin, change):
    data = {**NEW_MOVIE, **change}
    response = post(admin, "/admin/titles", data)
    assert 'notice-error' in flash_after(admin, response)
    assert fetch_one("SELECT COUNT(*) AS n FROM content_title")["n"] == 38


def test_type_change_of_watched_title_shows_trigger_message(admin):
    data = {**NEW_MOVIE, "title_name": "Dark", "content_type": "movie", "movie_duration_seconds": "3000",
            "age_restriction": "16", "release_year": "2017"}
    response = post(admin, "/admin/titles/9/edit", data)
    assert "content type cannot change" in flash_after(admin, response)
    assert fetch_one("SELECT content_type FROM content_title WHERE title_id = 9")["content_type"] == "series"


def test_shortening_a_watched_movie_is_refused(admin):
    title = fetch_one("SELECT * FROM content_title WHERE title_id = 36")
    data = {**NEW_MOVIE, "title_name": title["title_name"], "description": title["description"],
            "release_year": "2014", "age_restriction": "13", "movie_duration_seconds": "9000"}
    response = post(admin, "/admin/titles/36/edit", data)
    assert "shorter than recorded viewing progress" in flash_after(admin, response)


def test_deleting_a_title_cascades(admin):
    post(admin, "/admin/titles/9/delete")
    assert fetch_one("SELECT COUNT(*) AS n FROM episode WHERE series_title_id = 9")["n"] == 0
    assert fetch_one("SELECT COUNT(*) AS n FROM viewing_history WHERE title_id = 9")["n"] == 0


# Episodes

EPISODE = {"series_title_id": "24", "episode_title": "Pilot", "season_number": "1", "episode_number": "1",
           "duration_seconds": "1800"}


def test_episode_create_update_delete(admin):
    post(admin, "/admin/episodes", EPISODE)
    episode = fetch_one("SELECT * FROM episode WHERE series_title_id = 24")
    assert episode["duration_seconds"] == 1800 and episode["episode_id"] == 50

    post(admin, "/admin/episodes/50/edit", {**EPISODE, "duration_seconds": "1900", "episode_title": "Pilot (Part 1)"})
    assert fetch_one("SELECT episode_title, duration_seconds FROM episode WHERE episode_id = 50") == {
        "episode_title": "Pilot (Part 1)", "duration_seconds": 1900}

    post(admin, "/admin/episodes/50/delete")
    assert fetch_one("SELECT 1 FROM episode WHERE episode_id = 50") is None


def test_episode_for_a_movie_is_refused(admin):
    response = post(admin, "/admin/episodes", {**EPISODE, "series_title_id": "36"})
    assert "Episodes can only be added to a series." in flash_after(admin, response)


def test_duplicate_episode_number_is_refused(admin):
    response = post(admin, "/admin/episodes", {**EPISODE, "series_title_id": "9"})
    assert "already has an episode with that season and episode number" in flash_after(admin, response)


def test_moving_a_watched_episode_is_refused(admin):
    data = {"series_title_id": "24", "episode_title": "Episode 1", "season_number": "1", "episode_number": "1",
            "duration_seconds": "3300"}
    response = post(admin, "/admin/episodes/14/edit", data)
    assert "cannot be moved to another series" in flash_after(admin, response)
    assert fetch_one("SELECT series_title_id FROM episode WHERE episode_id = 14")["series_title_id"] == 9


# Genres and genre assignments

def test_genre_create_rename_delete(admin):
    post(admin, "/admin/genres", {"genre_name": "Belgesel"})
    genre = fetch_one("SELECT genre_id FROM genre WHERE genre_name = 'Belgesel'")
    post(admin, f"/admin/genres/{genre['genre_id']}/edit", {"genre_name": "Documentary"})
    assert fetch_one("SELECT genre_name FROM genre WHERE genre_id = %s", (genre["genre_id"],))["genre_name"] == "Documentary"
    response = post(admin, "/admin/genres", {"genre_name": "Documentary"})
    assert "A genre with this name already exists." in flash_after(admin, response)
    post(admin, f"/admin/genres/{genre['genre_id']}/delete")
    assert fetch_one("SELECT 1 FROM genre WHERE genre_id = %s", (genre["genre_id"],)) is None


def test_genre_assignment_add_duplicate_and_remove(admin):
    post(admin, "/admin/genre-assignments", {"title_id": "9", "genre_id": "1"})
    assert fetch_one("SELECT 1 AS ok FROM genre_assignment WHERE title_id = 9 AND genre_id = 1") == {"ok": 1}
    response = post(admin, "/admin/genre-assignments", {"title_id": "9", "genre_id": "1"})
    assert "already has this genre" in flash_after(admin, response)
    post(admin, "/admin/genre-assignments/delete", {"title_id": "9", "genre_id": "1"})
    assert fetch_one("SELECT 1 FROM genre_assignment WHERE title_id = 9 AND genre_id = 1") is None


# Plans and subscriptions

PLAN = {"plan_name": "Family", "monthly_price": "349.99", "video_quality": "Ultra HD (4K)", "max_streams": "6"}


def test_plan_create_update_delete(admin):
    post(admin, "/admin/plans", PLAN)
    plan = fetch_one("SELECT * FROM subscription_plan WHERE plan_name = 'Family'")
    assert str(plan["monthly_price"]) == "349.99"
    post(admin, f"/admin/plans/{plan['plan_id']}/edit", {**PLAN, "monthly_price": "359.50"})
    assert str(fetch_one("SELECT monthly_price FROM subscription_plan WHERE plan_id = %s",
                   (plan["plan_id"],))["monthly_price"]) == "359.50"
    post(admin, f"/admin/plans/{plan['plan_id']}/delete")
    assert fetch_one("SELECT 1 FROM subscription_plan WHERE plan_id = %s", (plan["plan_id"],)) is None


def test_plan_in_use_cannot_be_deleted(admin):
    response = post(admin, "/admin/plans/1/delete")
    assert "has subscriptions, so it cannot be deleted" in flash_after(admin, response)
    assert fetch_one("SELECT 1 AS ok FROM subscription_plan WHERE plan_id = 1") == {"ok": 1}


@pytest.mark.parametrize("price", ["-1", "abc", "1.234", "NaN"])
def test_invalid_plan_price_is_rejected(admin, price):
    post(admin, "/admin/plans", {**PLAN, "monthly_price": price})
    assert fetch_one("SELECT 1 FROM subscription_plan WHERE plan_name = 'Family'") is None


def test_second_active_subscription_is_refused(admin):
    data = {"account_id": "2", "plan_id": "2", "start_date": "2026-11-27", "end_date": "", "status": "active"}
    response = post(admin, "/admin/subscriptions", data)
    assert "already has an active subscription" in flash_after(admin, response)
    assert fetch_one("SELECT COUNT(*) AS n FROM subscription WHERE account_id = 2 AND status = 'active'")["n"] == 1


def test_subscription_change_cancel_and_new(admin):
    post(admin, "/admin/subscriptions/2/edit", {"account_id": "2", "plan_id": "4", "start_date": "2026-03-03",
                                                "end_date": "2026-11-27", "status": "cancelled"})
    post(admin, "/admin/subscriptions", {"account_id": "2", "plan_id": "3", "start_date": "2026-11-27",
                                         "end_date": "", "status": "active"})
    active = fetch_one("SELECT plan_id FROM subscription WHERE account_id = 2 AND status = 'active'")
    assert active == {"plan_id": 3}


def test_subscription_end_before_start_is_rejected(admin):
    response = post(admin, "/admin/subscriptions", {"account_id": "6", "plan_id": "2", "start_date": "2026-11-27",
                                                    "end_date": "2026-11-01", "status": "expired"})
    assert "end date must be after the start date" in flash_after(admin, response)


# Reports

def test_reports_run_the_three_queries_from_the_sql_file(admin):
    page = admin.get("/admin/reports").text
    assert page.count("<h2>Query") == 3
    assert "90 rows" in page and "4 rows" in page and "9 rows" in page
    assert "LEFT JOIN subscription AS s" in page
    assert "<td>Mobile</td>" in page
    assert "SQL pending" not in page and "written after the physical schema" not in page


def test_reports_reflect_changes(admin):
    post(admin, "/admin/subscriptions", {"account_id": "6", "plan_id": "1", "start_date": "2026-11-27",
                                         "end_date": "", "status": "active"})
    page = admin.get("/admin/reports").text
    mobile = page[page.index("<td>Mobile</td>"):]
    assert mobile.split("</tr>")[0].rstrip().endswith("<td>1</td>")
