
import psycopg
import pytest
from psycopg import errors

from tests.conftest import Concurrent, scalar


@pytest.fixture
def monitor(database_url):
    with psycopg.connect(database_url, autocommit=True) as conn:
        yield conn


def test_two_profile_inserts_cannot_exceed_five(db, connect, monitor):
    db.execute("INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (2, 'Four', 13)")
    db.commit()

    db.execute("INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (2, 'Five A', 13)")
    other = Concurrent(
        connect(),
        "INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (2, 'Five B', 13)"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.RaiseException)
    assert scalar(monitor, "SELECT count(*) FROM profile WHERE account_id = 2") == 5


def test_profile_move_and_insert_cannot_exceed_five(db, connect, monitor):
    db.execute("INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (2, 'Four', 13)")
    db.commit()

    db.execute("UPDATE profile SET account_id = 2 WHERE profile_id = 9")
    other = Concurrent(
        connect(),
        "INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (2, 'Five', 13)"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.RaiseException)
    assert scalar(monitor, "SELECT count(*) FROM profile WHERE account_id = 2") == 5


def test_two_active_subscriptions_cannot_be_created_at_once(db, connect, monitor):
    # Account 6 has no active subscription.
    db.execute("INSERT INTO subscription (account_id, plan_id, start_date, status) VALUES (6, 2, '2026-11-27', 'active')")
    other = Concurrent(
        connect(),
        "INSERT INTO subscription (account_id, plan_id, start_date, status) VALUES (6, 3, '2026-11-27', 'active')"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.UniqueViolation)
    assert scalar(monitor, "SELECT count(*) FROM subscription WHERE account_id = 6 AND status = 'active'") == 1


def test_progress_saved_first_blocks_shorter_episode_duration(db, connect, monitor):
    # Episode 16 has a duration of 3120 seconds.
    db.execute("INSERT INTO viewing_history (profile_id, title_id, episode_id, progress_seconds) VALUES (1, 9, 16, 3000)")
    other = Concurrent(
        connect(),
        "UPDATE episode SET duration_seconds = 2000 WHERE episode_id = 16"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.RaiseException)
    assert scalar(monitor, "SELECT duration_seconds FROM episode WHERE episode_id = 16") == 3120


def test_shorter_episode_duration_first_blocks_longer_progress(db, connect, monitor):
    db.execute("UPDATE episode SET duration_seconds = 2000 WHERE episode_id = 16")
    other = Concurrent(
        connect(),
        "INSERT INTO viewing_history (profile_id, title_id, episode_id, progress_seconds) VALUES (1, 9, 16, 3000)"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.RaiseException)
    assert scalar(monitor, "SELECT count(*) FROM viewing_history WHERE episode_id = 16 AND progress_seconds = 3000") == 0


def test_progress_saved_first_blocks_shorter_movie_duration(db, connect, monitor):
    # Inception has a duration of 8880 seconds.
    db.execute("INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (1, 37, 8000)")
    other = Concurrent(
        connect(),
        "UPDATE content_title SET movie_duration_seconds = 7000 WHERE title_id = 37"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.RaiseException)
    assert scalar(monitor, "SELECT movie_duration_seconds FROM content_title WHERE title_id = 37") == 8880


def test_shorter_movie_duration_first_blocks_longer_progress(db, connect, monitor):
    db.execute("UPDATE content_title SET movie_duration_seconds = 7000 WHERE title_id = 37")
    other = Concurrent(
        connect(),
        "INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (1, 37, 8000)"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.RaiseException)


def test_new_episode_first_blocks_type_change(db, connect, monitor):
    # Title 24 is a series without episodes or viewing records.
    db.execute(
        "INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds) "
        "VALUES (24, 'Episode 1', 1, 1, 1800)"
    )

    other = Concurrent(
        connect(),
        "UPDATE content_title SET content_type = 'movie', movie_duration_seconds = 6000 WHERE title_id = 24"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.RaiseException)
    assert scalar(monitor, "SELECT content_type FROM content_title WHERE title_id = 24") == "series"


def test_type_change_first_blocks_new_episode(db, connect, monitor):
    db.execute("UPDATE content_title SET content_type = 'movie', movie_duration_seconds = 6000 WHERE title_id = 24")
    other = Concurrent(
        connect(),
        "INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds) "
        "VALUES (24, 'Episode 1', 1, 1, 1800)"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.RaiseException)
    assert scalar(monitor, "SELECT count(*) FROM episode WHERE series_title_id = 24") == 0


def test_type_change_first_blocks_movie_viewing_record(db, connect, monitor):
    db.execute(
        "INSERT INTO content_title (title_id, title_name, description, content_type, release_year, "
        "age_restriction, movie_duration_seconds) "
        "VALUES (60, 'Short Film', 'A short film.', 'movie', 2026, 0, 600)"
    )
    db.commit()

    db.execute("UPDATE content_title SET content_type = 'series', movie_duration_seconds = NULL WHERE title_id = 60")
    other = Concurrent(
        connect(),
        "INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (1, 60, 100)"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), errors.RaiseException)


def test_viewing_record_first_blocks_moving_the_episode(db, connect, monitor):
    # Episode 49 has no existing viewing records.
    db.execute("INSERT INTO viewing_history (profile_id, title_id, episode_id, progress_seconds) VALUES (4, 33, 49, 60)")
    other = Concurrent(
        connect(),
        "UPDATE episode SET series_title_id = 24 WHERE episode_id = 49"
    )

    other.wait_until_blocked(monitor)
    db.commit()

    assert isinstance(other.finish(), (errors.RaiseException, errors.ForeignKeyViolation))
    assert scalar(monitor, "SELECT series_title_id FROM episode WHERE episode_id = 49") == 33
