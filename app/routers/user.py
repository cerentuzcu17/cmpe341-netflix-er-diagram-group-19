"""Catalog, watchlist and viewing history routes."""

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse, Response

from app import artwork, auth, curated, database
from app.templating import flash, render
from app.validation import CONTENT_TYPES, parse_int, validate_playback_progress

router = APIRouter()

# Catalog titles with their genres.
CATALOG = """
    SELECT t.title_id, t.title_name, t.description, t.content_type,
           t.release_year, t.age_restriction, t.movie_duration_seconds,
           coalesce(array_agg(g.genre_name ORDER BY g.genre_name) FILTER (WHERE g.genre_id IS NOT NULL), '{}') AS genres
    FROM content_title t
    LEFT JOIN genre_assignment ga ON ga.title_id = t.title_id
    LEFT JOIN genre g ON g.genre_id = ga.genre_id
    WHERE t.age_restriction <= %s
    GROUP BY t.title_id
    ORDER BY t.title_name
"""

# Most watched titles within the age limit.
POPULAR = """
    SELECT t.title_id, t.title_name, t.description, t.content_type,
           t.release_year, t.age_restriction, t.movie_duration_seconds,
           count(v.history_id) AS viewing_records
    FROM content_title t
    JOIN viewing_history v ON v.title_id = t.title_id
    WHERE t.age_restriction <= %s
    GROUP BY t.title_id
    ORDER BY viewing_records DESC, t.title_name
    LIMIT 10
"""

# NULL parameters disable optional filters.
BROWSE = """
    SELECT t.title_id, t.title_name, t.description, t.content_type,
           t.release_year, t.age_restriction, t.movie_duration_seconds
    FROM content_title t
    WHERE t.age_restriction <= %(age_limit)s
      AND (%(name_pattern)s::text IS NULL OR t.title_name ILIKE %(name_pattern)s)
      AND (%(content_type)s::text IS NULL OR t.content_type = %(content_type)s)
      AND (%(genre_id)s::integer IS NULL OR EXISTS (
            SELECT 1 FROM genre_assignment ga WHERE ga.title_id = t.title_id AND ga.genre_id = %(genre_id)s))
    ORDER BY t.title_name
"""

# Viewing history with movie or episode duration.
HISTORY = """
    SELECT v.history_id, v.episode_id, v.progress_seconds, v.viewed_at,
           t.title_id, t.title_name, t.description, t.content_type,
           t.release_year, t.age_restriction, t.movie_duration_seconds,
           e.season_number, e.episode_number, e.episode_title,
           coalesce(e.duration_seconds, t.movie_duration_seconds) AS duration_seconds
    FROM viewing_history v
    JOIN content_title t ON t.title_id = v.title_id
    LEFT JOIN episode e ON e.episode_id = v.episode_id
    WHERE v.profile_id = %s AND t.age_restriction <= %s
    ORDER BY v.viewed_at DESC, v.history_id DESC
"""

# Latest viewing record per title, if unfinished.
CONTINUE_WATCHING = """
    SELECT * FROM (
        SELECT DISTINCT ON (v.title_id)
               v.history_id, v.episode_id, v.progress_seconds, v.viewed_at,
               t.title_id, t.title_name, t.description, t.content_type,
               t.release_year, t.age_restriction, t.movie_duration_seconds,
               e.season_number, e.episode_number, e.episode_title,
               coalesce(e.duration_seconds, t.movie_duration_seconds) AS duration_seconds
        FROM viewing_history v
        JOIN content_title t ON t.title_id = v.title_id
        LEFT JOIN episode e ON e.episode_id = v.episode_id
        WHERE v.profile_id = %s AND t.age_restriction <= %s
        ORDER BY v.title_id, v.viewed_at DESC, v.history_id DESC
    ) latest
    WHERE progress_seconds < duration_seconds
    ORDER BY viewed_at DESC
"""

WATCHLIST = """
    SELECT t.title_id, t.title_name, t.description, t.content_type,
           t.release_year, t.age_restriction, t.movie_duration_seconds,
           w.date_added
    FROM watchlist_item w
    JOIN content_title t ON t.title_id = w.title_id
    WHERE w.profile_id = %s AND t.age_restriction <= %s
    ORDER BY w.date_added DESC, t.title_name
"""

VISIBLE_TITLE = """
    SELECT t.title_id, t.title_name, t.description, t.content_type,
           t.release_year, t.age_restriction, t.movie_duration_seconds
    FROM content_title t
    WHERE t.title_id = %s AND t.age_restriction <= %s
"""


def redirect(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=303)


def safe_next(path: str, default: str) -> str:
    """Allow only local redirects."""
    if path.startswith("/") and not path.startswith("//") and "\\" not in path and path.isprintable():
        return path
    return default


def visible_title_or_error(title_id: int, profile: dict) -> dict:
    title = database.fetch_one(VISIBLE_TITLE, (title_id, profile["max_age_restriction"]))
    if title is None:
        if database.fetch_one("SELECT 1 FROM content_title WHERE title_id = %s", (title_id,)):
            raise HTTPException(status_code=403, detail="This title is not available for the selected profile.")
        raise HTTPException(status_code=404)
    return title


@router.get("/home")
def home(request: Request, profile: dict = Depends(auth.current_profile)):
    age_limit = profile["max_age_restriction"]
    titles = database.fetch_all(CATALOG, (age_limit,))
    by_name = {t["title_name"]: t for t in titles}

    def named(names):
        return [by_name[name] for name in names if name in by_name]

    def with_genres(*genres):
        return [t for t in titles if set(genres) <= set(t["genres"])]

    watchlist = database.fetch_all(WATCHLIST, (profile["profile_id"], age_limit))
    # Home page rows: heading, titles and optional link.
    rows = [
        ("Continue Watching", database.fetch_all(CONTINUE_WATCHING, (profile["profile_id"], age_limit)), "/continue-watching"),
        ("My List", watchlist, "/my-list"),
        ("Popular on Netflix ER", database.fetch_all(POPULAR, (age_limit,)), None),
        ("Turkish Movies & Series", named(curated.TURKISH_TITLES), None),
        ("Romantic Comedies", with_genres("Romance", "Comedy"), None),
        ("German-Language Productions", named(curated.GERMAN_LANGUAGE_TITLES), None),
        ("Reality TV", with_genres("Reality TV"), None),
        ("Fashion & Lifestyle", with_genres("Fashion & Lifestyle"), None),
    ]
    featured_candidates = named(curated.FEATURED_TITLES) or titles
    featured = featured_candidates[0] if featured_candidates else None
    watchlist_ids = {t["title_id"] for t in watchlist}
    return render(request, "user/home.html", {
        "profile": profile,
        "featured": featured,
        "featured_in_list": featured is not None and featured["title_id"] in watchlist_ids,
        "rows": [row for row in rows if row[1]],
    })


@router.get("/browse")
def browse(request: Request, q: str = "", type: str = "", genre: str = "",
           profile: dict = Depends(auth.current_profile)):
    q = q.strip()[:100]
    # Escape SQL LIKE wildcards for literal searches.
    escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    titles = database.fetch_all(BROWSE, {
        "age_limit": profile["max_age_restriction"],
        "name_pattern": f"%{escaped}%" if q else None,
        "content_type": type if type in CONTENT_TYPES else None,
        "genre_id": parse_int(genre),
    })
    genres = database.fetch_all("SELECT genre_id, genre_name FROM genre ORDER BY genre_name")
    heading = f"Results for “{q}”" if q else {"series": "Series", "movie": "Movies"}.get(type, "Browse")
    return render(request, "user/browse.html", {
        "profile": profile, "heading": heading, "titles": titles, "genres": genres,
        "filters": {"q": q, "type": type, "genre": genre},
    })


@router.get("/titles/{title_id}")
def title_detail(request: Request, title_id: int, season: int = 0, episode: int = 0,
                 profile: dict = Depends(auth.current_profile)):
    title = visible_title_or_error(title_id, profile)
    genres = database.fetch_all(
        """
        SELECT g.genre_id, g.genre_name
        FROM genre_assignment ga JOIN genre g ON g.genre_id = ga.genre_id
        WHERE ga.title_id = %s ORDER BY g.genre_name
        """,
        (title_id,),
    )
    episodes = database.fetch_all(
        """
        SELECT episode_id, episode_title, season_number, episode_number, duration_seconds
        FROM episode WHERE series_title_id = %s ORDER BY season_number, episode_number
        """,
        (title_id,),
    )
    # Latest progress per episode; movies use key 0.
    latest = database.fetch_all(
        """
        SELECT DISTINCT ON (episode_id) episode_id, progress_seconds, viewed_at
        FROM viewing_history
        WHERE profile_id = %s AND title_id = %s
        ORDER BY episode_id, viewed_at DESC, history_id DESC
        """,
        (profile["profile_id"], title_id),
    )
    progress = {row["episode_id"] or 0: row["progress_seconds"] for row in latest}
    last_watched = max(latest, key=lambda row: row["viewed_at"], default=None)
    in_list = database.fetch_one(
        "SELECT 1 FROM watchlist_item WHERE profile_id = %s AND title_id = %s", (profile["profile_id"], title_id)
    ) is not None

    # Default to the last watched episode or the first available one.
    if not episode and last_watched and last_watched["episode_id"]:
        episode = last_watched["episode_id"]
        season = season or next(e["season_number"] for e in episodes if e["episode_id"] == episode)
    seasons = sorted({e["season_number"] for e in episodes})
    selected_season = season if season in seasons else (seasons[0] if seasons else None)
    season_episodes = [e for e in episodes if e["season_number"] == selected_season]
    selected_episode = next((e for e in season_episodes if e["episode_id"] == episode), None)
    if selected_episode is None and season_episodes:
        selected_episode = season_episodes[0]

    return render(request, "user/title_detail.html", {
        "profile": profile, "title": title, "genres": genres, "in_list": in_list,
        "seasons": seasons, "selected_season": selected_season, "episodes": season_episodes,
        "selected_episode": selected_episode, "progress": progress, "episode_count": len(episodes),
    })


@router.post("/titles/{title_id}/progress", dependencies=[Depends(auth.verify_csrf)])
def save_progress(request: Request, title_id: int, progress_seconds: str = Form(""), episode_id: str = Form(""),
                  profile: dict = Depends(auth.current_profile)):
    """Update unfinished playback or create a new viewing record."""
    title = visible_title_or_error(title_id, profile)
    back = f"/titles/{title_id}"
    selected_episode_id = parse_int(episode_id) if episode_id else None

    if title["content_type"] == "movie":
        if selected_episode_id is not None:
            raise HTTPException(status_code=400, detail="A movie has no episodes.")
        duration = title["movie_duration_seconds"]
    else:
        episode = database.fetch_one(
            "SELECT episode_id, season_number, duration_seconds FROM episode WHERE episode_id = %s AND series_title_id = %s",
            (selected_episode_id, title_id),
        )
        if episode is None:
            raise HTTPException(status_code=400, detail="Choose an episode of this series.")
        duration = episode["duration_seconds"]
        back += f"?season={episode['season_number']}&episode={episode['episode_id']}"

    progress = parse_int(progress_seconds)
    error = validate_playback_progress(progress, duration)
    if error:
        flash(request, error, "error")
        return redirect(back)

    try:
        with database.transaction() as conn:
            # Serialize progress saves for the same profile.
            conn.execute("SELECT 1 FROM profile WHERE profile_id = %s FOR NO KEY UPDATE", (profile["profile_id"],))
            latest = conn.execute(
                """
                SELECT history_id, progress_seconds
                FROM viewing_history
                WHERE profile_id = %s AND title_id = %s AND episode_id IS NOT DISTINCT FROM %s
                ORDER BY viewed_at DESC, history_id DESC
                LIMIT 1
                """,
                (profile["profile_id"], title_id, selected_episode_id),
            ).fetchone()
            if latest and latest["progress_seconds"] < duration:
                conn.execute(
                    "UPDATE viewing_history SET progress_seconds = %s, viewed_at = CURRENT_TIMESTAMP WHERE history_id = %s",
                    (progress, latest["history_id"]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO viewing_history (profile_id, title_id, episode_id, progress_seconds)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (profile["profile_id"], title_id, selected_episode_id, progress),
                )
    except database.WRITE_ERRORS as exc:
        flash(request, database.constraint_error_message(exc), "error")
        return redirect(back)

    flash(request, "Finished." if progress == duration else "Progress saved.")
    return redirect(back)


@router.get("/my-list")
def my_list(request: Request, profile: dict = Depends(auth.current_profile)):
    titles = database.fetch_all(WATCHLIST, (profile["profile_id"], profile["max_age_restriction"]))
    return render(request, "user/my_list.html", {"profile": profile, "titles": titles})


@router.post("/my-list", dependencies=[Depends(auth.verify_csrf)])
def add_to_list(request: Request, title_id: str = Form(""), return_to: str = Form(""),
                profile: dict = Depends(auth.current_profile)):
    title = visible_title_or_error(parse_int(title_id) or 0, profile)
    database.execute(
        "INSERT INTO watchlist_item (profile_id, title_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (profile["profile_id"], title["title_id"]),
    )
    flash(request, f"{title['title_name']} was added to My List.")
    return redirect(safe_next(return_to, f"/titles/{title['title_id']}"))


@router.post("/my-list/{title_id}/delete", dependencies=[Depends(auth.verify_csrf)])
def remove_from_list(request: Request, title_id: int, return_to: str = Form(""),
                     profile: dict = Depends(auth.current_profile)):
    database.execute(
        "DELETE FROM watchlist_item WHERE profile_id = %s AND title_id = %s", (profile["profile_id"], title_id)
    )
    flash(request, "Removed from My List.")
    return redirect(safe_next(return_to, "/my-list"))


@router.get("/continue-watching")
def continue_watching(request: Request, profile: dict = Depends(auth.current_profile)):
    items = database.fetch_all(CONTINUE_WATCHING, (profile["profile_id"], profile["max_age_restriction"]))
    return render(request, "user/continue_watching.html", {"profile": profile, "items": items})


@router.get("/history")
def history(request: Request, profile: dict = Depends(auth.current_profile)):
    rows = database.fetch_all(HISTORY, (profile["profile_id"], profile["max_age_restriction"]))
    return render(request, "user/history.html", {"profile": profile, "rows": rows})


@router.get("/account")
def account_page(request: Request, account: dict = Depends(auth.current_account),
                 profile: dict = Depends(auth.current_profile)):
    account_id = account["account_id"]
    subscriptions = database.fetch_all(
        """
        SELECT s.subscription_id, s.start_date, s.end_date, s.status,
               p.plan_id, p.plan_name, p.monthly_price, p.video_quality, p.max_streams
        FROM subscription s JOIN subscription_plan p ON p.plan_id = s.plan_id
        WHERE s.account_id = %s
        ORDER BY s.start_date DESC, s.subscription_id DESC
        """,
        (account_id,),
    )
    profile_count = database.fetch_one("SELECT count(*) AS n FROM profile WHERE account_id = %s", (account_id,))["n"]
    return render(request, "user/account.html", {
        "profile": profile,
        "account": account,
        "profile_count": profile_count,
        "current": next((s for s in subscriptions if s["status"] == "active"), None),
        "plans": database.fetch_all("SELECT * FROM subscription_plan ORDER BY monthly_price, plan_id"),
        "subscriptions": subscriptions,
    })


# Artwork

ARTWORK_TITLE = """
    SELECT t.title_id, t.title_name, t.age_restriction,
           coalesce(array_agg(g.genre_name ORDER BY g.genre_name) FILTER (WHERE g.genre_id IS NOT NULL), '{}') AS genres
    FROM content_title t
    LEFT JOIN genre_assignment ga ON ga.title_id = t.title_id
    LEFT JOIN genre g ON g.genre_id = ga.genre_id
    WHERE t.title_id = %s
    GROUP BY t.title_id
"""


def svg_response(svg: str, cache: str) -> Response:
    return Response(svg, media_type="image/svg+xml", headers={"Cache-Control": cache})


@router.get("/artwork/sign-in.svg")
def sign_in_artwork():
    """Sign-in artwork using titles rated 13 or below."""
    titles = database.fetch_all(CATALOG, (13,))
    return svg_response(artwork.mosaic(titles), "public, max-age=600")


@router.get("/artwork/{title_id}.svg")
def title_artwork(title_id: int, style: str = "card", episode: int = 0,
                  profile: dict = Depends(auth.current_profile)):
    # Do not cache artwork because age limits vary by profile.
    title = database.fetch_one(ARTWORK_TITLE, (title_id,))
    if title is None or title["age_restriction"] > profile["max_age_restriction"]:
        return svg_response(artwork.fallback(), "no-store")
    svg = artwork.render(title["title_id"], title["title_name"], title["genres"],
                         style if style in ("card", "backdrop", "episode") else "card", episode)
    return svg_response(svg, "no-store")
