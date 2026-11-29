import logging
import secrets
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app import database
from app.auth import LoginRequired, ProfileRequired, home_path
from app.config import Settings
from app.routers import admin, login, profiles, user
from app.templating import render

logger = logging.getLogger("netflix")


def create_app(settings=None):
    settings = settings or Settings.from_env()
    app = FastAPI(title="Netflix ER Diagram", docs_url=None, redoc_url=None, openapi_url=None)

    secret_key = settings.secret_key
    if not secret_key:
        secret_key = secrets.token_urlsafe(48)
        logger.warning("SECRET_KEY is not set. Sessions will end when the app restarts.")

    app.add_middleware(
        SessionMiddleware,
        secret_key=secret_key,
        session_cookie="netflix_er_session",
        max_age=8 * 60 * 60,
        same_site="lax",
        https_only=settings.session_https_only,
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

    app.include_router(login.router)
    app.include_router(profiles.router)
    app.include_router(user.router)
    app.include_router(admin.router)

    @app.get("/")
    def index(request: Request):
        role = request.session.get("role")
        return RedirectResponse(home_path(role) if role else "/login", status_code=303)

    @app.get("/health")
    def health():
        if database.is_available():
            return {"status": "ok", "database": "ok"}
        return JSONResponse({"status": "degraded", "database": "unavailable"}, status_code=503)

    @app.exception_handler(LoginRequired)
    def redirect_to_login(request: Request, exc):
        return RedirectResponse("/login", status_code=303)

    @app.exception_handler(ProfileRequired)
    def redirect_to_profiles(request: Request, exc):
        return RedirectResponse("/profiles", status_code=303)

    @app.exception_handler(database.DatabaseUnavailable)
    def database_unavailable(request: Request, exc):
        return render(
            request, "error.html",
            {"status_code": 503, "message": "The database is not available right now. Try again in a moment."},
            status_code=503,
        )

    @app.exception_handler(StarletteHTTPException)
    def http_error(request: Request, exc):
        messages = {
            404: "This page does not exist.",
            405: "This action is not allowed here."
        }
        message = messages.get(exc.status_code, exc.detail)
        return render(
            request, "error.html",
            {"status_code": exc.status_code, "message": message},
            status_code=exc.status_code,
        )

    return app


app = create_app()