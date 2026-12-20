"""Intake: take an application from first contact to underwriting.

Specification Part II sections 3.3, 6.1 and 6.2; requirements 001 and 059. Each function takes `rt` and `by`
(the acting user ID). A function that changes facts ends with `run_rules`. The deadline engine runs from
the events that these functions record.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

import los.deadlines.conditions  # noqa: F401 - the imports register the deadline handler and the functions
import los.deadlines.engine  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.db.loader import after_seed
from los.errors import FactError, WorkflowError
from los.facts import FactStore
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.services.facts import application_of, create_row, record_facts
from los.spec import implements
from los.types import money, new_id
from los.workflow.events import Event, record_event
from los.workflow.states import allowed_next, status_of, transition

STATED = "applicant_stated"
OBSERVED = "staff_observed"
# Each assignment attribute of `application` and the role that its user must have. The officer comes first.
ASSIGNMENT_ROLES = {"assigned_officer_user_id": "loan_officer", "assigned_csr_user_id": "customer_service_rep"}
NUMBER = "application_number"
# The actor of a number that the product gives to an application that has none.
SYSTEM_USER = "system"
# The applications with no number, in the order of their IDs.
_UNNUMBERED = (
    "SELECT id, created_at FROM application WHERE id NOT IN"
    " (SELECT entity_id FROM fact WHERE entity = 'application' AND attribute = 'application_number') ORDER BY rowid"
)


@dataclass(frozen=True)
class PartyLink:
    """The result of `add_party`: the party row and the row of its role on the application."""

    party_id: str
    link_id: str


@implements("001", "028")
def create_application(rt: Runtime, *, by: str, channel: str, received_at: datetime | None = None) -> str:
    """Make an application and return its ID. The ID is a `new_id()`, so it holds no applicant data.

    The application also gets its number for people, with the year of the clock. Records EV-01 and moves the
    application from `inquiry` to `received`. A loan officer who makes the application is its loan officer. A
    customer service representative who is not a loan officer is its representative.
    """
    with transaction(rt.conn):
        # The insert comes first: it locks the database, so no other writer can take the same number.
        application_id = create_row(rt, "application", by=by, entity_id=new_id())
        _give_number(rt.conn, rt.store, application_id, rt.clock.today().year, by=by)
        when = received_at or rt.clock.now()
        record_facts(
            rt, "application", application_id, {"channel": channel, "received_at": when}, by=by, source=OBSERVED
        )
        roles = _roles_of(rt, by)
        own = next((name for name, role in ASSIGNMENT_ROLES.items() if role in roles), None)
        if own:
            record_facts(rt, "application", application_id, {own: by}, by=by, source=OBSERVED)
        record_event(rt, application_id, "EV-01", by=by, occurred_at=when, payload={"channel": channel})
        transition(rt, application_id, "received", by=by, occurred_at=when, reason="Application received.")
        run_rules(rt, application_id, by=by)
    return application_id


@after_seed
@implements("001")
def number_applications(conn: sqlite3.Connection, store: FactStore) -> None:
    """Give a number to each application that has none: an application of the seed. The load of the seed calls it.

    The order is the order of the application IDs, so the same seed always gives the same numbers. The year is
    the year of the receipt of the application, or of its row when no receipt time is on file. The caller holds
    the transaction.
    """
    zone = ZoneInfo(INSTITUTION_ZONE)
    for row in conn.execute(_UNNUMBERED).fetchall():
        received = store.get("application", row["id"], "received_at")
        moment = received.value if received else None
        if not isinstance(moment, datetime):
            moment = datetime.fromisoformat(row["created_at"])
        _give_number(conn, store, row["id"], moment.astimezone(zone).year, by=SYSTEM_USER)


def _give_number(conn: sqlite3.Connection, store: FactStore, application_id: str, year: int, *, by: str) -> None:
    """Set the number `A-<year>-<four digits>`: one more than the highest number of that year on file."""
    prefix = f"A-{year}-"
    highest = conn.execute(
        "SELECT max(CAST(substr(value, ?) AS INTEGER)) FROM fact"
        " WHERE entity = 'application' AND attribute = ? AND value LIKE ?",
        (len(prefix) + 1, NUMBER, f"{prefix}%"),
    ).fetchone()[0]
    store.set(
        "application",
        application_id,
        NUMBER,
        f"{prefix}{(highest or 0) + 1:04d}",
        source="system_derived",
        collected_by=by,
        verification_status="derived",
    )


@implements("028")
def assign(
    rt: Runtime, application_id: str, users: Mapping[str, str], *, by: str, change_reason: str | None = None
) -> None:
    """Set the loan officer, the representative, or the two. `users` maps an assignment attribute to a user ID.

    Each user must have the role of the attribute. If one does not, nothing is written and `FactError` rises. A
    change of a user who is already set needs a `change_reason`, as each change of a fact does.
    """
    _require_application(rt, application_id)
    for attribute, user_id in users.items():
        role = ASSIGNMENT_ROLES[attribute]
        if role not in _roles_of(rt, user_id):
            field = f"application.{attribute}"
            raise FactError(f"{field}: choose a user who has the role {role}.", field=field)
    with transaction(rt.conn):
        reason = (change_reason or "").strip() or None
        record_facts(rt, "application", application_id, users, by=by, source=OBSERVED, change_reason=reason)
        run_rules(rt, application_id, by=by)


def add_party(
    rt: Runtime,
    application_id: str,
    party: str | Mapping[str, Any],
    role: str,
    liability: str,
    signs_note: bool,
    *,
    by: str,
    source: str = STATED,
) -> PartyLink:
    """Put a party on the application. `party` is the ID of a known party, or the facts of a new party."""
    _require_application(rt, application_id)
    with transaction(rt.conn):
        if isinstance(party, str):
            if rt.conn.execute("SELECT 1 FROM party WHERE id = ?", (party,)).fetchone() is None:
                raise FactError(f"The party '{party}' does not exist.")
            party_id = party
        else:
            party_id = create_row(rt, "party", by=by)
        link_id = create_row(
            rt, "application_party", by=by, parents={"application_id": application_id, "party_id": party_id}
        )
        record_facts(
            rt,
            "application_party",
            link_id,
            {"role": role, "liability": liability, "signs_note": signs_note},
            by=by,
            source=source,
        )
        # Use the party role to decide whether these facts count as applicant TRID elements.
        if not isinstance(party, str):
            record_facts(rt, "party", party_id, party, by=by, source=source)
        run_rules(rt, application_id, by=by)
    return PartyLink(party_id, link_id)


def add_credit_request(
    rt: Runtime,
    application_id: str,
    facts: Mapping[str, Any],
    purposes: Sequence[Mapping[str, Any]],
    *,
    by: str,
    source: str = STATED,
) -> str:
    """Make a credit request with its purposes and return its ID.

    The purpose amounts must add up to `requested_amount`. If they do not, nothing is written and `FactError` rises.
    """
    _require_application(rt, application_id)
    if "requested_amount" not in facts:
        raise FactError("credit_request.requested_amount: give the requested amount.")
    requested = money(facts["requested_amount"])
    if not purposes:
        raise FactError("purpose_allocation: give at least one purpose.")
    total = Decimal(0)
    for purpose in purposes:
        if "amount" not in purpose:
            raise FactError("purpose_allocation.amount: give the amount of each purpose.")
        total += money(purpose["amount"])
    if total != requested:
        raise FactError(
            f"purpose_allocation.amount: the purposes add up to {total}, not to the requested amount {requested}."
        )
    with transaction(rt.conn):
        request_id = create_row(rt, "credit_request", by=by, parents={"application_id": application_id})
        record_facts(rt, "credit_request", request_id, facts, by=by, source=source)
        for purpose in purposes:
            allocation_id = create_row(rt, "purpose_allocation", by=by, parents={"credit_request_id": request_id})
            record_facts(rt, "purpose_allocation", allocation_id, purpose, by=by, source=source)
        run_rules(rt, application_id, by=by)
    return request_id


def add_collateral(
    rt: Runtime,
    credit_request_id: str,
    collateral: Mapping[str, Any],
    link: Mapping[str, Any],
    *,
    by: str,
    source: str = STATED,
) -> tuple[str, str]:
    """Make a collateral and link it to the credit request. Return `(collateral_id, collateral_link_id)`."""
    applications = application_of(rt, "credit_request", credit_request_id)
    if not applications:
        raise FactError(f"The credit request '{credit_request_id}' does not exist.")
    with transaction(rt.conn):
        collateral_id = create_row(rt, "collateral", by=by)
        link_id = create_row(
            rt,
            "collateral_link",
            by=by,
            parents={"credit_request_id": credit_request_id, "collateral_id": collateral_id},
        )
        record_facts(rt, "collateral", collateral_id, collateral, by=by, source=source)
        record_facts(rt, "collateral_link", link_id, link, by=by, source=source)
        for application_id in applications:
            run_rules(rt, application_id, by=by)
    return collateral_id, link_id


def record_intent_to_proceed(rt: Runtime, application_id: str, *, by: str, method: str, who: str) -> Event:
    """Record EV-06: the applicant said that they want to proceed. `method` and `who` go in the payload."""
    if not method or not who:
        raise FactError("Intent to proceed: give the method and the person (who).")
    _require_application(rt, application_id)
    return record_event(rt, application_id, "EV-06", by=by, payload={"method": method, "who": who})


def mark_incomplete(rt: Runtime, application_id: str, missing_items: Sequence[str], *, by: str) -> Event:
    """Move a `received` application to `incomplete`. The caller sends the notice N-02."""
    if not missing_items:
        raise FactError("List the missing items.")
    return transition(rt, application_id, "incomplete", by=by, reason="Missing items: " + "; ".join(missing_items))


def items_supplied(rt: Runtime, application_id: str, *, by: str, items: Sequence[str] = ()) -> Event:
    """Move an `incomplete` application back to `received` after the applicant supplied items."""
    reason = "Items supplied: " + "; ".join(items) if items else "Items supplied."
    return transition(rt, application_id, "received", by=by, reason=reason)


@implements("059")
def mark_complete(rt: Runtime, application_id: str, *, by: str) -> Event:
    """Mark the application complete: set `completed_at`, record EV-04, then go to `complete` and `underwriting`.

    Return the EV-04 event. Require a linked party and a credit request. A missing item or a status other than
    `received` raises `WorkflowError` before any state, fact, event or deadline changes.
    """
    status = status_of(rt, application_id)
    if status != "received":
        raise WorkflowError(f"The application is '{status}'. Only a received application can be marked complete.")
    missing = []
    if not rt.conn.execute("SELECT 1 FROM application_party WHERE application_id = ?", (application_id,)).fetchone():
        missing.append("a linked party")
    if not rt.conn.execute("SELECT 1 FROM credit_request WHERE application_id = ?", (application_id,)).fetchone():
        missing.append("a credit request")
    if missing:
        raise WorkflowError("Add " + " and ".join(missing) + " before marking the application complete.")
    with transaction(rt.conn):
        when = rt.clock.now()
        record_facts(rt, "application", application_id, {"completed_at": when}, by=by, source=OBSERVED)
        event = record_event(rt, application_id, "EV-04", by=by, occurred_at=when)
        transition(rt, application_id, "complete", by=by, occurred_at=when, reason="Application complete.")
        transition(rt, application_id, "underwriting", by=by, occurred_at=when, reason="Underwriting starts.")
        run_rules(rt, application_id, by=by)
    return event


def withdraw(rt: Runtime, application_id: str, *, by: str) -> Event:
    """Record that the applicant withdrew (EV-12) and move the application to `withdrawn`."""
    status = status_of(rt, application_id)
    with transaction(rt.conn):
        if "withdrawn" not in allowed_next(status):
            raise WorkflowError(f"The application is '{status}' and cannot be withdrawn.")
        event = record_event(rt, application_id, "EV-12", by=by)
        transition(rt, application_id, "withdrawn", by=by, occurred_at=event.occurred_at, reason="Applicant withdrew.")
    return event


def _roles_of(rt: Runtime, user_id: str) -> list[str]:
    """The roles of a user. An unknown user has no role."""
    row = rt.conn.execute("SELECT roles FROM app_user WHERE user_id = ?", (user_id,)).fetchone()
    return json.loads(row["roles"]) if row else []


def _require_application(rt: Runtime, application_id: str) -> None:
    if rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise FactError(f"The application '{application_id}' does not exist.")
