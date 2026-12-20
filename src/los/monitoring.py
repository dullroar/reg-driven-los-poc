"""The restricted store for monitoring information (specification Part II section 3.8, MI-1, MI-2, 127).

Ethnicity, race, sex, marital status and age are collected for the government. They never reach a
credit decision. This module is the only door to that data. No rule, workflow or calculation module
imports it or names the entity.

Rules AR-07 and AR-08 decide whether the data is requested. No staff choice is an input.
Only the role `compliance` reads the data. Each read and each write is logged, allowed or not.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.errors import ControlError, RestrictedError
from los.facts import DERIVED_SOURCE
from los.rules import determinations
from los.rules.base import INDETERMINATE
from los.runtime import Runtime
from los.spec import implements
from los.types import UNKNOWN, new_id

ENTITY = "monitoring_information"
READ_ROLE = "compliance"
NOT_YET_DECIDED = "not yet decided"


@dataclass(frozen=True)
class Request:
    """Whether the institution requests monitoring information, and which rule says so."""

    requested: bool
    basis: str


@dataclass(frozen=True)
class AccessLogRow:
    log_id: int
    at: str
    user_id: str
    roles: tuple[str, ...]
    action: str
    entity: str
    application_id: str
    party_id: str
    allowed: bool
    reason: str


def _credit_requests(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute(
        "SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall()
    return [row["id"] for row in rows]


@implements("MI-1")
def should_request(rt: Runtime, application_id: str) -> Request:
    """Return `Request(requested, basis)` from the current AR-07 and AR-08 determinations."""
    requests = _credit_requests(rt, application_id)
    bases: list[str] = []
    undecided = False
    for credit_request_id in requests:
        ar07 = determinations.current(rt.conn, "AR-07", credit_request_id)
        ar08 = determinations.current(rt.conn, "AR-08", credit_request_id)
        if ar07 is None or ar07.outcome == INDETERMINATE:
            undecided = True
        elif ar07.details.get("monitoring_information_required") is True:
            bases.append(f"AR-07 for {credit_request_id}: Regulation B requires monitoring information")
        if ar08 is None or ar08.outcome == INDETERMINATE:
            undecided = True
        elif ar08.details.get("collect_demographics") is True:
            bases.append(
                f"AR-08 for {credit_request_id}: HMDA applies, so the disaggregated Regulation C Appendix B "
                "categories apply"
            )
    if bases:
        return Request(True, "; ".join(bases))
    if undecided or not requests:
        return Request(False, NOT_YET_DECIDED)
    return Request(False, "AR-07 and AR-08 do not require monitoring information")


def _log(
    rt: Runtime,
    *,
    action: str,
    application_id: str,
    party_id: str,
    by: str,
    user_roles: Iterable[str],
    allowed: bool,
    reason: str,
) -> None:
    """Write one `access_log` row and commit it."""
    with transaction(rt.conn):
        rt.conn.execute(
            "INSERT INTO access_log (at, user_id, roles, action, entity, application_id, party_id, allowed, reason)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (
                rt.clock.now().isoformat(),
                by or "unknown",
                json.dumps(sorted(set(user_roles))),
                action,
                ENTITY,
                application_id,
                party_id,
                1 if allowed else 0,
                reason,
            ),
        )


def _row_id(rt: Runtime, application_id: str, party_id: str, by: str, *, create: bool) -> str | None:
    row = rt.conn.execute(
        f"SELECT id FROM {ENTITY} WHERE application_id = ? AND party_id = ?", (application_id, party_id)
    ).fetchone()
    if row is not None:
        return str(row["id"])
    if not create:
        return None
    row_id = new_id()
    rt.conn.execute(
        f"INSERT INTO {ENTITY} (id, application_id, party_id, created_at, created_by) VALUES (?,?,?,?,?)",
        (row_id, application_id, party_id, rt.clock.now().isoformat(), by),
    )
    return row_id


def _fact_value(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    fact = rt.store.get(entity, entity_id, attribute)
    if fact is None or fact.value == UNKNOWN:
        return None
    return fact.value


def _age(rt: Runtime, application_id: str, party_id: str) -> int | None:
    """The age in whole years at the application date, or `None` when a date is missing."""
    born = _fact_value(rt, "party", party_id, "date_of_birth")
    received = _fact_value(rt, "application", application_id, "received_at")
    if born is None or received is None:
        return None
    on = received.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() if hasattr(received, "astimezone") else received
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def _recipient_status(rt: Runtime, application_id: str, party_id: str) -> str:
    """Classify the current recipient without reading restricted answers."""
    links = rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id = ? AND party_id = ?", (application_id, party_id)
    ).fetchall()
    if not links:
        return "review"
    roles = [_fact_value(rt, "application_party", row["id"], "role") for row in links]
    eligible = {"applicant", "co_applicant", "borrower", "co_borrower"}
    if not any(role in eligible for role in roles):
        return "review" if any(role is None for role in roles) else "excluded"
    kind = _fact_value(rt, "party", party_id, "party_kind")
    if kind == "individual":
        return "eligible"
    return "excluded" if kind == "legal_entity" else "review"


def _write_scope_reason(
    rt: Runtime, application_id: str, party_id: str, values: Mapping[str, Any], request: Request
) -> str:
    if not request.requested:
        return f"No rule requests monitoring information for this application ({request.basis})."
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() != "legacy":
        if source.binding_status() != "matched":
            return "The dated monitoring inquiry policy needs review."
        policy = read_los_policy_adoption(
            rt.conn,
            "lender.d23.inquiry_context",
            rt.clock.today(),
            unit="none",
            selector="event_date",
            value_type="text",
        )
        if policy.bundle_id != source.matched_release() or policy.status not in ("active", "before_adoption"):
            return "The dated monitoring inquiry policy needs review."
        if policy.status == "active":
            if (
                policy.selected is None
                or policy.selected.value != "written inquiry context channel presence refusal and source per applicant"
            ):
                return "The dated monitoring inquiry policy needs review."
            context = values.get("collection_context")
            if (
                not isinstance(context, dict)
                or not isinstance(context.get("channel"), str)
                or type(context.get("present")) is not bool
            ):
                return "Record the inquiry channel and presence for this applicant."
    marital_decline = values.get("applicant_declined")
    if "marital_status" in values or (isinstance(marital_decline, dict) and "marital_status" in marital_decline):
        findings = [determinations.current(rt.conn, "AR-07", item) for item in _credit_requests(rt, application_id)]
        if not any(
            item and item.outcome != INDETERMINATE and item.details.get("monitoring_information_required") is True
            for item in findings
        ):
            return "Regulation B monitoring authority for marital status needs review."
    observation = values.get("collected_by_observation_or_surname")
    if isinstance(observation, dict) and {"marital_status", "age"} & observation.keys():
        return "Observation applies to ethnicity, race and sex, not marital status or age."
    context = values.get("collection_context")
    if "collection_context" in values and (
        not isinstance(context, dict)
        or set(context) - {"channel", "present"}
        or (
            "channel" in context
            and (
                not isinstance(context["channel"], str)
                or context["channel"] not in {"in_person", "mail", "telephone", "online_video", "online_no_video"}
            )
        )
        or ("present" in context and type(context["present"]) is not bool)
    ):
        return "The collection context needs a valid channel and presence value."
    recipient = _recipient_status(rt, application_id, party_id)
    if recipient == "review":
        return "Recipient role or individual status needs review."
    if recipient != "eligible":
        return "The recipient is not an individual applicant or co-applicant."
    return ""


def record(
    rt: Runtime,
    application_id: str,
    party_id: str,
    values: Mapping[str, Any],
    *,
    by: str,
    user_roles: Iterable[str],
) -> dict[str, Any]:
    """Store monitoring information. Refuse with `ControlError` when no rule requests it.

    Return the stored values (including the derived `age`). The write is logged.
    """
    roles = tuple(user_roles)
    request = should_request(rt, application_id)
    reason = _write_scope_reason(rt, application_id, party_id, values, request)
    if reason:
        _log(
            rt,
            action="write",
            application_id=application_id,
            party_id=party_id,
            by=by,
            user_roles=roles,
            allowed=False,
            reason=reason,
        )
        raise ControlError(reason, spec_ids=("MI-1",))
    stored: dict[str, Any] = {}
    with transaction(rt.conn):
        row_id = _row_id(rt, application_id, party_id, by, create=True)
        assert row_id is not None
        for attribute, value in values.items():
            rt.store.set(
                ENTITY,
                row_id,
                attribute,
                value,
                source="staff_observed" if attribute == "collection_context" else "applicant_stated",
                collected_by=by,
                change_reason="monitoring information corrected",
                restricted_ok=True,
            )
            stored[attribute] = value
        age = _age(rt, application_id, party_id)
        if age is not None:
            rt.store.set(
                ENTITY,
                row_id,
                "age",
                age,
                source=DERIVED_SOURCE,
                collected_by=by,
                change_reason="age derived again",
                restricted_ok=True,
            )
            stored["age"] = age
        _log(
            rt,
            action="write",
            application_id=application_id,
            party_id=party_id,
            by=by,
            user_roles=roles,
            allowed=True,
            reason=request.basis,
        )
    return stored


def _authorize_read(
    rt: Runtime, application_id: str, party_id: str, *, by: str, user_roles: Iterable[str], reason: str = ""
) -> None:
    roles = tuple(user_roles)
    if READ_ROLE not in roles:
        _log(
            rt,
            action="read",
            application_id=application_id,
            party_id=party_id,
            by=by,
            user_roles=roles,
            allowed=False,
            reason=f"the role '{READ_ROLE}' is required",
        )
        raise RestrictedError(
            f"Only the role '{READ_ROLE}' reads monitoring information. The attempt is logged.", spec_ids=("MI-2",)
        )
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    binding = source.binding_status()
    permitted = binding == "legacy"
    if binding == "matched":
        policy = read_los_policy_adoption(
            rt.conn,
            "lender.d23.restricted_monitoring",
            rt.clock.today(),
            unit="none",
            selector="event_date",
            value_type="text",
        )
        permitted = policy.bundle_id == source.matched_release() and (
            policy.status == "before_adoption"
            or (
                policy.status == "active"
                and policy.selected is not None
                and policy.selected.value == "only existing authorized route; log access"
            )
        )
    if not permitted:
        _log(
            rt,
            action="read",
            application_id=application_id,
            party_id=party_id,
            by=by,
            user_roles=roles,
            allowed=False,
            reason="The dated restricted monitoring policy needs review.",
        )
        raise RestrictedError("The dated restricted monitoring policy needs review.", spec_ids=("MI-2",))
    _log(
        rt,
        action="read",
        application_id=application_id,
        party_id=party_id,
        by=by,
        user_roles=roles,
        allowed=True,
        reason=reason,
    )


@implements("MI-2", "127")
def authorize_lineage_read(
    rt: Runtime, application_id: str, party_id: str, *, by: str, user_roles: Iterable[str]
) -> None:
    """Log and check access before disclosing provenance for a locked monitoring value."""
    _authorize_read(rt, application_id, party_id, by=by, user_roles=user_roles, reason="Locked register lineage.")


@implements("MI-2", "127")
def read(
    rt: Runtime,
    application_id: str,
    party_id: str,
    *,
    by: str,
    user_roles: Iterable[str],
    fact_ids: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Read current monitoring values and optionally capture the versions from those same reads.

    Only compliance can read. A refused call raises `RestrictedError` after the audit row is committed.
    """
    _authorize_read(rt, application_id, party_id, by=by, user_roles=user_roles)
    row_id = _row_id(rt, application_id, party_id, by, create=False)
    if row_id is None:
        return {}
    facts = rt.store.current(ENTITY, row_id, restricted_ok=True)
    if fact_ids is not None:
        fact_ids.update({attribute: fact.fact_id for attribute, fact in facts.items()})
    return {attribute: fact.value for attribute, fact in facts.items()}


def log_refused_read(
    rt: Runtime,
    *,
    by: str,
    user_roles: Iterable[str],
    reason: str,
    application_id: str = "",
    party_id: str = "",
    row_id: str = "",
) -> None:
    """Log an incomplete or generic read without returning restricted facts."""
    if row_id:
        row = rt.conn.execute(
            "SELECT application_id, party_id FROM monitoring_information WHERE id = ?", (row_id,)
        ).fetchone()
        if row:
            application_id, party_id = row
    _log(
        rt,
        action="read",
        application_id=application_id or "(unspecified)",
        party_id=party_id or "(unspecified)",
        by=by,
        user_roles=user_roles,
        allowed=False,
        reason=reason,
    )
    if not row_id and READ_ROLE not in user_roles:
        raise RestrictedError("Only compliance can read monitoring information.", spec_ids=("MI-2",))


def access_log_of(rt: Runtime, application_id: str) -> list[AccessLogRow]:
    """Return the access log of one application, oldest first, for the compliance screen."""
    rows = rt.conn.execute(
        "SELECT * FROM access_log WHERE application_id = ? ORDER BY log_id", (application_id,)
    ).fetchall()
    return [
        AccessLogRow(
            log_id=row["log_id"],
            at=row["at"],
            user_id=row["user_id"],
            roles=tuple(json.loads(row["roles"])),
            action=row["action"],
            entity=row["entity"],
            application_id=row["application_id"],
            party_id=row["party_id"],
            allowed=bool(row["allowed"]),
            reason=row["reason"],
        )
        for row in rows
    ]
