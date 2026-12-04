"""Dependencies and helpers for the screens: session, signed-in user, roles, operations, rendering."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from los.operations import Outcome, call_operation, open_session

COOKIE = "los_user"
FLASH_COOKIE = "los_flash"
TEMPLATES = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
# A random key at start when the environment gives none. A key is never in the code.
_KEY = (os.environ.get("LOS_SESSION_KEY") or secrets.token_hex(32)).encode()


def sign(value: str) -> str:
    """Return `value.signature`. The signature is an HMAC of the value."""
    return f"{value}.{hmac.new(_KEY, value.encode(), hashlib.sha256).hexdigest()}"


def unsign(signed: str | None) -> str | None:
    """Return the value of a signed text, or `None` when the text is absent or the signature is wrong."""
    if not signed or "." not in signed:
        return None
    value, _, _signature = signed.rpartition(".")
    if hmac.compare_digest(sign(value), signed):
        return value
    return None


def redirect(url: str, flash: str | None = None) -> RedirectResponse:
    """Answer with a redirect after a POST (post, redirect, get). A flash message shows once on the next page."""
    response = RedirectResponse(url, status_code=303)
    if flash:
        response.set_cookie(FLASH_COOKIE, flash, httponly=True, samesite="lax")
    return response


async def get_session(request: Request) -> AsyncIterator[Any]:
    """Open the runtime for the request and close it after the response."""
    state = request.app.state
    with open_session(state.db_path, state.reference_dir) as session:
        request.state.session = session
        yield session


def operate(
    request: Request,
    name: str,
    *,
    path: dict[str, str] | None = None,
    query: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
) -> Outcome:
    """Call one operation as the signed-in user. The route gives the name as plain text."""
    session = request.state.session
    user = getattr(request.state, "user", None)
    user_id = user["user_id"] if user else None
    call = call_operation  # check_api_parity: ignore (the shared helper)
    return call(
        session, user_id, name, path=path, query=query, body=body
    )  # check_api_parity: ignore (the shared helper)


SessionDep = Annotated[Any, Depends(get_session)]


async def current_user(request: Request, _session: SessionDep) -> dict:
    """The signed-in user. Redirect to the sign-in page when the cookie is absent or wrong."""
    user_id = unsign(request.cookies.get(COOKIE))
    if user_id:
        outcome = operate(request, "users.get", path={"user_id": user_id})
        if outcome.ok:
            request.state.user = outcome.data
            return outcome.data
    raise HTTPException(status_code=303, headers={"Location": "/sign-in"})


UserDep = Annotated[dict, Depends(current_user)]


def require_role(*roles: str):
    """A dependency that gives 403 when the user has none of the roles."""

    async def check(user: UserDep) -> dict:
        if roles and not set(roles) & set(user["roles"]):
            raise HTTPException(status_code=403, detail="Your role does not allow this page.")
        return user

    return check


def navigation(request: Request, user: dict | None) -> list[dict]:
    """The navigation entries that the user may see."""
    roles = set(user["roles"]) if user else set()
    return [
        {"label": label, "path": path, "text": text}
        for label, path, entry_roles, text in request.app.state.nav
        if not entry_roles or roles & set(entry_roles)
    ]


def render(request: Request, template: str, status_code: int = 200, **context: Any) -> HTMLResponse:
    """Render a page with the user, the navigation, the facts of `system.about` and the flash message."""
    user = getattr(request.state, "user", None)
    about = operate(request, "system.about")
    flash = request.cookies.get(FLASH_COOKIE)
    context.update(
        user=user,
        nav=navigation(request, user),
        about=about.data if about.ok else {},
        flash=flash,
        error=context.get("error"),
    )
    response = TEMPLATES.TemplateResponse(request, template, context, status_code=status_code)
    if flash:
        response.delete_cookie(FLASH_COOKIE)
    return response


def error_context(outcome: Outcome) -> dict:
    """The parts of a failed outcome that a page shows: message, field messages, blockers. Never a trace."""
    error = outcome.data.get("error", {}) if isinstance(outcome.data, dict) else {}
    return {
        "message": error.get("message", "The request failed."),
        "fields": error.get("fields") or {},
        "blockers": error.get("blockers") or [],
        "code": error.get("code", ""),
    }
