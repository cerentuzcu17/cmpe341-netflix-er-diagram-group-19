import pytest
from psycopg import errors

from app.database import constraint_error_message
from app.templating import format_clock, format_duration, progress_percent
from app.validation import (
    age_label,
    parse_date,
    parse_int,
    validate_age_restriction,
    validate_episode,
    validate_login_form,
    validate_plan,
    validate_playback_progress,
    validate_profile_name,
    validate_subscription,
    validate_title,
)


def test_login_form_requires_both_fields():
    assert validate_login_form("", "x") == "Enter your username and password."
    assert validate_login_form("user_demo", "") == "Enter your username and password."


def test_login_form_rejects_invalid_input():
    assert validate_login_form("bad name!", "password") == "Incorrect username or password."
    assert validate_login_form("user_demo", "x" * 129) == "Incorrect username or password."


def test_login_form_accepts_valid_input():
    assert validate_login_form("user_demo", "anything") is None


def test_profile_name_validation():
    assert validate_profile_name("   ") is not None
    assert validate_profile_name("\t\n") is not None
    assert validate_profile_name("x" * 31) is not None
    assert validate_profile_name("Çağla") is None


def test_age_restriction_validation():
    assert validate_age_restriction(16) is None
    assert validate_age_restriction(0) is None
    assert validate_age_restriction(12) is not None
    assert validate_age_restriction(None) is not None


def test_age_labels():
    assert [age_label(r) for r in (0, 7, 13, 16, 18)] == ["All", "7+", "13+", "16+", "18+"]


def test_parse_int():
    assert parse_int(" 42 ") == 42
    assert parse_int("4.5") is None
    assert parse_int("") is None
    assert parse_int(None) is None


@pytest.mark.parametrize(("progress", "valid"), [(0, True), (1800, True), (3600, True), (-1, False), (3601, False), (None, False)])
def test_playback_progress(progress, valid):
    assert (validate_playback_progress(progress, 3600) is None) is valid


def test_time_formatting():
    assert format_duration(6540) == "1h 49m"
    assert format_duration(2700) == "45m"
    assert format_duration(None) == ""
    assert format_clock(3725) == "1:02:05"
    assert format_clock(125) == "2:05"
    assert progress_percent(900, 3600) == 25
    assert progress_percent(5000, 3600) == 100
    assert progress_percent(None, 3600) == 0


def test_constraint_error_messages():
    assert constraint_error_message(errors.UniqueViolation()) == "This record already exists."
    assert "linked" in constraint_error_message(errors.ForeignKeyViolation())
    assert "allowed range" in constraint_error_message(errors.CheckViolation())
    assert "allowed range" in constraint_error_message(errors.DataError())
    assert constraint_error_message(errors.UniqueViolation(), unique="Taken.") == "Taken."
    assert constraint_error_message(errors.InternalError()) == "The database rejected this change."


def test_parse_date():
    assert str(parse_date("2026-11-27")) == "2026-11-27"
    assert parse_date("27.11.2026") is None
    assert parse_date("") is None


MOVIE = {"title_name": "Film", "description": "About it.", "content_type": "movie", "release_year": 2026,
         "age_restriction": 13, "movie_duration_seconds": 5400}


@pytest.mark.parametrize(("change", "valid"), [
    ({}, True),
    ({"content_type": "series", "movie_duration_seconds": None}, True),
    ({"content_type": "series"}, False),
    ({"movie_duration_seconds": None}, False),
    ({"movie_duration_seconds": 0}, False),
    ({"content_type": "show"}, False),
    ({"release_year": None}, False),
    ({"age_restriction": 12}, False),
    ({"description": " "}, False),
])
def test_title_validation(change, valid):
    assert (validate_title({**MOVIE, **change}) is None) is valid


def test_episode_validation():
    episode = {"series_title_id": 9, "episode_title": "E1", "season_number": 1, "episode_number": 1,
               "duration_seconds": 3000}
    assert validate_episode(episode) is None
    assert validate_episode({**episode, "season_number": 0}) is not None
    assert validate_episode({**episode, "duration_seconds": None}) is not None


def test_plan_validation():
    plan = {"plan_name": "Basic", "monthly_price": "149.99", "video_quality": "HD", "max_streams": 1}
    assert validate_plan(plan) is None
    assert validate_plan({**plan, "monthly_price": "-5"}) is not None
    assert validate_plan({**plan, "monthly_price": "NaN"}) is not None
    assert validate_plan({**plan, "monthly_price": "Infinity"}) is not None
    assert validate_plan({**plan, "max_streams": 0}) is not None


def test_subscription_validation():
    subscription = {"account_id": 1, "plan_id": 1, "start_date": parse_date("2026-01-01"),
                    "end_date": parse_date("2026-02-01"), "status": "active"}
    assert validate_subscription(subscription) is None
    assert validate_subscription({**subscription, "end_date": parse_date("2026-01-01")}) is not None
    assert validate_subscription({**subscription, "status": "paused"}) is not None
