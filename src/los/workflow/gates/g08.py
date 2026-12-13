"""The gate G-08: the lock of the HMDA register for a quarter.

Context: `quarter` (for example `2027Q1`). The gate is about a quarter, not one application, so the
`application_id` argument is not used: pass an empty text.

Blocker codes: `G08_QUARTER_INVALID`, `G08_ALREADY_LOCKED`, `G08_ROW_MISSING`, `G08_ROW_NOT_VALID`,
`G08_ROW_STALE`, and the determination codes for AR-08 of an application with a final action in the quarter.

The gate registers when this module is imported. `los.runtime.discover` imports it with all other modules.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date, datetime
from typing import Any

from los.db.connection import transaction
from los.errors import ControlError, FactError
from los.reports import hmda, hmda_register_evidence
from los.rules import determinations
from los.runtime import Runtime
from los.spec import implements
from los.workflow.gates import Blocker, GateResult, determination_blockers, gate, result_of


def _snapshot(text: str) -> dict | None:
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _valid_lineage(text: str | None, row: dict) -> bool:
    """Each stored field needs an explicit captured source or basis."""
    try:
        figures = row.get("fig_values", {})
        monitoring = row.get("monitoring", {})
        if not isinstance(figures, dict) or not isinstance(monitoring, dict):
            return False
        if any(not isinstance(cell, (list, tuple)) or not cell for cell in figures.values()):
            return False
        if any(not isinstance(attributes, dict) for attributes in monitoring.values()):
            return False
        value = json.loads(text) if text is not None else None
        fields = hmda_register_evidence.field_values(row)
    except (TypeError, ValueError, AttributeError, IndexError):
        return False
    return (
        bool(value)
        and isinstance(value, dict)
        and all(value.get(field) for field in fields)
        and all(
            isinstance(field, str)
            and bool(field)
            and isinstance(sources, list)
            and all(
                isinstance(source, dict)
                and isinstance(source.get("kind"), str)
                and bool(source["kind"])
                and isinstance(source.get("id"), (str, int))
                and not isinstance(source.get("id"), bool)
                and bool(source["id"])
                for source in sources
            )
            for field, sources in value.items()
        )
    )


@gate("G-08")
@implements("G-08", "080", "081")
def register_lock_gate(rt: Runtime, application_id: str = "", **context: Any) -> GateResult:
    """Stop the lock of a quarter until each final action has a validated register row or a documented exclusion."""
    quarter = str(context.get("quarter", ""))
    try:
        hmda.quarter_bounds(quarter)
    except FactError as error:
        return result_of([Blocker("G08_QUARTER_INVALID", error.message, "G-08")])
    if hmda.is_locked(rt, quarter):
        return result_of([Blocker("G08_ALREADY_LOCKED", f"The quarter {quarter} is locked already.", "G-08")])
    blockers: list[Blocker] = []
    reportable = set()
    uncertain = set()
    for item in hmda.classify_final_actions(rt, quarter):
        owner, credit_request_id = item.application_id, item.credit_request_id
        number = hmda.fact_value(rt, "application", owner, "application_number") or owner
        if item.assessment != "consistent":
            uncertain.add(credit_request_id)
            code = "G08_ACTION_STATE_CONFLICT" if item.assessment == "conflict" else "G08_ACTION_UNVERIFIED"
            blockers.append(
                Blocker(code, f"Application {number}, credit request '{credit_request_id}': {item.reason}", "G-08")
            )
            continue
        current = determinations.current(rt.conn, "AR-08", credit_request_id)
        fiduciary_exclusion = (
            current is not None
            and determinations.effective_outcome(rt.conn, "AR-08", credit_request_id) == "excluded"
            and current.details.get("exclusion_reason") == "fiduciary_capacity"
        )
        if fiduciary_exclusion and not hmda.is_excluded(rt, credit_request_id):
            from los.workflow.events import events_of

            loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id = ?", (credit_request_id,)).fetchall()
            consummations = [
                event
                for event in events_of(rt, owner, "EV-16")
                if event.payload.get("credit_request_id", credit_request_id) == credit_request_id
                and (
                    "tolerance_results" not in event.payload
                    or (
                        isinstance(event.payload["tolerance_results"], dict)
                        and credit_request_id in event.payload["tolerance_results"]
                    )
                )
            ]
            loan_facts = [rt.store.get("loan", loan[0], "consummated_at") for loan in loans]
            originated = (
                item.action == "originated"
                and isinstance(item.action_date, date)
                and any(
                    fact is not None
                    and fact.source == "system_derived"
                    and isinstance(fact.value, datetime)
                    and fact.value.date() <= item.action_date
                    and any(event.occurred_at == fact.value for event in consummations)
                    for fact in loan_facts
                )
            )
            if not originated:
                uncertain.add(credit_request_id)
                blockers.append(
                    Blocker(
                        "G08_FIDUCIARY_REVIEW",
                        f"Application {number}, credit request '{credit_request_id}': review the fiduciary "
                        "exclusion for this final action; an origination is not established.",
                        "AR-08",
                    )
                )
                continue
        found = determination_blockers(rt, credit_request_id, ["AR-08"])
        # The message names the application, so that the reader can go to the record to correct.
        blockers.extend(
            replace(
                blocker,
                text=(
                    f"Application {number}, credit request '{credit_request_id}': {blocker.text} "
                    "Run determinations for this application."
                ),
            )
            for blocker in found
        )
        if found or determinations.effective_outcome(rt.conn, "AR-08", credit_request_id) != hmda.REPORTABLE:
            continue
        if hmda.is_excluded(rt, credit_request_id):
            continue
        reportable.add(credit_request_id)
        row = rt.conn.execute(
            'SELECT validated, problems, "row" FROM hmda_register_row WHERE credit_request_id = ? AND quarter = ?',
            (credit_request_id, quarter),
        ).fetchone()
        if row is None:
            blockers.append(
                Blocker(
                    "G08_ROW_MISSING",
                    f"Application {number}: the credit request '{credit_request_id}' has a final action in {quarter}"
                    " and no register row.",
                    "G-08",
                )
            )
        elif not row["validated"]:
            problems = "; ".join(json.loads(row["problems"])) or "the row is not validated"
            blockers.append(
                Blocker(
                    "G08_ROW_NOT_VALID",
                    f"Application {number}: the register row of '{credit_request_id}' is not valid: {problems}.",
                    "G-08",
                )
            )
        elif (snapshot := _snapshot(row["row"])) is None:
            blockers.append(
                Blocker(
                    "G08_LINEAGE_MISSING",
                    f"Application {number}: invalid register snapshot. Build the register again.",
                    "G-08",
                )
            )
        elif snapshot.get("action_taken") != item.action or snapshot.get("action_date") != item.action_date.isoformat():
            blockers.append(
                Blocker(
                    "G08_ROW_STALE",
                    f"Application {number}: the recorded action changed. Build the register again.",
                    "G-08",
                )
            )
        else:
            lineage = rt.conn.execute(
                "SELECT sources FROM hmda_register_lineage WHERE credit_request_id = ? AND quarter = ?",
                (credit_request_id, quarter),
            ).fetchone()
            if lineage is None or not _valid_lineage(lineage["sources"], snapshot):
                blockers.append(
                    Blocker(
                        "G08_LINEAGE_MISSING",
                        f"Application {number}: the register row has no valid captured lineage. "
                        "Build the register again.",
                        "G-08",
                    )
                )
    stored = rt.conn.execute(
        "SELECT credit_request_id FROM hmda_register_row WHERE quarter = ? ORDER BY credit_request_id", (quarter,)
    )
    for row in stored:
        if row["credit_request_id"] not in reportable | uncertain:
            blockers.append(Blocker("G08_ROW_STALE", "The register contains an obsolete row. Build it again.", "G-08"))
    return result_of(blockers)


@implements("G-08", "081")
def lock_quarter(rt: Runtime, quarter: str, *, by: str) -> None:
    """Lock the register of a quarter. Refuse with `ControlError` and the blockers when G-08 fails."""
    if not by:
        raise ControlError("Say who locks the quarter (by).", spec_ids=("G-08",))
    with transaction(rt.conn):
        result = register_lock_gate(rt, "", quarter=quarter)
        if not result.passed:
            details = "; ".join(f"{b.code}: {b.text}" for b in result.blockers)
            raise ControlError(f"The gate G-08 blocks the lock of {quarter}: {details}", spec_ids=("G-08",))
        rt.conn.execute(
            "INSERT INTO hmda_quarter_lock (quarter, locked_at, locked_by) VALUES (?,?,?)",
            (quarter, rt.clock.now().isoformat(), by),
        )
