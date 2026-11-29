
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from app import auth, database
from app.templating import flash, render
from app.validation import (
    AGE_RESTRICTIONS,
    parse_int,
    validate_age_restriction,
    validate_profile_name,
)

router = APIRouter()

ACCOUNT_PROFILES = """
    SELECT profile_id, profile_name, max_age_restriction
    FROM profile
    WHERE account_id = %s
    ORDER BY profile_id
"""


def redirect(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=303)


def owned_profile_or_404(profile_id: int, account: dict) -> dict:
    profile = auth.find_owned_profile(profile_id, account["account_id"])
    if profile is None:
        raise HTTPException(status_code=404)
    return profile


def profile_form(request: Request, edited: dict | None, error: str | None = None, form: dict | None = None):
    return render(
        request,
        "user/profile_form.html",
        {"edited": edited, "age_restrictions": AGE_RESTRICTIONS, "error": error, "form": form},
        status_code=400 if error else 200,
    )


@router.get("/profiles")
def profiles_page(request: Request, manage: bool = False, account: dict = Depends(auth.current_account)):
    profiles = database.fetch_all(ACCOUNT_PROFILES, (account["account_id"],))
    return render(request, "user/profiles.html", {"profiles": profiles, "manage": manage})


@router.post("/profiles/select", dependencies=[Depends(auth.verify_csrf)])
def select_profile(request: Request, profile_id: str = Form(""), account: dict = Depends(auth.current_account)):
    profile = auth.find_owned_profile(parse_int(profile_id) or 0, account["account_id"])
    if profile is None:
        raise HTTPException(status_code=404)
    auth.select_profile(request, profile)
    return redirect("/home")


@router.get("/profiles/new")
def new_profile_page(request: Request, account: dict = Depends(auth.current_account)):
    return profile_form(request, None)


@router.post("/profiles/new", dependencies=[Depends(auth.verify_csrf)])
def create_profile(
    request: Request,
    profile_name: str = Form(""),
    max_age_restriction: str = Form(""),
    account: dict = Depends(auth.current_account),
):
    age_limit = parse_int(max_age_restriction)
    form = {"profile_name": profile_name, "max_age_restriction": age_limit}
    error = validate_profile_name(profile_name) or validate_age_restriction(age_limit)

    if error:
        return profile_form(request, None, error, form)

    try:
        # The database trigger enforces the five-profile limit.
        database.execute(
            "INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (%s, %s, %s)",
            (account["account_id"], profile_name.strip(), age_limit),
        )
    except database.WRITE_ERRORS as exc:
        return profile_form(request, None, database.constraint_error_message(exc), form)

    flash(request, f"Profile {profile_name.strip()} was added.")
    return redirect("/profiles")


@router.get("/profiles/{profile_id}/edit")
def edit_profile_page(request: Request, profile_id: int, account: dict = Depends(auth.current_account)):
    return profile_form(request, owned_profile_or_404(profile_id, account))


@router.post("/profiles/{profile_id}/edit", dependencies=[Depends(auth.verify_csrf)])
def update_profile(
    request: Request,
    profile_id: int,
    profile_name: str = Form(""),
    max_age_restriction: str = Form(""),
    account: dict = Depends(auth.current_account),
):
    edited = owned_profile_or_404(profile_id, account)
    age_limit = parse_int(max_age_restriction)
    form = {"profile_name": profile_name, "max_age_restriction": age_limit}
    error = validate_profile_name(profile_name) or validate_age_restriction(age_limit)

    if error:
        return profile_form(request, edited, error, form)

    try:
        database.execute(
            "UPDATE profile SET profile_name = %s, max_age_restriction = %s WHERE profile_id = %s AND account_id = %s",
            (profile_name.strip(), age_limit, profile_id, account["account_id"]),
        )
    except database.WRITE_ERRORS as exc:
        return profile_form(request, edited, database.constraint_error_message(exc), form)

    if request.session.get("profile_id") == profile_id:
        request.session["profile_name"] = profile_name.strip()

    flash(request, "The profile was saved.")
    return redirect("/profiles?manage=true")


@router.post("/profiles/{profile_id}/delete", dependencies=[Depends(auth.verify_csrf)])
def delete_profile(request: Request, profile_id: int, account: dict = Depends(auth.current_account)):
    # Related records are removed by ON DELETE CASCADE.
    deleted = database.execute(
        "DELETE FROM profile WHERE profile_id = %s AND account_id = %s",
        (profile_id, account["account_id"]),
    )

    if not deleted:
        raise HTTPException(status_code=404)

    if request.session.get("profile_id") == profile_id:
        request.session.pop("profile_id", None)
        request.session.pop("profile_name", None)

    flash(request, "The profile was deleted.")
    return redirect("/profiles?manage=true")
