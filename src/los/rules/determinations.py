"""The determination store (specification 3.9, DT-1, F-3).

A determination is the stored result of one rule for one subject, with the facts, parameters and
outcomes that the rule read. A new result closes the earlier current row. No row is deleted.
An override is a separate record that a second user approves. It never edits the determination.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any

from los.clock import Clock
from los.db.connection import transaction
from los.errors import ControlError, FactError
from los.params import release_evidence
from los.rules.base import INDETERMINATE, RULES, Result, RuleContext
from los.spec import implements


@dataclass(frozen=True)
class Determination:
    determination_id: int
    rule_id: str
    rule_version: str
    subject_entity: str
    subject_id: str
    outcome: str
    details: dict[str, Any]
    missing_facts: tuple[str, ...]
    facts_read: dict[str, str]
    params_read: dict[str, str]
    outcomes_read: dict[str, str]
    rationale: str
    cites: tuple[str, ...]
    evaluated_at: str
    superseded_at: str | None

    def to_result(self, outcome: str | None = None) -> Result:
        return Result(
            outcome or self.outcome,
            details=self.details,
            rationale=self.rationale,
            cites=self.cites,
            missing_facts=self.missing_facts,
        )


def _from_row(row: sqlite3.Row) -> Determination:
    return Determination(
        determination_id=row["determination_id"],
        rule_id=row["rule_id"],
        rule_version=row["rule_version"],
        subject_entity=row["subject_entity"],
        subject_id=row["subject_id"],
        outcome=row["outcome"],
        details=json.loads(row["details"]),
        missing_facts=tuple(json.loads(row["missing_facts"])),
        facts_read=json.loads(row["facts_read"]),
        params_read=json.loads(row["params_read"]),
        outcomes_read=json.loads(row["outcomes_read"]),
        rationale=row["rationale"],
        cites=tuple(json.loads(row["cites"])),
        evaluated_at=row["evaluated_at"],
        superseded_at=row["superseded_at"],
    )


def _dump(value: Any) -> str:
    return json.dumps(value, sort_keys=True, default=str)


@implements("DT-1", "030")
def store(
    conn: sqlite3.Connection, rule_id: str, subject_id: str, result: Result, ctx: RuleContext, clock: Clock
) -> int:
    """Store a result and close the earlier current row for the same rule and subject. Return the new ID."""
    info = RULES.get(rule_id)
    if info is None:
        raise FactError(f"The rule '{rule_id}' is not registered.")
    now = clock.now().isoformat()
    with transaction(conn):
        conn.execute(
            "UPDATE determination SET superseded_at = ? WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
            (now, rule_id, subject_id),
        )
        cursor = conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details,"
            " missing_facts, facts_read, params_read, outcomes_read, rationale, cites, evaluated_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                rule_id,
                info.version,
                info.subject,
                subject_id,
                result.outcome,
                _dump(dict(result.details)),
                _dump(list(result.missing_facts)),
                _dump(ctx.facts_read),
                _dump(ctx.params_read),
                _dump(ctx.outcomes_read),
                result.rationale,
                _dump(list(result.cites)),
                now,
            ),
        )
        bundle, status, reads = release_evidence(conn, ctx.parameter_reads)
        conn.execute(
            "INSERT INTO rdd_determination_history (determination_id, bundle_id, reads_json, status) "
            "VALUES (?, ?, ?, ?)",
            (cursor.lastrowid, bundle, _dump(reads), status),
        )
    return int(cursor.lastrowid)  # type: ignore[arg-type]


def current(conn: sqlite3.Connection, rule_id: str, subject_id: str) -> Determination | None:
    """Return the current determination of a rule for a subject, or `None`."""
    row = conn.execute(
        "SELECT * FROM determination WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
        (rule_id, subject_id),
    ).fetchone()
    return _from_row(row) if row else None


@implements("F-3")
def request_override(
    conn: sqlite3.Connection,
    determination_id: int,
    outcome: str,
    reason: str,
    requested_by: str,
    *,
    requested_at: str = "",
) -> int:
    """Record a request to override a determination. Return the override ID. Another user must approve it."""
    if not requested_by or not reason or not outcome:
        raise ControlError("an override needs an outcome, a reason and a requester", spec_ids=("F-3",))
    found = conn.execute(
        "SELECT rule_id, outcome, superseded_at, details FROM determination WHERE determination_id = ?",
        (determination_id,),
    ).fetchone()
    if found is None:
        raise FactError(f"unknown determination {determination_id}")
    rule_info = RULES.get(found[0])
    if rule_info is None or outcome not in rule_info.outcomes:
        raise FactError(f"Select a valid outcome of {found[0]}.", field="outcome", spec_ids=("F-3",))
    if found[0] == "G-03" and (
        found[1] != "late_joint_intent" or found[2] is not None or outcome != "late_demo_exception"
    ):
        raise ControlError(
            "Only a current late joint-intent assessment can receive a demo exception request.",
            spec_ids=("F-3", "G-03"),
        )
    if found[0] == "AR-01" and json.loads(found[3]).get("analysis_stale") is True:
        raise ControlError("Confirm or replace the stale purpose analysis before resolving AR-01.", spec_ids=("AR-01",))
    cursor = conn.execute(
        "INSERT INTO determination_override (determination_id, outcome, reason, requested_by, requested_at)"
        " VALUES (?,?,?,?,?)",
        (determination_id, outcome, reason, requested_by, requested_at),
    )
    return int(cursor.lastrowid)  # type: ignore[arg-type]


@implements("F-3")
def approve_override(conn: sqlite3.Connection, override_id: int, approved_by: str, authority: str, clock: Clock) -> int:
    """Approve an override. The approver must be another user than the requester."""
    if not approved_by or not approved_by.strip():
        raise ControlError("another user than the requester must approve the override", spec_ids=("F-3",))
    if not authority or not authority.strip():
        raise ControlError("an approval names its authority", spec_ids=("F-3",))
    try:
        row = conn.execute(
            "UPDATE determination_override SET approved_by = ?, authority = ?, approved_at = ? "
            "WHERE override_id = ? AND approved_by IS NULL AND requested_by <> ? "
            "AND NOT EXISTS (SELECT 1 FROM determination_override_refusal WHERE override_id = ?) "
            "RETURNING determination_id",
            (approved_by, authority, clock.now().isoformat(), override_id, approved_by, override_id),
        ).fetchone()
        if row is not None:
            return int(row[0])
        _override_decision_error(conn, override_id, approved_by)
    except sqlite3.OperationalError as error:
        _raise_busy(error)
        raise
    raise AssertionError("unreachable")


class UnknownOverride(FactError):
    """The requested override does not exist."""


def _override_decision_error(conn: sqlite3.Connection, override_id: int, user_id: str) -> None:
    row = conn.execute(
        "SELECT requested_by, approved_by, EXISTS (SELECT 1 FROM determination_override_refusal r "
        "WHERE r.override_id = o.override_id) AS refused FROM determination_override o WHERE override_id = ?",
        (override_id,),
    ).fetchone()
    if row is None:
        raise UnknownOverride(f"unknown override {override_id}")
    if row["requested_by"] == user_id:
        raise ControlError("another user than the requester must decide the override", spec_ids=("F-3",))
    if row["approved_by"] is not None:
        raise ControlError("the override is approved already", spec_ids=("F-3",))
    if row["refused"]:
        raise ControlError("the override is refused already", spec_ids=("F-3",))
    raise ControlError("the override could not be decided; try again", spec_ids=("F-3",))


def _raise_busy(error: sqlite3.OperationalError) -> None:
    if getattr(error, "sqlite_errorcode", 0) & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
        raise ControlError("The override is being decided. Retry the whole operation.", spec_ids=("F-3",)) from error


@implements("F-3")
def refuse_override(
    conn: sqlite3.Connection, override_id: int, refused_by: str, refusal_reason: str, clock: Clock
) -> int:
    """Record a second user's refusal without changing the effective outcome."""
    if not refused_by or not refused_by.strip():
        raise ControlError("another user than the requester must refuse the override", spec_ids=("F-3",))
    if not refusal_reason or not refusal_reason.strip():
        raise ControlError("a refusal needs a reason", spec_ids=("F-3",))
    try:
        row = conn.execute(
            "INSERT INTO determination_override_refusal (override_id, refused_by, refused_at, reason) "
            "SELECT override_id, ?, ?, ? FROM determination_override o WHERE override_id = ? "
            "AND approved_by IS NULL AND requested_by <> ? "
            "AND NOT EXISTS (SELECT 1 FROM determination_override_refusal r WHERE r.override_id = o.override_id) "
            "RETURNING (SELECT determination_id FROM determination_override WHERE override_id = ?)",
            (refused_by, clock.now().isoformat(), refusal_reason, override_id, refused_by, override_id),
        ).fetchone()
        if row is not None:
            return int(row[0])
        _override_decision_error(conn, override_id, refused_by)
    except sqlite3.OperationalError as error:
        _raise_busy(error)
        raise
    raise AssertionError("unreachable")


def approved_override_of(conn: sqlite3.Connection, determination_id: int) -> sqlite3.Row | None:
    """Return the exact approved override selected for this determination, if any."""
    return conn.execute(
        "SELECT override_id, outcome FROM determination_override WHERE determination_id = ? AND approved_by IS NOT NULL"
        " ORDER BY override_id DESC LIMIT 1",
        (determination_id,),
    ).fetchone()


def effective_outcome(conn: sqlite3.Connection, rule_id: str, subject_id: str) -> str | None:
    """Return the approved override of the current determination, else its outcome. `None` if none exists."""
    determination = current(conn, rule_id, subject_id)
    if determination is None:
        return None
    row = approved_override_of(conn, determination.determination_id)
    return row["outcome"] if row else determination.outcome


@implements("DT-1")
def is_blocking(outcome: str | None) -> bool:
    """`indeterminate` is the most restrictive outcome: it blocks (DT-1). An absent outcome blocks too."""
    return outcome is None or outcome == INDETERMINATE
