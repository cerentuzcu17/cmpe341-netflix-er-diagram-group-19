import re
from datetime import date

CONTENT_TYPES = ("movie", "series")
AGE_RESTRICTIONS = (0, 7, 13, 16, 18)
SUBSCRIPTION_STATUSES = ("active", "cancelled", "expired")

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_.]{3,30}")
MAX_PASSWORD_LENGTH = 128
MAX_PROFILE_NAME_LENGTH = 30


def age_label(age):
    return "All" if age == 0 else f"{age}+"


def parse_int(value):
    try:
        return int(value.strip())
    except (AttributeError, ValueError):
        return None


def parse_date(value):
    try:
        return date.fromisoformat(value.strip())
    except (AttributeError, ValueError):
        return None


def validate_login_form(username, password):
    if not username or not password:
        return "Enter your username and password."
    if not USERNAME_PATTERN.fullmatch(username) or len(password) > MAX_PASSWORD_LENGTH:
        return "Incorrect username or password."
    return None


def validate_text(value, label, max_length):
    value = value.strip()
    if not value:
        return f"Enter a {label}."
    if len(value) > max_length:
        return f"The {label} can be at most {max_length} characters."
    return None


def validate_profile_name(name):
    return validate_text(name, "profile name", MAX_PROFILE_NAME_LENGTH)


def validate_age_restriction(age):
    if age not in AGE_RESTRICTIONS:
        return "Choose an age restriction from the list."
    return None


def validate_playback_progress(progress, duration):
    if progress is None:
        return "Playback progress must be a whole number of seconds."
    if not 0 <= progress <= duration:
        return "Playback progress must be between 0 and the duration of the video."
    return None


def validate_title(form):
    error = validate_text(form["title_name"], "title", 150) or validate_text(form["description"], "description", 1000)
    if error:
        return error

    if form["content_type"] not in CONTENT_TYPES:
        return "Choose movie or series."

    if form["release_year"] is None or not 1888 <= form["release_year"] <= 2100:
        return "Enter a release year between 1888 and 2100."

    error = validate_age_restriction(form["age_restriction"])
    if error:
        return error

    duration = form["movie_duration_seconds"]

    if form["content_type"] == "movie" and (duration is None or not 1 <= duration <= 86400):
        return "A movie needs a duration between 1 and 86400 seconds."
    if form["content_type"] == "series" and duration is not None:
        return "Leave the duration empty for a series; each episode has its own duration."
    return None


def validate_episode(form):
    if form["series_title_id"] is None:
        return "Choose a series."

    error = validate_text(form["episode_title"], "episode title", 150)
    if error:
        return error

    if form["season_number"] is None or not 1 <= form["season_number"] <= 1000:
        return "Enter a season number between 1 and 1000."
    if form["episode_number"] is None or not 1 <= form["episode_number"] <= 1000:
        return "Enter an episode number between 1 and 1000."
    if form["duration_seconds"] is None or not 1 <= form["duration_seconds"] <= 86400:
        return "Enter a duration between 1 and 86400 seconds."
    return None


def validate_plan(form):
    error = validate_text(form["plan_name"], "plan name", 50) or validate_text(form["video_quality"], "video quality", 30)
    if error:
        return error

    if not re.fullmatch(r"\d{1,6}(\.\d{1,2})?", form["monthly_price"]):
        return "Enter a monthly price such as 149.99."
    if form["max_streams"] is None or not 1 <= form["max_streams"] <= 10:
        return "Enter between 1 and 10 simultaneous streams."
    return None


def validate_subscription(form):
    if form["account_id"] is None or form["plan_id"] is None:
        return "Choose an account and a plan."
    if form["start_date"] is None:
        return "Enter a start date."
    if form["end_date"] is not None and form["end_date"] <= form["start_date"]:
        return "The end date must be after the start date."
    if form["status"] not in SUBSCRIPTION_STATUSES:
        return "Choose a status from the list."
    return None