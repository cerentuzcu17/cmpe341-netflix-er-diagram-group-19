from fastapi import Depends, Form, HTTPException, Request

from app import database
from app.security import csrf_token_is_valid

ADMIN_ROLE = "admin"


class LoginRequired(Exception):
    pass


class ProfileRequired(Exception):
    pass


def find_account_by_username(username):
    return database.fetch_one(
        "SELECT account_id, username, password_hash, role FROM account WHERE username = %s",
        (username,)
    )


def find_account_by_id(account_id):
    return database.fetch_one(
        "SELECT account_id, username, email, role, created_at FROM account WHERE account_id = %s",
        (account_id,)
    )


def find_owned_profile(profile_id, account_id):
    return database.fetch_one(
        """SELECT profile_id, account_id, profile_name, max_age_restriction
           FROM profile WHERE profile_id = %s AND account_id = %s""",
        (profile_id, account_id)
    )


def home_path(role):
    return "/admin" if role == ADMIN_ROLE else "/profiles"


def log_in(request: Request, account):
    request.session.clear()
    request.session.update({
        "account_id": account["account_id"],
        "username": account["username"],
        "role": account["role"]
    })


def log_out(request: Request):
    request.session.clear()


def select_profile(request: Request, profile):
    request.session["profile_id"] = profile["profile_id"]
    request.session["profile_name"] = profile["profile_name"]


def current_account(request: Request):
    account_id = request.session.get("account_id")
    if account_id is None:
        raise LoginRequired()

    account = find_account_by_id(account_id)
    if account is None:
        request.session.clear()
        raise LoginRequired()

    request.session["role"] = account["role"]
    return account


def require_admin(account: dict = Depends(current_account)):
    if account["role"] != ADMIN_ROLE:
        raise HTTPException(status_code=403, detail="This page is only available to administrators.")
    return account


def current_profile(request: Request, account: dict = Depends(current_account)):
    profile_id = request.session.get("profile_id")
    if profile_id is None:
        raise ProfileRequired()

    profile = find_owned_profile(profile_id, account["account_id"])
    if profile is None:
        request.session.pop("profile_id", None)
        request.session.pop("profile_name", None)
        raise ProfileRequired()
    return profile


def verify_csrf(request: Request, csrf_token: str = Form("")):
    if not csrf_token_is_valid(request.session, csrf_token):
        raise HTTPException(status_code=403, detail="This form has expired. Reload the page and try again.")