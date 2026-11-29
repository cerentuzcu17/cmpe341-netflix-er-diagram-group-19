
import pytest
from psycopg import errors

from tests.conftest import scalar


def count(db, table, where, params=None):
    return scalar(db, f"SELECT count(*) FROM {table} WHERE {where}", params)


def test_deleting_an_account_removes_its_profiles_and_personal_records(db):
    assert count(db, "profile", "account_id = 2") == 3
    assert count(db, "watchlist_item", "profile_id IN (1, 2, 3)") > 0
    assert count(db, "viewing_history", "profile_id IN (1, 2, 3)") > 0

    db.execute("DELETE FROM account WHERE account_id = 2")

    assert count(db, "profile", "account_id = 2") == 0
    assert count(db, "subscription", "account_id = 2") == 0
    assert count(db, "watchlist_item", "profile_id IN (1, 2, 3)") == 0
    assert count(db, "viewing_history", "profile_id IN (1, 2, 3)") == 0
    assert count(db, "content_title", "true") == 38


def test_deleting_a_profile_removes_only_its_records(db):
    other_history = count(db, "viewing_history", "profile_id <> 1")

    db.execute("DELETE FROM profile WHERE profile_id = 1")

    assert count(db, "watchlist_item", "profile_id = 1") == 0
    assert count(db, "viewing_history", "profile_id = 1") == 0
    assert count(db, "viewing_history", "profile_id <> 1") == other_history


def test_a_plan_in_use_cannot_be_deleted(db):
    # Plan 1 has a historical subscription.
    with pytest.raises(errors.ForeignKeyViolation):
        db.execute("DELETE FROM subscription_plan WHERE plan_id = 1")

    db.rollback()
    assert count(db, "subscription", "plan_id = 1") == 1


def test_an_unused_plan_can_be_deleted(db):
    db.execute(
        """
        INSERT INTO subscription_plan
            (plan_id, plan_name, monthly_price, video_quality, max_streams)
        VALUES (50, 'Trial', 0, 'HD', 1)
        """
    )

    db.execute("DELETE FROM subscription_plan WHERE plan_id = 50")

    assert count(db, "subscription_plan", "plan_id = 50") == 0


def test_deleting_a_series_removes_episodes_assignments_watchlist_and_history(db):
    assert count(db, "episode", "series_title_id = 9") == 9

    db.execute("DELETE FROM content_title WHERE title_id = 9")

    assert count(db, "episode", "series_title_id = 9") == 0
    assert count(db, "genre_assignment", "title_id = 9") == 0
    assert count(db, "watchlist_item", "title_id = 9") == 0
    assert count(db, "viewing_history", "title_id = 9") == 0
    assert count(db, "genre", "true") == 10


def test_deleting_a_movie_removes_its_viewing_and_watchlist_records(db):
    assert count(db, "viewing_history", "title_id = 36") == 3

    db.execute("DELETE FROM content_title WHERE title_id = 36")

    assert count(db, "viewing_history", "title_id = 36") == 0
    assert count(db, "watchlist_item", "title_id = 36") == 0


def test_deleting_an_episode_removes_only_its_viewing_records(db):
    # Episode 14 is the first episode of Dark.
    assert count(db, "viewing_history", "episode_id = 14") == 4

    db.execute("DELETE FROM episode WHERE episode_id = 14")

    assert count(db, "viewing_history", "episode_id = 14") == 0
    assert count(db, "viewing_history", "title_id = 9") == 3
    assert count(db, "content_title", "title_id = 9") == 1


def test_deleting_a_genre_removes_assignments_but_not_titles(db):
    assigned = count(db, "genre_assignment", "genre_id = 4")
    assert assigned > 0

    db.execute("DELETE FROM genre WHERE genre_id = 4")

    assert count(db, "genre_assignment", "genre_id = 4") == 0
    assert count(db, "content_title", "true") == 38
