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
from typing import Any

from los.db.connection import transaction
from los.errors import ControlError, FactError
from los.reports import hmda
from los.rules import determinations
from los.runtime import Runtime
from los.spec import implements
from los.workflow.gates import Blocker, GateResult, determination_blockers, gate, result_of


def _request_ids_with_final_action(rt: Runtime, quarter: str) -> list[tuple[str, str]]:
    """Every credit request of an application with a final action in the quarter (AR-08 decided or not)."""
    start, end = hmda.quarter_bounds(quarter)
    found: list[tuple[str, str]] = []
    for app in rt.conn.execute("SELECT id FROM application ORDER BY id").fetchall():
        action = hmda.fact_value(rt, "application", app["id"], "action_taken")
        taken_on = hmda.fact_value(rt, "application", app["id"], "action_taken_date")
        if action is None or taken_on is None or not start <= taken_on <= end:
            continue
        found.extend((app["id"], credit_request_id) for credit_request_id in hmda.request_ids(rt, app["id"]))
    return found


@gate("G-08")
@implements("G-08", "080", "081")
def register_lock_gate(rt: Runtime, application_id: str = "", **context: Any) -> GateResult:
    """Stop the lock of a quarter until each final action has a validated register row or a documented exclusion."""
    quarter = str(context.get("quarter", ""))
    try:
        hmda.quarter_bounds(quarter)
    except FactError as error:
        return result_of([Blocker("G08_QUARTER_INVALID", error.message, "G-08")])
    blockers: list[Blocker] = []
    if hmda.is_locked(rt, quarter):
        blockers.append(Blocker("G08_ALREADY_LOCKED", f"The quarter {quarter} is locked already.", "G-08"))
    reportable = set()
    for owner, credit_request_id in _request_ids_with_final_action(rt, quarter):
        number = hmda.fact_value(rt, "application", owner, "application_number") or owner
        found = determination_blockers(rt, credit_request_id, ["AR-08"])
        # The message names the application, so that the reader can go to the record to correct.
        blockers.extend(replace(item, text=f"Application {number}: {item.text}") for item in found)
        if found or determinations.effective_outcome(rt.conn, "AR-08", credit_request_id) != hmda.REPORTABLE:
            continue
        if hmda.is_excluded(rt, credit_request_id):
            continue
        reportable.add(credit_request_id)
        row = rt.conn.execute(
            "SELECT validated, problems FROM hmda_register_row WHERE credit_request_id = ? AND quarter = ?",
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
    stored = rt.conn.execute(
        "SELECT credit_request_id FROM hmda_register_row WHERE quarter = ? ORDER BY credit_request_id", (quarter,)
    )
    for row in stored:
        if row["credit_request_id"] not in reportable:
            blockers.append(Blocker("G08_ROW_STALE", "The register contains an obsolete row. Build it again.", "G-08"))
    return result_of(blockers)


@implements("G-08", "081")
def lock_quarter(rt: Runtime, quarter: str, *, by: str) -> None:
    """Lock the register of a quarter. Refuse with `ControlError` and the blockers when G-08 fails."""
    if not by:
        raise ControlError("Say who locks the quarter (by).", spec_ids=("G-08",))
    result = register_lock_gate(rt, "", quarter=quarter)
    if not result.passed:
        details = "; ".join(f"{b.code}: {b.text}" for b in result.blockers)
        raise ControlError(f"The gate G-08 blocks the lock of {quarter}: {details}", spec_ids=("G-08",))
    with transaction(rt.conn):
        rt.conn.execute(
            "INSERT INTO hmda_quarter_lock (quarter, locked_at, locked_by) VALUES (?,?,?)",
            (quarter, rt.clock.now().isoformat(), by),
        )
