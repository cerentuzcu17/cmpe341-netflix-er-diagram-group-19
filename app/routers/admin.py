"""Admin pages and database operations."""

from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from app import auth, database
from app.templating import flash, render
from app.validation import (
    AGE_RESTRICTIONS,
    SUBSCRIPTION_STATUSES,
    parse_date,
    parse_int,
    validate_episode,
    validate_plan,
    validate_subscription,
    validate_text,
    validate_title,
)

router = APIRouter(prefix="/admin", dependencies=[Depends(auth.require_admin)])
csrf = [Depends(auth.verify_csrf)]

QUERIES_FILE = Path(__file__).resolve().parents[2] / "database" / "03_queries.sql"


def redirect(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=303)


def write(request: Request, statement: str, params, success: str,
          unique: str | None = None, foreign_key: str | None = None) -> bool:
    """Run a write query and display its result."""
    try:
        changed = database.execute(statement, params)
    except database.WRITE_ERRORS as exc:
        flash(request, database.constraint_error_message(exc, unique, foreign_key), "error")
        return False
    if not changed:
        flash(request, "The record no longer exists.", "error")
        return False
    flash(request, success)
    return True


def edit_target(request: Request, query: str) -> dict | None:
    """Load the record selected for editing."""
    edit_id = parse_int(request.query_params.get("edit", ""))
    if edit_id is None:
        return None
    row = database.fetch_one(query, (edit_id,))
    if row is None:
        raise HTTPException(status_code=404)
    return row


# Dashboard

@router.get("")
def dashboard(request: Request):
    counts = database.fetch_one(
        """
        SELECT (SELECT count(*) FROM content_title) AS titles,
               (SELECT count(*) FROM episode) AS episodes,
               (SELECT count(*) FROM account) AS accounts,
               (SELECT count(*) FROM profile) AS profiles,
               (SELECT count(*) FROM subscription WHERE status = 'active') AS active_subscriptions,
               (SELECT count(*) FROM viewing_history) AS viewing_records
        """
    )
    stats = [
        ("Titles", counts["titles"]),
        ("Episodes", counts["episodes"]),
        ("Accounts", counts["accounts"]),
        ("Profiles", counts["profiles"]),
        ("Active subscriptions", counts["active_subscriptions"]),
        ("Viewing records", counts["viewing_records"]),
    ]
    recent = database.fetch_all(
        """
        SELECT v.progress_seconds, v.viewed_at, p.profile_name, a.username, t.title_name,
               e.season_number, e.episode_number
        FROM viewing_history v
        JOIN profile p ON p.profile_id = v.profile_id
        JOIN account a ON a.account_id = p.account_id
        JOIN content_title t ON t.title_id = v.title_id
        LEFT JOIN episode e ON e.episode_id = v.episode_id
        ORDER BY v.viewed_at DESC, v.history_id DESC
        LIMIT 8
        """
    )
    return render(request, "admin/dashboard.html", {"stats": stats, "recent": recent})


# Titles

def title_form(title_name, description, content_type, release_year, age_restriction, movie_duration_seconds) -> dict:
    return {
        "title_name": title_name.strip(),
        "description": description.strip(),
        "content_type": content_type,
        "release_year": parse_int(release_year),
        "age_restriction": parse_int(age_restriction),
        # Series have no movie duration.
        "movie_duration_seconds": parse_int(movie_duration_seconds) if movie_duration_seconds.strip() else None,
    }


@router.get("/titles")
def titles_page(request: Request):
    titles = database.fetch_all(
        """
        SELECT t.*, string_agg(g.genre_name, ', ' ORDER BY g.genre_name) AS genres,
               (SELECT count(*) FROM episode e WHERE e.series_title_id = t.title_id) AS episode_count
        FROM content_title t
        LEFT JOIN genre_assignment ga ON ga.title_id = t.title_id
        LEFT JOIN genre g ON g.genre_id = ga.genre_id
        GROUP BY t.title_id
        ORDER BY t.title_id
        """
    )
    edited = edit_target(request, "SELECT * FROM content_title WHERE title_id = %s")
    return render(request, "admin/titles.html", {"titles": titles, "edited": edited, "age_restrictions": AGE_RESTRICTIONS})


@router.post("/titles", dependencies=csrf)
def create_title(request: Request, title_name: str = Form(""), description: str = Form(""),
                 content_type: str = Form(""), release_year: str = Form(""), age_restriction: str = Form(""),
                 movie_duration_seconds: str = Form("")):
    form = title_form(title_name, description, content_type, release_year, age_restriction, movie_duration_seconds)
    error = validate_title(form)
    if error:
        flash(request, error, "error")
    else:
        write(request,
              """
              INSERT INTO content_title (title_name, description, content_type, release_year, age_restriction,
                                         movie_duration_seconds)
              VALUES (%(title_name)s, %(description)s, %(content_type)s, %(release_year)s, %(age_restriction)s,
                      %(movie_duration_seconds)s)
              """,
              form, f"{form['title_name']} was added.")
    return redirect("/admin/titles")


@router.post("/titles/{title_id}/edit", dependencies=csrf)
def update_title(request: Request, title_id: int, title_name: str = Form(""), description: str = Form(""),
                 content_type: str = Form(""), release_year: str = Form(""), age_restriction: str = Form(""),
                 movie_duration_seconds: str = Form("")):
    form = title_form(title_name, description, content_type, release_year, age_restriction, movie_duration_seconds)
    error = validate_title(form)
    if error:
        flash(request, error, "error")
        return redirect(f"/admin/titles?edit={title_id}")
    # The database trigger protects existing episodes and viewing records.
    if not write(request,
                 """
                 UPDATE content_title
                 SET title_name = %(title_name)s, description = %(description)s, content_type = %(content_type)s,
                     release_year = %(release_year)s, age_restriction = %(age_restriction)s,
                     movie_duration_seconds = %(movie_duration_seconds)s
                 WHERE title_id = %(title_id)s
                 """,
                 {**form, "title_id": title_id}, f"{form['title_name']} was saved."):
        return redirect(f"/admin/titles?edit={title_id}")
    return redirect("/admin/titles")


@router.post("/titles/{title_id}/delete", dependencies=csrf)
def delete_title(request: Request, title_id: int):
    # Related records are removed by ON DELETE CASCADE.
    write(request, "DELETE FROM content_title WHERE title_id = %s", (title_id,), "The title was deleted.")
    return redirect("/admin/titles")


# Episodes

def episode_form(series_title_id, episode_title, season_number, episode_number, duration_seconds) -> dict:
    return {
        "series_title_id": parse_int(series_title_id),
        "episode_title": episode_title.strip(),
        "season_number": parse_int(season_number),
        "episode_number": parse_int(episode_number),
        "duration_seconds": parse_int(duration_seconds),
    }


EPISODE_UNIQUE = "This series already has an episode with that season and episode number."


@router.get("/episodes")
def episodes_page(request: Request, series: str = ""):
    series_id = parse_int(series)
    episodes = database.fetch_all(
        """
        SELECT e.*, t.title_name,
               (SELECT count(*) FROM viewing_history v WHERE v.episode_id = e.episode_id) AS viewing_records
        FROM episode e JOIN content_title t ON t.title_id = e.series_title_id
        WHERE %(series)s::integer IS NULL OR e.series_title_id = %(series)s
        ORDER BY t.title_name, e.season_number, e.episode_number
        """,
        {"series": series_id},
    )
    series_list = database.fetch_all(
        "SELECT title_id, title_name FROM content_title WHERE content_type = 'series' ORDER BY title_name"
    )
    edited = edit_target(request, "SELECT * FROM episode WHERE episode_id = %s")
    return render(request, "admin/episodes.html", {
        "episodes": episodes, "series_list": series_list, "selected_series": series_id or "", "edited": edited,
    })


@router.post("/episodes", dependencies=csrf)
def create_episode(request: Request, series_title_id: str = Form(""), episode_title: str = Form(""),
                   season_number: str = Form(""), episode_number: str = Form(""), duration_seconds: str = Form("")):
    form = episode_form(series_title_id, episode_title, season_number, episode_number, duration_seconds)
    error = validate_episode(form)
    if error:
        flash(request, error, "error")
    else:
        write(request,
              """
              INSERT INTO episode (series_title_id, episode_title, season_number, episode_number, duration_seconds)
              VALUES (%(series_title_id)s, %(episode_title)s, %(season_number)s, %(episode_number)s, %(duration_seconds)s)
              """,
              form, "The episode was added.", unique=EPISODE_UNIQUE)
    return redirect(f"/admin/episodes?series={form['series_title_id'] or ''}")


@router.post("/episodes/{episode_id}/edit", dependencies=csrf)
def update_episode(request: Request, episode_id: int, series_title_id: str = Form(""), episode_title: str = Form(""),
                   season_number: str = Form(""), episode_number: str = Form(""), duration_seconds: str = Form("")):
    form = episode_form(series_title_id, episode_title, season_number, episode_number, duration_seconds)
    error = validate_episode(form)
    if error:
        flash(request, error, "error")
        return redirect(f"/admin/episodes?edit={episode_id}")
    # The database trigger protects existing viewing records.
    if not write(request,
                 """
                 UPDATE episode
                 SET series_title_id = %(series_title_id)s, episode_title = %(episode_title)s,
                     season_number = %(season_number)s, episode_number = %(episode_number)s,
                     duration_seconds = %(duration_seconds)s
                 WHERE episode_id = %(episode_id)s
                 """,
                 {**form, "episode_id": episode_id}, "The episode was saved.",
                 unique=EPISODE_UNIQUE,
                 foreign_key="This episode has viewing records and cannot be moved to another series."):
        return redirect(f"/admin/episodes?edit={episode_id}")
    return redirect(f"/admin/episodes?series={form['series_title_id']}")


@router.post("/episodes/{episode_id}/delete", dependencies=csrf)
def delete_episode(request: Request, episode_id: int):
    write(request, "DELETE FROM episode WHERE episode_id = %s", (episode_id,), "The episode was deleted.")
    return redirect("/admin/episodes")


# Genres

GENRE_UNIQUE = "A genre with this name already exists."


@router.get("/genres")
def genres_page(request: Request):
    genres = database.fetch_all(
        """
        SELECT g.genre_id, g.genre_name, count(ga.title_id) AS title_count
        FROM genre g LEFT JOIN genre_assignment ga ON ga.genre_id = g.genre_id
        GROUP BY g.genre_id
        ORDER BY g.genre_name
        """
    )
    edited = edit_target(request, "SELECT * FROM genre WHERE genre_id = %s")
    return render(request, "admin/genres.html", {"genres": genres, "edited": edited})


@router.post("/genres", dependencies=csrf)
def create_genre(request: Request, genre_name: str = Form("")):
    error = validate_text(genre_name, "genre name", 50)
    if error:
        flash(request, error, "error")
    else:
        write(request, "INSERT INTO genre (genre_name) VALUES (%s)", (genre_name.strip(),),
              f"{genre_name.strip()} was added.", unique=GENRE_UNIQUE)
    return redirect("/admin/genres")


@router.post("/genres/{genre_id}/edit", dependencies=csrf)
def update_genre(request: Request, genre_id: int, genre_name: str = Form("")):
    error = validate_text(genre_name, "genre name", 50)
    if error:
        flash(request, error, "error")
        return redirect(f"/admin/genres?edit={genre_id}")
    if not write(request, "UPDATE genre SET genre_name = %s WHERE genre_id = %s", (genre_name.strip(), genre_id),
                 "The genre was renamed.", unique=GENRE_UNIQUE):
        return redirect(f"/admin/genres?edit={genre_id}")
    return redirect("/admin/genres")


@router.post("/genres/{genre_id}/delete", dependencies=csrf)
def delete_genre(request: Request, genre_id: int):
    write(request, "DELETE FROM genre WHERE genre_id = %s", (genre_id,), "The genre was deleted.")
    return redirect("/admin/genres")


# Genre assignments

@router.get("/genre-assignments")
def genre_assignments_page(request: Request):
    assignments = database.fetch_all(
        """
        SELECT ga.title_id, ga.genre_id, t.title_name, g.genre_name
        FROM genre_assignment ga
        JOIN content_title t ON t.title_id = ga.title_id
        JOIN genre g ON g.genre_id = ga.genre_id
        ORDER BY t.title_name, g.genre_name
        """
    )
    return render(request, "admin/genre_assignments.html", {
        "assignments": assignments,
        "titles": database.fetch_all("SELECT title_id, title_name FROM content_title ORDER BY title_name"),
        "genres": database.fetch_all("SELECT genre_id, genre_name FROM genre ORDER BY genre_name"),
    })


@router.post("/genre-assignments", dependencies=csrf)
def create_genre_assignment(request: Request, title_id: str = Form(""), genre_id: str = Form("")):
    write(request, "INSERT INTO genre_assignment (title_id, genre_id) VALUES (%s, %s)",
          (parse_int(title_id), parse_int(genre_id)), "The genre was assigned.",
          unique="The title already has this genre.")
    return redirect("/admin/genre-assignments")


@router.post("/genre-assignments/delete", dependencies=csrf)
def delete_genre_assignment(request: Request, title_id: str = Form(""), genre_id: str = Form("")):
    write(request, "DELETE FROM genre_assignment WHERE title_id = %s AND genre_id = %s",
          (parse_int(title_id), parse_int(genre_id)), "The genre was removed from the title.")
    return redirect("/admin/genre-assignments")


# Accounts

@router.get("/accounts")
def accounts_page(request: Request):
    # Do not return password hashes.
    accounts = database.fetch_all(
        """
        SELECT a.account_id, a.username, a.email, a.role, a.created_at,
               (SELECT count(*) FROM profile p WHERE p.account_id = a.account_id) AS profile_count,
               (SELECT sp.plan_name FROM subscription s JOIN subscription_plan sp ON sp.plan_id = s.plan_id
                WHERE s.account_id = a.account_id AND s.status = 'active') AS plan_name
        FROM account a
        ORDER BY a.account_id
        """
    )
    return render(request, "admin/accounts.html", {"accounts": accounts})


# Subscription plans

PLAN_UNIQUE = "A plan with this name already exists."


def plan_form(plan_name, monthly_price, video_quality, max_streams) -> dict:
    return {
        "plan_name": plan_name.strip(),
        "monthly_price": monthly_price.strip(),
        "video_quality": video_quality.strip(),
        "max_streams": parse_int(max_streams),
    }


@router.get("/plans")
def plans_page(request: Request):
    plans = database.fetch_all(
        """
        SELECT p.*,
               count(s.subscription_id) FILTER (WHERE s.status = 'active') AS active_count,
               count(s.subscription_id) AS subscription_count
        FROM subscription_plan p LEFT JOIN subscription s ON s.plan_id = p.plan_id
        GROUP BY p.plan_id
        ORDER BY p.monthly_price, p.plan_id
        """
    )
    edited = edit_target(request, "SELECT * FROM subscription_plan WHERE plan_id = %s")
    return render(request, "admin/plans.html", {"plans": plans, "edited": edited})


@router.post("/plans", dependencies=csrf)
def create_plan(request: Request, plan_name: str = Form(""), monthly_price: str = Form(""),
                video_quality: str = Form(""), max_streams: str = Form("")):
    form = plan_form(plan_name, monthly_price, video_quality, max_streams)
    error = validate_plan(form)
    if error:
        flash(request, error, "error")
    else:
        write(request,
              """
              INSERT INTO subscription_plan (plan_name, monthly_price, video_quality, max_streams)
              VALUES (%(plan_name)s, %(monthly_price)s, %(video_quality)s, %(max_streams)s)
              """,
              form, f"The {form['plan_name']} plan was added.", unique=PLAN_UNIQUE)
    return redirect("/admin/plans")


@router.post("/plans/{plan_id}/edit", dependencies=csrf)
def update_plan(request: Request, plan_id: int, plan_name: str = Form(""), monthly_price: str = Form(""),
                video_quality: str = Form(""), max_streams: str = Form("")):
    form = plan_form(plan_name, monthly_price, video_quality, max_streams)
    error = validate_plan(form)
    if error:
        flash(request, error, "error")
        return redirect(f"/admin/plans?edit={plan_id}")
    if not write(request,
                 """
                 UPDATE subscription_plan
                 SET plan_name = %(plan_name)s, monthly_price = %(monthly_price)s,
                     video_quality = %(video_quality)s, max_streams = %(max_streams)s
                 WHERE plan_id = %(plan_id)s
                 """,
                 {**form, "plan_id": plan_id}, "The plan was saved.", unique=PLAN_UNIQUE):
        return redirect(f"/admin/plans?edit={plan_id}")
    return redirect("/admin/plans")


@router.post("/plans/{plan_id}/delete", dependencies=csrf)
def delete_plan(request: Request, plan_id: int):
    # ON DELETE RESTRICT protects plans in use.
    write(request, "DELETE FROM subscription_plan WHERE plan_id = %s", (plan_id,), "The plan was deleted.",
          foreign_key="This plan has subscriptions, so it cannot be deleted.")
    return redirect("/admin/plans")


# Subscriptions

SUBSCRIPTION_UNIQUE = "This account already has an active subscription. Cancel or expire it first."


def subscription_form(account_id, plan_id, start_date, end_date, status) -> dict:
    return {
        "account_id": parse_int(account_id),
        "plan_id": parse_int(plan_id),
        "start_date": parse_date(start_date),
        "end_date": parse_date(end_date) if end_date.strip() else None,
        "status": status,
    }


@router.get("/subscriptions")
def subscriptions_page(request: Request):
    subscriptions = database.fetch_all(
        """
        SELECT s.*, a.username, p.plan_name
        FROM subscription s
        JOIN account a ON a.account_id = s.account_id
        JOIN subscription_plan p ON p.plan_id = s.plan_id
        ORDER BY a.username, s.start_date DESC
        """
    )
    edited = edit_target(request, "SELECT * FROM subscription WHERE subscription_id = %s")
    return render(request, "admin/subscriptions.html", {
        "subscriptions": subscriptions,
        "accounts": database.fetch_all("SELECT account_id, username FROM account ORDER BY username"),
        "plans": database.fetch_all("SELECT plan_id, plan_name FROM subscription_plan ORDER BY monthly_price"),
        "statuses": SUBSCRIPTION_STATUSES,
        "edited": edited,
    })


@router.post("/subscriptions", dependencies=csrf)
def create_subscription(request: Request, account_id: str = Form(""), plan_id: str = Form(""),
                        start_date: str = Form(""), end_date: str = Form(""), status: str = Form("")):
    form = subscription_form(account_id, plan_id, start_date, end_date, status)
    error = validate_subscription(form)
    if error:
        flash(request, error, "error")
    else:
        write(request,
              """
              INSERT INTO subscription (account_id, plan_id, start_date, end_date, status)
              VALUES (%(account_id)s, %(plan_id)s, %(start_date)s, %(end_date)s, %(status)s)
              """,
              form, "The subscription was added.", unique=SUBSCRIPTION_UNIQUE)
    return redirect("/admin/subscriptions")


@router.post("/subscriptions/{subscription_id}/edit", dependencies=csrf)
def update_subscription(request: Request, subscription_id: int, account_id: str = Form(""), plan_id: str = Form(""),
                        start_date: str = Form(""), end_date: str = Form(""), status: str = Form("")):
    form = subscription_form(account_id, plan_id, start_date, end_date, status)
    error = validate_subscription(form)
    if error:
        flash(request, error, "error")
        return redirect(f"/admin/subscriptions?edit={subscription_id}")
    if not write(request,
                 """
                 UPDATE subscription
                 SET account_id = %(account_id)s, plan_id = %(plan_id)s, start_date = %(start_date)s,
                     end_date = %(end_date)s, status = %(status)s
                 WHERE subscription_id = %(subscription_id)s
                 """,
                 {**form, "subscription_id": subscription_id}, "The subscription was saved.",
                 unique=SUBSCRIPTION_UNIQUE):
        return redirect(f"/admin/subscriptions?edit={subscription_id}")
    return redirect("/admin/subscriptions")


@router.post("/subscriptions/{subscription_id}/delete", dependencies=csrf)
def delete_subscription(request: Request, subscription_id: int):
    write(request, "DELETE FROM subscription WHERE subscription_id = %s", (subscription_id,),
          "The subscription was deleted.")
    return redirect("/admin/subscriptions")


# Reports

REPORTS = [
    {"name": "Titles and their genres", "technique": "JOIN",
     "question": "Each content title with its genres (content_title, genre_assignment, genre)."},
    {"name": "Active subscriptions per plan", "technique": "GROUP BY and ORDER BY",
     "question": "Number of active subscriptions for every plan, including plans with none."},
    {"name": "Titles above the average viewing count", "technique": "Subquery",
     "question": "Titles with more viewing records than the catalog average (titles never viewed count as 0)."},
]


def report_queries() -> list[str]:
    """Read the three report queries from the SQL file."""
    statements = []
    for chunk in QUERIES_FILE.read_text(encoding="utf-8").split(";"):
        lines = [line for line in chunk.strip().splitlines() if not line.lstrip().startswith("--")]
        if lines:
            statements.append("\n".join(lines).strip())
    return statements


@router.get("/reports")
def reports_page(request: Request):
    reports = []
    for number, (info, sql) in enumerate(zip(REPORTS, report_queries(), strict=True), start=1):
        reports.append({**info, "number": number, "sql": sql, "rows": database.fetch_all(sql)})
    return render(request, "admin/reports.html", {"reports": reports})
