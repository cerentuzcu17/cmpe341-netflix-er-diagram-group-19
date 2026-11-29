# Test data IDs come from database/02_seed.sql.


import psycopg
import pytest
from psycopg import errors

from tests.conftest import scalar

INVALID_STATEMENTS = [
    # Account
    ("duplicate username", errors.UniqueViolation,
     "INSERT INTO account (username, email, password_hash, role) VALUES ('user_demo', 'x@example.com', 'h', 'user')"),
    ("duplicate email", errors.UniqueViolation,
     "INSERT INTO account (username, email, password_hash, role) VALUES ('x', 'user_demo@example.com', 'h', 'user')"),
    ("blank username", errors.CheckViolation,
     "INSERT INTO account (username, email, password_hash, role) VALUES ('   ', 'x@example.com', 'h', 'user')"),
    ("unknown role", errors.CheckViolation,
     "INSERT INTO account (username, email, password_hash, role) VALUES ('x', 'x@example.com', 'h', 'standard')"),
    ("username of tabs and newlines", errors.CheckViolation,
     "INSERT INTO account (username, email, password_hash, role) VALUES (E'\\t\\n', 'x@example.com', 'h', 'user')"),
    ("missing password hash", errors.NotNullViolation,
     "INSERT INTO account (username, email, role) VALUES ('x', 'x@example.com', 'user')"),
    # Profile
    ("blank profile name", errors.CheckViolation,
     "INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (7, '', 13)"),
    ("invalid age restriction", errors.CheckViolation,
     "INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (7, 'Kid', 12)"),
    ("profile for missing account", errors.ForeignKeyViolation,
     "INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (999, 'Ghost', 13)"),
    # Subscriptions and plans
    ("negative price", errors.CheckViolation,
     "INSERT INTO subscription_plan (plan_name, monthly_price, video_quality, max_streams) VALUES ('X', -1, 'HD', 1)"),
    ("NaN price", errors.CheckViolation,
     "INSERT INTO subscription_plan (plan_name, monthly_price, video_quality, max_streams) VALUES ('X', 'NaN', 'HD', 1)"),
    ("infinite price", errors.NumericValueOutOfRange,
     "INSERT INTO subscription_plan (plan_name, monthly_price, video_quality, max_streams) VALUES ('X', 'Infinity', 'HD', 1)"),
    ("video quality of a newline", errors.CheckViolation,
     "INSERT INTO subscription_plan (plan_name, monthly_price, video_quality, max_streams) VALUES ('X', 10, E'\\n', 1)"),
    ("zero streams", errors.CheckViolation,
     "INSERT INTO subscription_plan (plan_name, monthly_price, video_quality, max_streams) VALUES ('X', 10, 'HD', 0)"),
    ("duplicate plan name", errors.UniqueViolation,
     "INSERT INTO subscription_plan (plan_name, monthly_price, video_quality, max_streams) VALUES ('Basic', 10, 'HD', 1)"),
    ("end date before start date", errors.CheckViolation,
     "INSERT INTO subscription (account_id, plan_id, start_date, end_date, status) VALUES (1, 1, '2026-05-01', '2026-04-01', 'expired')"),
    ("end date equal to start date", errors.CheckViolation,
     "INSERT INTO subscription (account_id, plan_id, start_date, end_date, status) VALUES (1, 1, '2026-05-01', '2026-05-01', 'expired')"),
    ("unknown status", errors.CheckViolation,
     "INSERT INTO subscription (account_id, plan_id, start_date, status) VALUES (1, 1, '2026-05-01', 'paused')"),
    ("second active subscription", errors.UniqueViolation,
     "INSERT INTO subscription (account_id, plan_id, start_date, status) VALUES (2, 1, '2026-11-01', 'active')"),
    ("second active subscription by update", errors.UniqueViolation,
     "UPDATE subscription SET status = 'active' WHERE subscription_id = 1"),
    ("subscription for missing plan", errors.ForeignKeyViolation,
     "INSERT INTO subscription (account_id, plan_id, start_date, status) VALUES (1, 999, '2026-05-01', 'expired')"),
    # Content titles and blank text fields
    ("movie without duration", errors.CheckViolation,
     "INSERT INTO content_title (title_name, description, content_type, release_year, age_restriction) VALUES ('M', 'd', 'movie', 2020, 0)"),
    ("movie with zero duration", errors.CheckViolation,
     "INSERT INTO content_title (title_name, description, content_type, release_year, age_restriction, movie_duration_seconds) VALUES ('M', 'd', 'movie', 2020, 0, 0)"),
    ("series with movie duration", errors.CheckViolation,
     "INSERT INTO content_title (title_name, description, content_type, release_year, age_restriction, movie_duration_seconds) VALUES ('S', 'd', 'series', 2020, 0, 3000)"),
    ("unknown content type", errors.CheckViolation,
     "INSERT INTO content_title (title_name, description, content_type, release_year, age_restriction) VALUES ('S', 'd', 'show', 2020, 0)"),
    ("release year zero", errors.CheckViolation,
     "INSERT INTO content_title (title_name, description, content_type, release_year, age_restriction) VALUES ('S', 'd', 'series', 0, 0)"),
    ("description of a tab", errors.CheckViolation,
     "INSERT INTO content_title (title_name, description, content_type, release_year, age_restriction) VALUES ('S', E'\\t', 'series', 2020, 0)"),
    ("profile name of whitespace", errors.CheckViolation,
     "INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (7, E' \\t\\r\\n ', 13)"),
    ("episode title of a newline", errors.CheckViolation,
     "INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds) VALUES (3, E'\\n', 1, 1, 100)"),
    ("genre name of a tab", errors.CheckViolation, "INSERT INTO genre (genre_name) VALUES (E'\\t')"),
    ("blank description", errors.CheckViolation,
     "INSERT INTO content_title (title_name, description, content_type, release_year, age_restriction) VALUES ('S', ' ', 'series', 2020, 0)"),
    ("update series to have a movie duration", errors.CheckViolation,
     "UPDATE content_title SET movie_duration_seconds = 3000 WHERE title_id = 3"),
    # Episodes
    ("episode of a movie", errors.RaiseException,
     "INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds) VALUES (36, 'E', 1, 1, 100)"),
    ("season zero", errors.CheckViolation,
     "INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds) VALUES (3, 'E', 0, 1, 100)"),
    ("episode number zero", errors.CheckViolation,
     "INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds) VALUES (3, 'E', 1, 0, 100)"),
    ("episode duration zero", errors.CheckViolation,
     "INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds) VALUES (3, 'E', 1, 1, 0)"),
    ("duplicate season and episode number", errors.UniqueViolation,
     "INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds) VALUES (9, 'Copy', 1, 1, 100)"),
    ("move episode to a movie", errors.RaiseException,
     "UPDATE episode SET series_title_id = 36 WHERE episode_id = 49"),
    ("move watched episode to another series", errors.RaiseException,
     "UPDATE episode SET series_title_id = 3, season_number = 9 WHERE episode_id = 14"),
    ("shorten watched episode below progress", errors.RaiseException,
     "UPDATE episode SET duration_seconds = 3299 WHERE episode_id = 14"),
    # Genres and watchlists
    ("duplicate genre name", errors.UniqueViolation, "INSERT INTO genre (genre_name) VALUES ('Drama')"),
    ("duplicate genre assignment", errors.UniqueViolation,
     "INSERT INTO genre_assignment (title_id, genre_id) VALUES (9, 5)"),
    ("assignment to missing genre", errors.ForeignKeyViolation,
     "INSERT INTO genre_assignment (title_id, genre_id) VALUES (9, 999)"),
    ("duplicate watchlist item", errors.UniqueViolation,
     "INSERT INTO watchlist_item (profile_id, title_id) VALUES (1, 2)"),
    ("watchlist item for missing title", errors.ForeignKeyViolation,
     "INSERT INTO watchlist_item (profile_id, title_id) VALUES (1, 999)"),
    # Viewing history
    ("movie record with an episode", errors.RaiseException,
     "INSERT INTO viewing_history (profile_id, title_id, episode_id, progress_seconds) VALUES (1, 36, 14, 10)"),
    ("series record without an episode", errors.RaiseException,
     "INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (1, 9, 10)"),
    ("series record with another series' episode", errors.RaiseException,
     "INSERT INTO viewing_history (profile_id, title_id, episode_id, progress_seconds) VALUES (1, 9, 26, 10)"),
    ("movie progress above duration", errors.RaiseException,
     "INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (1, 36, 10141)"),
    ("episode progress above duration", errors.RaiseException,
     "INSERT INTO viewing_history (profile_id, title_id, episode_id, progress_seconds) VALUES (1, 9, 14, 3301)"),
    ("negative progress", errors.CheckViolation,
     "INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (1, 36, -1)"),
    ("viewing record for missing profile", errors.ForeignKeyViolation,
     "INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (999, 36, 1)"),
    ("update progress above duration", errors.RaiseException,
     "UPDATE viewing_history SET progress_seconds = 999999 WHERE history_id = 1"),
    ("update record to another series' episode", errors.RaiseException,
     "UPDATE viewing_history SET episode_id = 26 WHERE history_id = 1"),
    ("update movie record to have an episode", errors.RaiseException,
     "UPDATE viewing_history SET episode_id = 14 WHERE title_id = 36 AND history_id = 8"),
    # Updates that would invalidate existing records
    ("change series with episodes to movie", errors.RaiseException,
     "UPDATE content_title SET content_type = 'movie', movie_duration_seconds = 3000 WHERE title_id = 9"),
    ("change watched movie to series", errors.RaiseException,
     "UPDATE content_title SET content_type = 'series', movie_duration_seconds = NULL WHERE title_id = 36"),
    ("shorten watched movie below progress", errors.RaiseException,
     "UPDATE content_title SET movie_duration_seconds = 10139 WHERE title_id = 36"),
]


@pytest.mark.parametrize("statement", [s[2] for s in INVALID_STATEMENTS],
                         ids=[s[0] for s in INVALID_STATEMENTS])
def test_invalid_statement_is_rejected(db, statement):
    expected = next(s[1] for s in INVALID_STATEMENTS if s[2] == statement)
    with pytest.raises(expected):
        db.execute(statement)


def test_sixth_profile_is_rejected(db):
    db.execute("INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (2, 'Four', 13)")
    db.execute("INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (2, 'Five', 13)")
    assert scalar(db, "SELECT count(*) FROM profile WHERE account_id = 2") == 5
    with pytest.raises(errors.RaiseException, match="at most 5 profiles"):
        db.execute("INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (2, 'Six', 13)")


def test_moving_a_profile_to_a_full_account_is_rejected(db):
    db.execute("INSERT INTO profile (account_id, profile_name, max_age_restriction) "
               "VALUES (2, 'Four', 13), (2, 'Five', 13)")
    with pytest.raises(errors.RaiseException, match="at most 5 profiles"):
        db.execute("UPDATE profile SET account_id = 2 WHERE profile_id = 9")


def test_renaming_a_profile_in_a_full_account_is_allowed(db):
    db.execute("INSERT INTO profile (account_id, profile_name, max_age_restriction) "
               "VALUES (2, 'Four', 13), (2, 'Five', 13)")
    db.execute("UPDATE profile SET profile_name = 'Deniz K.', account_id = 2 WHERE profile_id = 1")
    assert scalar(db, "SELECT profile_name FROM profile WHERE profile_id = 1") == "Deniz K."


def test_valid_operations_succeed(db):
    # Replace the active subscription.
    db.execute("UPDATE subscription SET status = 'cancelled', end_date = '2026-11-27' WHERE subscription_id = 2")
    db.execute("INSERT INTO subscription (account_id, plan_id, start_date, status) VALUES (2, 1, '2026-11-27', 'active')")
    # Record movie and episode progress.
    db.execute("INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (1, 37, 8880)")
    db.execute("INSERT INTO viewing_history (profile_id, title_id, episode_id, progress_seconds) VALUES (1, 9, 16, 0)")
    # Add the first episode.
    db.execute("INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds) "
               "VALUES (24, 'Episode 1', 1, 1, 1800)")
    # Change durations without invalidating viewing progress.
    db.execute("UPDATE content_title SET movie_duration_seconds = 10200 WHERE title_id = 36")
    db.execute("UPDATE episode SET duration_seconds = 2000 WHERE episode_id = 8")
    db.execute("UPDATE content_title SET movie_duration_seconds = 9000 WHERE title_id = 37")
    # Change the type of a title with no episodes or viewing records.
    db.execute("UPDATE content_title SET content_type = 'movie', movie_duration_seconds = 6000 WHERE title_id = 3")
    # Move an unwatched episode.
    db.execute("UPDATE episode SET series_title_id = 24, season_number = 2 WHERE episode_id = 49")
    db.execute("INSERT INTO watchlist_item (profile_id, title_id) VALUES (9, 33)")
    assert scalar(db, "SELECT date_added = CURRENT_DATE FROM watchlist_item WHERE profile_id = 9 AND title_id = 33")
    db.commit()


def test_missing_title_reports_foreign_key_violation(db):
    with pytest.raises(errors.ForeignKeyViolation):
        db.execute("INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (1, 999, 0)")
