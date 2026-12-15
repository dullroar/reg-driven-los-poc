"""Dependencies and helpers for the screens: session, signed-in user, roles, operations, rendering.

Screen helpers (screen standard, parts 3 to 5). A template can use these filters: `label(code_set)`, `role_label`,
`user_name`, `name` (a reference such as `party:<id>`), `money`, `rate`, `date`, `datetime`, `yes_no`,
`or_not_recorded`, `class_label` and `spec_ref`. It can call `can(operation_name)` and `compliance_mark(mark)`.
Each value that is not known comes from an operation, one time for a request.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from types import SimpleNamespace
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from jinja2 import pass_context
from markupsafe import Markup

from los.operations import Outcome, all_operations, call_operation, open_session
from los.operations.compliance_review import can_review_application, review_role
from los.operations.local_time import local_date, local_display
from los.operations.registry import _outside_appraiser_reads, _reads_only
from los.web.forms import CLASS_NAMES, input_kind, plain_message

COOKIE = "los_user"
FLASH_COOKIE = "los_flash"
TEMPLATES = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
# A random key at start when the environment gives none. A key is never in the code.
_KEY = (os.environ.get("LOS_SESSION_KEY") or secrets.token_hex(32)).encode()

NOT_RECORDED = "Not recorded"
NOT_FOUND = "Not found"
# The mark: (text, SVG shape). The colour comes from the class `mark-<mark>` in `los.css`.
MARKS = {
    "out_of_compliance": ("Out of compliance", '<rect x="2" y="2" width="12" height="12"/>'),
    "attention": ("Attention", '<polygon points="8,1 15,14 1,14"/>'),
    "in_compliance": ("In compliance", '<circle cx="8" cy="8" r="7"/>'),
    "not_applicable": ("Does not apply", '<line x1="2" y1="8" x2="14" y2="8" stroke-width="3"/>'),
}
# The messages of an operation that say only that some field is wrong.
GENERIC_MESSAGES = ("the body does not match the operation", "a value is not valid for its type")
_FIELD_PREFIX = re.compile(r"^([a-z_]+)\.([a-z_0-9]+)(?=:| has a value:| is )")
# The request of the page that renders now. The filters read it, also inside a macro that has no context.
_REQUEST: ContextVar[Request] = ContextVar("los_screen_request")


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


def can_open_independent_review(request: Request, application_id: str) -> bool:
    """Check the signed-in user's role and assignment without requesting a review."""
    user = request.state.user
    return can_review_application(request.state.session, user, application_id, review_role(user))


def require_role(*roles: str):
    """A dependency that gives 403 when the user has none of the roles. The message names the roles."""

    async def check(request: Request, user: UserDep) -> dict:
        if roles and not set(roles) & set(user["roles"]):
            with helpers_for(request):
                labels = ", ".join(_role_label(role) for role in roles)
            raise HTTPException(
                status_code=403, detail=f"Your role does not allow this page. These roles can open it: {labels}."
            )
        return user

    return check


def require_operation(request: Request, operation_name: str) -> None:
    """Use the operation registry's role predicates before showing its write-only form."""
    operation = next(item for item in all_operations() if item.name == operation_name)
    user = request.state.user
    roles = user["roles"]
    if (
        (operation.method == "POST" and not operation.read_only_allowed and _reads_only(request.state.session, roles))
        or (operation.roles and not set(operation.roles) & set(roles))
        or _outside_appraiser_reads(operation, roles)
    ):
        raise HTTPException(status_code=403, detail="Your role cannot perform this action.")


def role_message(message: str, roles: list[dict]) -> str:
    """Put the text of a refusal by role in the words of the screen. `roles` is the result of `system.roles`."""
    labels = {item["role"]: item["label"] for item in roles}
    needs = re.fullmatch(r"[\w.]+ needs one of these roles: (.+)", message)
    if needs:
        names = ", ".join(labels.get(role, role) for role in needs.group(1).split(", "))
        return f"Your role does not allow this page. These roles can open it: {names}."
    if message.endswith("is not part of the work of an appraiser."):
        names = ", ".join(label for role, label in labels.items() if role != "appraiser")
        return f"Your role does not allow this page. These roles can open it: {names}."
    if message.endswith("Your role can only read."):
        return "Your role can only read. It cannot change data."
    return message


def navigation(request: Request, user: dict | None) -> list[dict]:
    """The navigation entries that the user may see: "Home" first, then by the number of each entry."""
    roles = set(user["roles"]) if user else set()
    ordered = sorted(request.app.state.nav, key=lambda entry: (entry[1] != "/", entry[4]))
    return [
        {"label": label, "path": path, "text": text}
        for label, path, entry_roles, text, _order in ordered
        if not entry_roles or roles & set(entry_roles)
    ]


# ------------------------------------------------------------------------------------------- the screen helpers


@contextmanager
def helpers_for(request: Request) -> Iterator[None]:
    """Let the filters read through the operations of this request."""
    token = _REQUEST.set(request)
    try:
        yield
    finally:
        _REQUEST.reset(token)


def _once(key: tuple, read: Callable[[Request], Any]) -> Any:
    """Read a value one time for a request."""
    request = _REQUEST.get()
    cache = getattr(request.state, "screen_cache", None)
    if cache is None:
        cache = request.state.screen_cache = {}
    if key not in cache:
        cache[key] = read(request)
    return cache[key]


def _absent(value: Any) -> bool:
    return value is None or (isinstance(value, str | list | tuple | dict) and not value)


def _words(code: str) -> str:
    """A last resort for a code with no label: show it as words."""
    return str(code).replace("_", " ").capitalize()


def _code_items(code_set: str) -> list[dict]:
    def read(request: Request) -> list[dict]:
        outcome = operate(request, "catalog.code_set", path={"code_set": code_set})
        return outcome.data["items"] if outcome.ok else []

    return _once(("code_items", code_set), read)


def _codes(code_set: str) -> dict[str, str]:
    return {item["code"]: item["label"] for item in _code_items(code_set)}


def nominal_from_recorded(value: Any) -> str | None:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        return None
    text = str(value)
    return next(
        (item.get("nominal_class") for item in _code_items("credit_decision.risk_rating") if item["code"] == text), None
    )


def _roles() -> dict[str, str]:
    def read(request: Request) -> dict[str, str]:
        outcome = operate(request, "system.roles")
        return {item["role"]: item["label"] for item in outcome.data["items"]} if outcome.ok else {}

    return _once(("roles",), read)


def _resolved(ref: str) -> dict:
    def read(request: Request) -> dict:
        outcome = operate(request, "names.resolve", query={"refs": ref})
        if outcome.ok and outcome.data["items"]:
            return outcome.data["items"][0]
        return {"ref": ref, "text": NOT_FOUND, "citation": "", "found": False}

    return _once(("name", ref), read)


def _operations() -> dict[str, dict]:
    def read(request: Request) -> dict[str, dict]:
        return {item["name"]: item for item in operate(request, "system.operations").data["items"]}

    return _once(("operations",), read)


def _role_label(role: str) -> str:
    return _roles().get(role) or _words(role)


# Each filter has `pass_context`. Without it, Jinja computes a filter of a constant when it compiles the template.


@pass_context
def label(_context, code: Any, code_set: str) -> str:
    return NOT_RECORDED if _absent(code) else _codes(code_set).get(str(code)) or _words(code)


@pass_context
def role_label(_context, role: str | None) -> str:
    return NOT_RECORDED if _absent(role) else _role_label(role)


@pass_context
def user_name(_context, user_id: str | None) -> str:
    if _absent(user_id):
        return NOT_RECORDED

    def read(request: Request) -> str:
        outcome = operate(request, "users.get", path={"user_id": user_id})
        return outcome.data["display_name"] if outcome.ok else NOT_FOUND

    return _once(("user", user_id), read)


@pass_context
def name(_context, reference: str | None) -> str:
    return NOT_RECORDED if _absent(reference) else _resolved(reference)["text"]


@pass_context
def spec_ref(_context, spec_id: str | None) -> str | Markup:
    """The name of a specification ID, then the ID as a link to its trace page."""
    if _absent(spec_id):
        return NOT_RECORDED
    # "DL-08 regime b" is a row of the requirement DL-08. The row has its own name; the link is the requirement.
    variant, spec_id = spec_id, spec_id.split(" ")[0]
    link = Markup('<a href="/trace/{0}">{0}</a>').format(spec_id)
    outcome = _resolved(f"spec:{variant}")
    if not outcome["found"]:
        outcome = _resolved(f"spec:{spec_id}")
    if outcome["found"]:
        title = outcome["text"].replace("right to request", "right to ask for")
        return Markup("{} ({})").format(title, link)
    # A role that cannot read names still gets the link. An ID that the specification does not hold has none.
    allowed = _can("names.resolve")
    return NOT_FOUND if allowed else link


def _number(value: Any, places: str) -> Decimal | None:
    try:
        return Decimal(str(value)).quantize(Decimal(places), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None


@pass_context
def money(_context, value: Any) -> str:
    if _absent(value):
        return NOT_RECORDED
    number = _number(value, "0.01")
    return str(value) if number is None else f"{number:,.2f} USD"


@pass_context
def rate(_context, value: Any) -> str:
    if _absent(value):
        return NOT_RECORDED
    number = _number(value, "0.001")
    return str(value) if number is None else f"{number:f} %"


@pass_context
def date(_context, value: Any) -> str:
    return NOT_RECORDED if _absent(value) else local_date(value) or "Time zone or date not recorded"


@pass_context
def date_time(_context, value: Any) -> str:
    """Show an instant in the institution zone, or a date without conversion."""
    return NOT_RECORDED if _absent(value) else local_display(value) or "Time zone or date not recorded"


@pass_context
def date_cell(context, value: Any) -> str:
    """Render an empty date cell without changing the date filter contract."""
    return "No date set" if value is None or value == "" else date(context, value)


@pass_context
def datetime_cell(context, value: Any) -> str:
    """Render an empty time cell without guessing the time zone."""
    return "No date set" if value is None or value == "" else date_time(context, value)


@pass_context
def yes_no(_context, value: Any) -> str:
    text = str(value).lower()
    if text in ("true", "y", "yes"):
        return "Yes"
    return "No" if text in ("false", "n", "no") else "Not known"


@pass_context
def or_not_recorded(_context, value: Any) -> Any:
    return NOT_RECORDED if _absent(value) else value


@pass_context
def class_label(_context, obligation_class: str | None) -> str:
    return NOT_RECORDED if _absent(obligation_class) else CLASS_NAMES.get(obligation_class, obligation_class)


def _can(operation_name: str) -> bool:
    item = _operations()[operation_name]  # an unknown name is a fault of the template
    if item["public"]:
        return True
    user = getattr(_REQUEST.get().state, "user", None)
    if user is None or (item["roles"] and not set(item["roles"]) & set(user["roles"])):
        return False
    # The registry also limits the reads of the appraiser. Ask the same function.
    return not _outside_appraiser_reads(SimpleNamespace(**item), user["roles"])


def compliance_mark(mark: str) -> Markup:
    """One compliance mark: a shape, a colour and a text (screen standard, part 5)."""
    text, shape = MARKS[mark]
    return Markup(
        f'<span class="mark mark-{mark.replace("_", "-")}">'
        f'<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">{shape}</svg> {text}</span>'
    )


def official_citation_parts(value: str | None) -> list[dict[str, str | None]]:
    """Use the same approved authority text and links on every screen, once per reference and request."""
    citation = str(value) if value else NOT_RECORDED

    def read(request: Request) -> list[dict[str, str | None]]:
        outcome = operate(request, "citations.resolve", query={"citation": citation})
        return outcome.data["parts"] if outcome.ok else [{"text": citation, "url": None}]

    return _once(("citation", citation), read)


TEMPLATES.env.filters.update(
    label=label,
    role_label=role_label,
    user_name=user_name,
    name=name,
    spec_ref=spec_ref,
    money=money,
    rate=rate,
    date=date,
    datetime=date_time,
    date_cell=date_cell,
    datetime_cell=datetime_cell,
    yes_no=yes_no,
    or_not_recorded=or_not_recorded,
    class_label=class_label,
)
TEMPLATES.env.globals.update(
    can=_can,
    compliance_mark=compliance_mark,
    official_citation_parts=official_citation_parts,
    nominal_from_recorded=nominal_from_recorded,
)


# ------------------------------------------------------------------------------------------------------ errors


def _attribute(entity: str, attribute: str) -> dict | None:
    def read(request: Request) -> dict:
        outcome = operate(request, "catalog.entity", path={"entity": entity})
        return {item["attribute"]: item for item in outcome.data["attributes"]} if outcome.ok else {}

    return _once(("entity", entity), read).get(attribute)


def _sentence(key: str, text: str) -> str:
    """One sentence for a message that no field of the page shows. It names the field by its label."""
    found = _FIELD_PREFIX.match(key + ":") or _FIELD_PREFIX.match(text)
    described = _attribute(found.group(1), found.group(2)) if found else None
    if described:
        return plain_message(described["label"], input_kind(described["type"]), text)
    return plain_message(_words(key.rpartition(".")[2]), "text", text) if key else text


def _page_fields(context: dict) -> Iterator[tuple[str, Any]]:
    """Each `(entity, field)` of the form that the page shows."""
    for group in context.get("groups") or []:
        yield from ((group["entity"], item) for item in group["fields"])
    if context.get("entity"):
        yield from ((context["entity"], item) for item in context.get("fields") or [])


def _page_error(context: dict) -> dict | None:
    """Make the error of a page ready: plain words, and each message one time (F-13)."""
    marked: list[str] = []
    raw: list[str] = []
    shown: set[str] = set()
    for entity, item in _page_fields(context):
        if not getattr(item, "error", None):
            continue
        marked.append(f"{entity}.{item.attribute}")
        raw.append(item.error)
        text = plain_message(item.label, item.kind, item.error)
        item.error = None if text in shown else text  # rows of one entity repeat; show the text one time
        shown.add(text)
    error = context.get("error")
    if not error:
        return error
    message = error.get("message", "")
    left = {
        key: text
        for key, text in (error.get("fields") or {}).items()
        if not any(key in (full, full.partition(".")[2]) for full in marked)
    }
    if error.get("code") == "role":
        message = role_message(message, [{"role": r, "label": text} for r, text in _roles().items()])
    about_a_field = message in GENERIC_MESSAGES or message in raw or any(full in message for full in marked)
    if marked and about_a_field:
        message = "Correct the marked field."
    else:
        found = _FIELD_PREFIX.match(message)
        if found:
            message = _sentence(f"{found.group(1)}.{found.group(2)}", message)
    sentences = [_sentence(key, text) for key, text in left.items()]
    sentences = list(dict.fromkeys(text for text in sentences if text != message))
    if message in GENERIC_MESSAGES:
        message = "Correct these values." if sentences else "A value is not correct."
    blockers = []
    for blocker in error.get("blockers") or []:
        spec_id = blocker.get("spec_id")
        found = _resolved(f"spec:{spec_id}") if spec_id else {"found": False, "citation": ""}
        rule_name = found["text"] if found["found"] else ""
        blockers.append({**blocker, "rule_name": rule_name, "citation": found["citation"]})
    return {**error, "message": message, "field_messages": sentences, "blockers": blockers}


def render(request: Request, template: str, status_code: int = 200, **context: Any) -> HTMLResponse:
    """Render a page with the user, the navigation, the facts of `system.about` and the flash message."""
    user = getattr(request.state, "user", None)
    about = operate(request, "system.about")
    flash = request.cookies.get(FLASH_COOKIE)
    with helpers_for(request):
        context.update(
            user=user,
            nav=navigation(request, user),
            about=about.data if about.ok else {},
            flash=flash,
            error=_page_error(context),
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
        "spec_ids": error.get("spec_ids") or [],
    }


def stop_error_context(request: Request, outcome: Outcome, *, hmda: bool = False) -> dict:
    """Enrich a refusal using the authorized read operation, preserving its API envelope."""
    error = error_context(outcome)
    if error["message"] == "a gate blocks this act":
        error["message"] = "A gate stops this act."
    error["blockers"] = [dict(blocker) for blocker in error["blockers"]]
    for blocker in error["blockers"]:
        code = blocker.get("code", "")
        if code == "G04_REASONS_NOT_REVIEWED":
            blocker["text"] = blocker.get("text", "").replace("against the file", "against the application")
        if hmda and blocker.get("spec_id") == "AR-08" and not code.startswith("G08_"):
            code = "G08_REVIEW"
        found = operate(request, "gates.stop_advice", query={"code": code})
        if found.ok:
            blocker["next_step"] = found.data.get("next_step")
    return error
