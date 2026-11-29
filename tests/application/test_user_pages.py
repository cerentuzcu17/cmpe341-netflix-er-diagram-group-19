# User tests using the seeded database.
# Deniz (profile 1): Dark E15 at 1260 s, Interstellar at 2400 s,
# Emily in Paris E26 finished, Inception unwatched.
# Kids (profile 3): age limit 7.

import pytest

from app import database

from .conftest import post

USER_PAGES = ["/home", "/browse", "/browse?q=dark&type=series&genre=5", "/titles/9", "/titles/9?season=2",
              "/titles/36", "/my-list", "/continue-watching", "/history", "/account",
              "/profiles", "/profiles?manage=true", "/profiles/new", "/profiles/1/edit"]


def records(profile_id, title_id):
    return database.fetch_all(
        "SELECT history_id, episode_id, progress_seconds FROM viewing_history "
        "WHERE profile_id = %s AND title_id = %s ORDER BY history_id",
        (profile_id, title_id),
    )


def select(client, profile_id):
    post(client, "/profiles/select", {"profile_id": str(profile_id)})


@pytest.mark.parametrize("path", USER_PAGES)
def test_user_pages_render(viewer, path):
    response = viewer.get(path)
    assert response.status_code == 200
    assert "Mock" not in response.text


def test_home_shows_database_rows(viewer):
    page = viewer.get("/home").text
    for heading in ("Continue Watching", "Popular on Netflix ER", "Turkish Movies &amp; Series", "Romantic Comedies"):
        assert heading in page
    assert "Şahmaran" in page


# Catalog, search and age limits

def test_browse_filters_by_type_genre_and_search(viewer):
    series = viewer.get("/browse?type=series").text
    assert "Dark" in series and "Interstellar" not in series
    reality = viewer.get("/browse?genre=4").text  # Reality TV
    assert "Love Is Blind" in reality and "Dark" not in reality
    search = viewer.get("/browse?q=PALAS").text
    assert "Pera Palas&#39;ta Gece Yarısı" in search and "1 title" in search


def test_search_treats_wildcards_literally(viewer):
    assert "0 titles" in viewer.get("/browse?q=%25").text


def test_kids_profile_sees_only_allowed_titles(viewer):
    select(viewer, 3)
    page = viewer.get("/browse").text
    assert "The Princess Diaries" in page
    assert "Black Mirror" not in page and "Dark" not in page
    assert "Black Mirror" not in viewer.get("/browse?q=black").text
    assert "Black Mirror" not in viewer.get("/home").text


def test_kids_profile_cannot_open_or_use_restricted_titles(viewer):
    select(viewer, 3)
    assert viewer.get("/titles/35").status_code == 403  # Black Mirror, 18+
    assert post(viewer, "/my-list", {"title_id": "35"}).status_code == 403
    assert post(viewer, "/titles/36/progress", {"progress_seconds": "60"}).status_code == 403  # Interstellar, 13+
    assert records(3, 35) == [] and records(3, 36) == []
    assert database.fetch_all("SELECT 1 FROM watchlist_item WHERE profile_id = 3 AND title_id = 35") == []


def test_restricted_titles_already_saved_are_hidden(viewer):
    database.execute("UPDATE profile SET max_age_restriction = 7 WHERE profile_id = 1")
    assert "Kleo" not in viewer.get("/my-list").text
    assert "Interstellar" not in viewer.get("/history").text
    assert "Dark" not in viewer.get("/continue-watching").text


def test_series_without_episodes_is_handled(viewer):
    page = viewer.get("/titles/24")
    assert page.status_code == 200
    assert "No episodes yet" in page.text
    assert post(viewer, "/titles/24/progress", {"progress_seconds": "10"}).status_code == 400
    assert records(1, 24) == []


def test_unknown_title_is_404(viewer):
    assert viewer.get("/titles/9999").status_code == 404


# My List

def test_add_and_remove_watchlist_item(viewer):
    post(viewer, "/my-list", {"title_id": "37"})
    assert "Inception" in viewer.get("/my-list").text
    post(viewer, "/my-list", {"title_id": "37"})  # adding twice keeps one row
    assert len(database.fetch_all("SELECT 1 FROM watchlist_item WHERE profile_id = 1 AND title_id = 37")) == 1
    post(viewer, "/my-list/37/delete")
    assert database.fetch_all("SELECT 1 FROM watchlist_item WHERE profile_id = 1 AND title_id = 37") == []


def test_add_to_list_ignores_external_return_address(viewer):
    response = post(viewer, "/my-list", {"title_id": "37", "return_to": "https://example.com/"})
    assert response.headers["location"] == "/titles/37"


@pytest.mark.parametrize("target", ["//example.com/", "/\\example.com/", "/\t/example.com/", "/home\r\nX-Test: 1"])
def test_add_to_list_rejects_unsafe_return_addresses(viewer, target):
    response = post(viewer, "/my-list", {"title_id": "37", "return_to": target})
    assert response.headers["location"] == "/titles/37"


# Playback

def test_resuming_updates_the_latest_unfinished_record(viewer):
    before = records(1, 36)
    response = post(viewer, "/titles/36/progress", {"progress_seconds": "5000"})
    assert response.status_code == 303
    after = records(1, 36)
    assert len(after) == len(before) == 2
    assert after[-1]["progress_seconds"] == 5000 and after[0]["progress_seconds"] == 10140


def test_resuming_an_episode_updates_that_episode(viewer):
    post(viewer, "/titles/9/progress", {"episode_id": "15", "progress_seconds": "2000"})
    dark = records(1, 9)
    assert [r["progress_seconds"] for r in dark if r["episode_id"] == 15] == [2000]


def test_watching_again_after_finishing_adds_a_new_record(viewer):
    post(viewer, "/titles/14/progress", {"episode_id": "26", "progress_seconds": "300"})
    emily = [r for r in records(1, 14) if r["episode_id"] == 26]
    assert [r["progress_seconds"] for r in emily] == [1980, 300]


def test_first_viewing_adds_a_record_and_finishing_it_is_shown(viewer):
    post(viewer, "/titles/37/progress", {"progress_seconds": "8880"})
    assert [r["progress_seconds"] for r in records(1, 37)] == [8880]
    assert "Finished" in viewer.get("/history").text


def test_progress_above_duration_is_rejected(viewer):
    response = post(viewer, "/titles/37/progress", {"progress_seconds": "8881"})
    assert response.status_code == 303
    assert "between 0 and the duration" in viewer.get(response.headers["location"]).text
    assert records(1, 37) == []


def test_movie_progress_cannot_name_an_episode(viewer):
    assert post(viewer, "/titles/37/progress", {"episode_id": "14", "progress_seconds": "10"}).status_code == 400
    assert records(1, 37) == []


@pytest.mark.parametrize("episode_id", ["", "26"])  # missing, or an Emily in Paris episode
def test_series_progress_needs_an_episode_of_that_series(viewer, episode_id):
    count = len(records(1, 9))
    assert post(viewer, "/titles/9/progress", {"episode_id": episode_id, "progress_seconds": "10"}).status_code == 400
    assert len(records(1, 9)) == count


def test_continue_watching_names_episodes_and_movies(viewer):
    page = viewer.get("/continue-watching").text
    assert "S1:E2 · Episode 2" in page  # Dark
    assert "Interstellar" in page and "Movie" in page
    assert "Inception" not in page


def test_finishing_removes_an_item_from_continue_watching(viewer):
    post(viewer, "/titles/36/progress", {"progress_seconds": "10140"})
    assert "Interstellar" not in viewer.get("/continue-watching").text


# Profiles

def test_create_edit_and_delete_profile(viewer):
    response = post(viewer, "/profiles/new", {"profile_name": "Çağla", "max_age_restriction": "13"})
    assert response.headers["location"] == "/profiles"
    new = database.fetch_one("SELECT profile_id, max_age_restriction FROM profile WHERE profile_name = 'Çağla'")
    assert new["max_age_restriction"] == 13

    post(viewer, f"/profiles/{new['profile_id']}/edit", {"profile_name": "Çağla K.", "max_age_restriction": "16"})
    assert database.fetch_one("SELECT profile_name, max_age_restriction FROM profile WHERE profile_id = %s",
                              (new["profile_id"],)) == {"profile_name": "Çağla K.", "max_age_restriction": 16}

    post(viewer, f"/profiles/{new['profile_id']}/delete")
    assert database.fetch_one("SELECT 1 FROM profile WHERE profile_id = %s", (new["profile_id"],)) is None


def test_deleting_a_profile_removes_its_records(viewer):
    post(viewer, "/profiles/2/delete")
    assert database.fetch_all("SELECT 1 FROM viewing_history WHERE profile_id = 2") == []
    assert database.fetch_all("SELECT 1 FROM watchlist_item WHERE profile_id = 2") == []


def test_sixth_profile_is_refused_with_a_message(viewer):
    for name in ("Four", "Five"):
        post(viewer, "/profiles/new", {"profile_name": name, "max_age_restriction": "13"})
    response = post(viewer, "/profiles/new", {"profile_name": "Six", "max_age_restriction": "13"})
    assert response.status_code == 400
    assert "at most 5 profiles" in response.text
    assert database.fetch_one("SELECT COUNT(*) AS n FROM profile WHERE account_id = 2")["n"] == 5
    assert "Add profile" not in viewer.get("/profiles").text


@pytest.mark.parametrize("data", [{"profile_name": " ", "max_age_restriction": "13"},
                                  {"profile_name": "X", "max_age_restriction": "12"},
                                  {"profile_name": "X" * 31, "max_age_restriction": "13"}])
def test_invalid_profile_form_is_rejected(viewer, data):
    assert post(viewer, "/profiles/new", data).status_code == 400


# Artwork

def test_title_artwork_is_an_svg_with_the_title_name(viewer):
    response = viewer.get("/artwork/8.svg")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/svg+xml")
    assert "İSTANBUL" in response.text or "İstanbul" in response.text
    assert "<text" not in viewer.get("/artwork/8.svg?style=backdrop").text


def test_artwork_of_a_restricted_or_unknown_title_is_neutral(viewer):
    select(viewer, 3)
    restricted = viewer.get("/artwork/35.svg")  # Black Mirror, 18+
    assert restricted.status_code == 200 and "BLACK MIRROR" not in restricted.text and "<text" not in restricted.text
    assert "<text" not in viewer.get("/artwork/9999.svg").text


def test_artwork_is_never_cached_because_it_depends_on_the_profile(viewer):
    # Do not reuse adult artwork after switching to Kids.
    adult = viewer.get("/artwork/35.svg")
    assert "BLACK MIRROR" in adult.text and adult.headers["cache-control"] == "no-store"
    select(viewer, 3)
    kids = viewer.get("/artwork/35.svg")
    assert "BLACK MIRROR" not in kids.text and kids.headers["cache-control"] == "no-store"
    assert viewer.get("/artwork/21.svg").headers["cache-control"] == "no-store"  # allowed for Kids too


def test_artwork_needs_a_profile(app_client):
    assert app_client.get("/artwork/9.svg", follow_redirects=False).headers["location"] == "/login"


def test_sign_in_artwork_is_public_and_has_no_adult_titles(app_client):
    page = app_client.get("/artwork/sign-in.svg")
    assert page.status_code == 200
    assert "BLACK MIRROR" not in page.text and "Legally Blonde" in page.text


def test_home_has_my_list_row(viewer):
    assert '<section class="row" aria-label="My List">' in viewer.get("/home").text


# Account

def test_account_page_shows_subscription_from_database(viewer):
    page = viewer.get("/account").text
    assert "Premium" in page and "₺299.99" in page
    assert "Expired" in page  # Earlier Basic subscription
    assert "3 of 5" in page
    assert "argon2" not in page
