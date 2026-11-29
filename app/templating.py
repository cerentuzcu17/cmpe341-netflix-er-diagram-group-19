from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.security import get_csrf_token
from app.validation import age_label

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def format_duration(seconds):
    if not seconds:
        return ""
    hours, minutes = divmod(round(seconds / 60), 60)
    return f"{hours}h {minutes}m" if hours else f"{minutes}m"


def format_clock(seconds):
    hours, rest = divmod(seconds or 0, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


def progress_percent(progress, duration):
    if not progress or not duration:
        return 0
    return max(0, min(100, round(progress * 100 / duration)))


AVATAR_HUES = (212, 0, 45, 140, 275, 25)


def avatar_hue(profile_id):
    return AVATAR_HUES[profile_id % len(AVATAR_HUES)]


def format_date(value, with_time=False):
    if value is None:
        return ""
    return value.strftime("%d %b %Y, %H:%M" if with_time else "%d %b %Y")


templates.env.filters.update(
    duration=format_duration,
    clock=format_clock,
    percent=progress_percent,
    hue=avatar_hue,
    date=format_date,
    age_label=age_label,
)


def flash(request, message, category="success"):
    request.session.setdefault("flash", []).append({
        "message": message, "category": category
    })


def render(request: Request, template, context=None, status_code=200):
    context = dict(context or {})
    context["session_user"] = {
        "username": request.session.get("username"),
        "role": request.session.get("role"),
        "profile_name": request.session.get("profile_name"),
    }
    context["csrf_token"] = get_csrf_token(request.session)
    context["flash_messages"] = request.session.pop("flash", [])
    return templates.TemplateResponse(request, template, context, status_code=status_code)