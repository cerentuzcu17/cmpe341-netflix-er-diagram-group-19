
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app import auth
from app.database import DatabaseUnavailable
from app.security import DUMMY_HASH, verify_password
from app.templating import flash, render
from app.validation import validate_login_form

router = APIRouter()


@router.get("/login")
def login_page(request: Request):
    if request.session.get("account_id"):
        return RedirectResponse(auth.home_path(request.session.get("role")), status_code=303)
    return render(request, "login.html")


@router.post("/login", dependencies=[Depends(auth.verify_csrf)])
def login(request: Request, username: str = Form(""), password: str = Form("")):
    username = username.strip()

    def form_error(message: str, status_code: int):
        return render(request, "login.html", {"error": message, "username": username}, status_code=status_code)

    error = validate_login_form(username, password)
    if error:
        return form_error(error, 400)

    try:
        account = auth.find_account_by_username(username)
    except DatabaseUnavailable:
        return form_error("The database is not available right now. Try again in a moment.", 503)

    # Reduce timing differences for unknown usernames.
    password_ok = verify_password(account["password_hash"] if account else DUMMY_HASH, password)
    if account is None or not password_ok:
        return form_error("Incorrect username or password.", 401)

    auth.log_in(request, account)
    return RedirectResponse(auth.home_path(account["role"]), status_code=303)


@router.post("/logout", dependencies=[Depends(auth.verify_csrf)])
def logout(request: Request):
    auth.log_out(request)
    flash(request, "You have been signed out.")
    return RedirectResponse("/login", status_code=303)
