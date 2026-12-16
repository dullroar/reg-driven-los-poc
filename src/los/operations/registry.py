"""The operation registry: the one way in for the API and the screens (architecture section 13.1).

An operation is a function with `@operation(name, method, path, ...)`. `call_operation` finds it, loads the user,
checks the roles, checks and decodes the body, runs the handler and turns the result into JSON-ready data.
The mapping from the error classes of the product to HTTP statuses is in `outcome_for_error` and nowhere else.
"""

from __future__ import annotations

import dataclasses
import importlib
import json
import pkgutil
import sqlite3
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any

from los.clock import FixedClock
from los.errors import ControlError, FactError, RestrictedError, WorkflowError
from los.runtime import Runtime, close_runtime, open_runtime
from los.types import decode

DEMO_NOW_KEY = "demo_now"
OK = 200
# Body types that are not decoded from text.
PASS_THROUGH = ("Object", "List")
# A user with only this role reads these groups and these operations, and no other `GET` operation. The monitoring
# read stays here so that the store refuses it and writes the attempt to the access log (MI-2). A step that adds an
# operation of the appraiser desk adds its name to `APPRAISER_READS`.
APPRAISER = "appraiser"
APPRAISER_GROUPS = ("users.", "system.", "catalog.")
APPRAISER_READS = frozenset({"monitoring.get", "worklists.mine", "valuations.mine", "valuations.desk_item"})
# The `POST` operations that a user with only read-only roles can call (the mark `read_only_allowed`). Such an
# operation changes no data of a loan. The one operation records feedback about a page (decision D-1).
READ_ONLY_POSTS = frozenset({"feedback.record"})


class NotFound(Exception):
    """The operation or the thing does not exist (404)."""


class BadRequest(Exception):
    """The call is not well formed in a way that only the handler can see (400)."""

    def __init__(self, message: str, fields: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.fields = fields or {}


class GateBlocked(Exception):
    """A gate blocks the act (409). `result` has `blockers`: each has `code`, `text` and `spec_id`."""

    def __init__(self, result: Any) -> None:
        super().__init__("a gate blocks this act")
        self.result = result


@dataclass
class Outcome:
    """The answer of `call_operation`: an HTTP status and JSON-ready data."""

    status: int
    data: Any

    @property
    def ok(self) -> bool:
        """True for status 200."""
        return self.status == OK


@dataclass
class Call:
    """What a handler gets."""

    rt: Runtime
    user: dict[str, Any] | None
    path: dict[str, str] = field(default_factory=dict)
    query: dict[str, str] = field(default_factory=dict)
    body: dict[str, Any] = field(default_factory=dict)


@dataclass
class Operation:
    """One registered operation."""

    name: str
    method: str
    path: str
    summary: str
    roles: tuple[str, ...]
    public: bool
    body: dict[str, str]
    handler: Callable[[Call], Any]
    read_only_allowed: bool = False
    unavailable_role_review: str = ""


# The registry. A test can add an operation and remove it again.
REGISTRY: dict[str, Operation] = {}
_MODULES_LOADED = False
_MODULES_LOCK = threading.RLock()


def unavailable_role_review(message: str) -> Callable[[Callable[[Call], Any]], Callable[[Call], Any]]:
    """Declare a fail-closed policy-review response for a native candidate role."""
    if not isinstance(message, str) or not message.strip():
        raise ValueError("A policy-review reason is required.")

    def mark(handler: Callable[[Call], Any]) -> Callable[[Call], Any]:
        handler.__dict__["_unavailable_role_review"] = message
        return handler

    return mark


def operation(
    name: str,
    method: str,
    path: str,
    *,
    summary: str,
    roles: tuple[str, ...] = (),
    public: bool = False,
    body: dict[str, str] | None = None,
) -> Callable[[Callable[[Call], Any]], Callable[[Call], Any]]:
    """Register a handler as an operation. Write each argument as plain text: a script reads the source.

    A name in `READ_ONLY_POSTS` gets the mark `read_only_allowed`: a user with only read-only roles can call it.
    """

    def register(handler: Callable[[Call], Any]) -> Callable[[Call], Any]:
        REGISTRY[name] = Operation(
            name,
            method,
            path,
            summary,
            tuple(roles),
            public,
            dict(body or {}),
            handler,
            name in READ_ONLY_POSTS,
            getattr(handler, "_unavailable_role_review", ""),
        )
        return handler

    return register


def _load_modules() -> None:
    global _MODULES_LOADED
    if _MODULES_LOADED:
        return
    with _MODULES_LOCK:
        if _MODULES_LOADED:
            return
        _scan_modules()
        _MODULES_LOADED = True


def _scan_modules() -> None:
    from los import operations

    for info in pkgutil.iter_modules(operations.__path__):
        importlib.import_module(f"{operations.__name__}.{info.name}")


def all_operations() -> list[Operation]:
    """Return each operation, sorted by name. It imports the modules of `los.operations` first."""
    _load_modules()
    return [REGISTRY[name] for name in sorted(REGISTRY)]


# ------------------------------------------------------------------------------------------------ JSON


def to_json(value: Any) -> Any:
    """Turn a result into JSON-ready data."""
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, datetime | date | time):
        return value.isoformat()
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {item.name: to_json(getattr(value, item.name)) for item in dataclasses.fields(value)}
    if isinstance(value, sqlite3.Row):
        return {key: to_json(value[key]) for key in value.keys()}  # noqa: SIM118 (a Row iterates over values)
    if isinstance(value, dict):
        return {str(key): to_json(item) for key, item in value.items()}
    if isinstance(value, set | frozenset):
        return sorted((to_json(item) for item in value), key=lambda item: (str(type(item)), item))
    if isinstance(value, list | tuple):
        return [to_json(item) for item in value]
    raise TypeError(f"cannot turn {type(value).__name__} into JSON")


def _refuse_float(text: str) -> Any:
    raise ValueError(f"the number {text} has a fraction or an exponent; send money, rates and ratios as text")


def parse_body(text: str) -> dict[str, Any]:
    """Read a JSON object. A number with a fraction is refused at each depth. Raise `BadRequest`."""
    try:
        value = json.loads(text, parse_float=_refuse_float)
    except ValueError as error:
        raise BadRequest(f"the body is not valid JSON: {error}") from None
    if not isinstance(value, dict):
        raise BadRequest("the body must be a JSON object")
    return value


# ---------------------------------------------------------------------------------------------- errors


def error_outcome(status: int, code: str, message: str, **more: Any) -> Outcome:
    """Make the error body `{"error": {"code": ..., "message": ..., ...}}`."""
    return Outcome(status, {"error": {"code": code, "message": message, **more}})


def _blocker(item: Any) -> dict[str, Any]:
    get = item.get if isinstance(item, dict) else lambda key, default="": getattr(item, key, default)
    return {"code": get("code", ""), "text": get("text", ""), "spec_id": get("spec_id", "")}


def outcome_for_error(error: BaseException) -> Outcome | None:
    """The table of errors of architecture section 13.1. Return `None` for a program fault."""
    if isinstance(error, BadRequest):
        return error_outcome(400, "bad_request", error.message, fields=error.fields)
    if isinstance(error, RestrictedError):
        return error_outcome(403, "restricted", error.message)
    if isinstance(error, ControlError):
        return error_outcome(403, "control", error.message, spec_ids=list(error.spec_ids))
    if isinstance(error, NotFound):
        return error_outcome(404, "not_found", str(error) or "not found")
    if isinstance(error, WorkflowError):
        return error_outcome(409, "workflow", error.message)
    if isinstance(error, GateBlocked):
        blockers = [_blocker(item) for item in getattr(error.result, "blockers", ())]
        return error_outcome(409, "gate_blocked", str(error), blockers=blockers)
    if isinstance(error, FactError):
        fields = {error.field: error.message} if error.field else {}
        return error_outcome(422, "invalid_fact", error.message, fields=fields)
    return None


# ------------------------------------------------------------------------------------------------- body


def _decode_field(value: Any, type_name: str) -> Any:
    if type_name == "Object":
        if not isinstance(value, dict):
            raise FactError("Object: expected a JSON object")
        return value
    if type_name == "List":
        if not isinstance(value, list):
            raise FactError("List: expected a JSON list")
        return value
    if type_name in ("Int", "Year") and isinstance(value, int) and not isinstance(value, bool):
        return value
    if type_name == "Bool" and isinstance(value, bool):
        return value
    if not isinstance(value, str):
        raise FactError(f"{type_name}: expected text")
    if type_name == "Text":
        return value
    return decode(value, type_name)


def check_body(op: Operation, body: dict[str, Any]) -> tuple[dict[str, Any] | None, Outcome | None]:
    """Check and decode the body. Return `(decoded, None)` or `(None, error outcome)`."""
    optional = {key: kind.endswith("?") for key, kind in op.body.items()}
    types = {key: kind.removesuffix("?") for key, kind in op.body.items()}
    problems = {key: "this field is not part of the operation" for key in body if key not in types}
    for key, is_optional in optional.items():
        if not is_optional and body.get(key) is None:
            problems[key] = "this field is required"
    if problems:
        return None, error_outcome(400, "bad_request", "the body does not match the operation", fields=problems)
    decoded: dict[str, Any] = {}
    invalid: dict[str, str] = {}
    for key, value in body.items():
        if value is None:
            continue
        try:
            decoded[key] = _decode_field(value, types[key])
        except FactError as error:
            invalid[key] = error.message
    if invalid:
        return None, error_outcome(422, "invalid_fact", "a value is not valid for its type", fields=invalid)
    return decoded, None


# ------------------------------------------------------------------------------------------- the way in


def load_user(rt: Runtime, user_id: str | None) -> dict[str, Any] | None:
    """Return `{"user_id", "display_name", "roles", "role_labels", "party_id"}` for the user, or `None`.

    `role_labels` is in the order of `roles`.
    """
    if not user_id:
        return None
    sql = "SELECT user_id, display_name, roles, party_id FROM app_user WHERE user_id = ?"
    row = rt.conn.execute(sql, (user_id,)).fetchone()
    if row is None:
        return None
    roles = json.loads(row["roles"])
    labels = {r["role"]: r["label"] for r in rt.conn.execute("SELECT role, label FROM app_role")}
    return {
        "user_id": row["user_id"],
        "display_name": row["display_name"],
        "roles": roles,
        "role_labels": [labels.get(role, role) for role in roles],
        "party_id": row["party_id"],
    }


def _reads_only(rt: Runtime, roles: list[str]) -> bool:
    """True when each role of the user is read-only. A user with no role is read-only too."""
    read_only = {r["role"] for r in rt.conn.execute("SELECT role FROM app_role WHERE read_only = 1")}
    return set(roles) <= read_only


def _outside_appraiser_reads(op: Operation, roles: list[str]) -> bool:
    """True when a user with only the role appraiser asks for a read that this role does not have."""
    if op.public or op.method != "GET" or set(roles) != {APPRAISER}:
        return False
    return not (op.name.startswith(APPRAISER_GROUPS) or op.name in APPRAISER_READS)


def call_operation(
    session: Runtime,
    user_id: str | None,
    name: str,
    *,
    path: dict[str, str] | None = None,
    query: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
) -> Outcome:
    """The one way in. It does not raise for a business reason; a program fault is not caught."""
    _load_modules()
    op = REGISTRY.get(name)
    if op is None:
        return error_outcome(404, "not_found", f"there is no operation {name}")
    user = load_user(session, user_id)
    if user is not None:
        from los.db.loader import LoadError, checked_role_catalog

        try:
            catalog = checked_role_catalog(session.conn, session.clock.today())
        except LoadError:
            if op.unavailable_role_review and op.method == "POST" and not op.public and op.roles:
                native = {row["role"] for row in session.conn.execute("SELECT role FROM app_role WHERE read_only=0")}
                if set(user["roles"]) & set(op.roles) & native:
                    return error_outcome(409, "workflow", op.unavailable_role_review)
            return error_outcome(403, "role", "The dated role catalog needs review.")
        if catalog is not None:
            user = {**user, "roles": [role for role in user["roles"] if role in catalog]}
            if not user["roles"] and not op.public:
                return error_outcome(403, "role", "No current dated role is available.")
            native_read_only = {
                row["role"] for row in session.conn.execute("SELECT role FROM app_role WHERE read_only=1")
            }
            granting_roles = [role for role in user["roles"] if not op.roles or role in op.roles]
            if (
                op.method == "POST"
                and not op.read_only_allowed
                and granting_roles
                and all(catalog[role] or role in native_read_only for role in granting_roles)
            ):
                return error_outcome(403, "role", "Your dated role can only read.")
    if user is None and not op.public:
        return error_outcome(401, "no_user", "name a known user in the header X-LOS-User")
    if user is not None and op.method == "POST" and not op.read_only_allowed and _reads_only(session, user["roles"]):
        return error_outcome(403, "role", f"{name} changes data. Your role can only read.")
    if user is not None and op.roles and not set(op.roles) & set(user["roles"]):
        return error_outcome(403, "role", f"{name} needs one of these roles: {', '.join(op.roles)}")
    if user is not None and _outside_appraiser_reads(op, user["roles"]):
        return error_outcome(403, "role", f"{name} is not part of the work of an appraiser.")
    decoded: dict[str, Any] = {}
    if op.method == "POST":
        decoded_body, refusal = check_body(op, body or {})
        if refusal is not None:
            return refusal
        decoded = decoded_body or {}
    call = Call(session, user, dict(path or {}), dict(query or {}), decoded)
    try:
        result = op.handler(call)
    except Exception as error:
        outcome = outcome_for_error(error)
        if outcome is None:
            raise
        return outcome
    return Outcome(OK, to_json(result))


def _demo_clock(db_path: str | Path | None) -> FixedClock | None:
    """Return a `FixedClock` at the value of the key `demo_now`, or `None` when the key or the table is absent."""
    from los.db.connection import connect

    conn = connect(db_path)
    try:
        sql = "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'app_setting'"
        row = None
        if conn.execute(sql).fetchone():
            row = conn.execute("SELECT value FROM app_setting WHERE key = ?", (DEMO_NOW_KEY,)).fetchone()
    finally:
        conn.close()
    return FixedClock(datetime.fromisoformat(row["value"])) if row else None


@contextmanager
def open_session(db_path: str | Path | None = None, reference_dir: str | Path | None = None) -> Iterator[Runtime]:
    """Open the runtime for one request or one command. Use the demonstration clock when the key is set."""
    rt = open_runtime(db_path, clock=_demo_clock(db_path), reference_dir=reference_dir)
    try:
        yield rt
    finally:
        close_runtime(rt)
