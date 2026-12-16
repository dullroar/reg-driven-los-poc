"""Evidence of HMDA register recording and externally completed annual filing."""

import json
from datetime import datetime

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.errors import FactError, WorkflowError
from los.reports.hmda import classify_final_actions, quarter_bounds
from los.workflow.events import on_event, record_event, register_event_type

register_event_type("register_row_recorded", "Evidence of a recorded HMDA register row")
register_event_type("annual_register_submitted", "Evidence of an external annual HMDA submission")


def record_row(rt, quarter, request_id, *, by):
    with transaction(rt.conn):
        return _record_row(rt, quarter, request_id, by=by)


def _record_row(rt, quarter, request_id, *, by):
    quarter_bounds(quarter)
    match = [x for x in classify_final_actions(rt, quarter) if x.credit_request_id == request_id]
    if len(match) != 1 or match[0].assessment != "consistent":
        raise WorkflowError("A consistent final action in this quarter is required.")
    action = match[0]
    row = rt.conn.execute(
        "SELECT r.*, l.sources FROM hmda_register_row r JOIN hmda_register_lineage l "
        "ON l.credit_request_id=r.credit_request_id AND l.quarter=r.quarter "
        "WHERE r.credit_request_id=? AND r.quarter=? AND r.application_id=?",
        (request_id, quarter, action.application_id),
    ).fetchone()
    if row is None:
        raise WorkflowError("A stored register row and its lineage are required.")
    try:
        snapshot = json.loads(row["row"])
        built = datetime.fromisoformat(row["built_at"])
    except (TypeError, ValueError):
        raise WorkflowError("The register row evidence is invalid.") from None
    from los.workflow.gates.g08 import _valid_lineage

    if not isinstance(snapshot, dict) or not _valid_lineage(row["sources"], snapshot) or built.tzinfo is None:
        raise WorkflowError("The register row evidence is invalid.")
    if snapshot.get("action_taken") != action.action or snapshot.get("action_date") != action.action_date.isoformat():
        raise WorkflowError("The stored row does not match the current final action.")
    if built > rt.clock.now():
        raise WorkflowError("The register row cannot be recorded in the future.")
    deadlines = rt.conn.execute(
        "SELECT d.*, e.payload AS trigger_payload, e.occurred_at AS trigger_occurred_at "
        "FROM deadline d JOIN event e ON e.event_id=d.trigger_event_id "
        "WHERE d.application_id=? AND d.subject_id=? AND d.deadline_rule_id='DL-31' AND d.class='M' "
        "AND e.event_type='hmda_final_action_recorded' ORDER BY d.deadline_id DESC",
        (action.application_id, request_id),
    ).fetchall()
    found = []
    for item in deadlines:
        try:
            trigger = json.loads(item["trigger_payload"])
            trigger_time = datetime.fromisoformat(item["trigger_occurred_at"])
        except (TypeError, ValueError):
            continue
        if (
            trigger.get("final_action_on") == action.action_date.isoformat()
            and trigger.get("final_action") == action.action
            and trigger.get("credit_request_id") == request_id
            and trigger_time <= built
        ):
            found.append(item)
    if len(found) != 1:
        raise WorkflowError("The exact final action deadline is not established.")
    deadline = found[0]
    with transaction(rt.conn):
        existing = rt.conn.execute(
            "SELECT * FROM hmda_row_completion WHERE deadline_id=?", (deadline["deadline_id"],)
        ).fetchone()
        if existing:
            if existing["row_snapshot"] != row["row"] or existing["lineage_snapshot"] != row["sources"]:
                raise WorkflowError("Different evidence is already recorded for this occurrence.")
            return {
                "ok": True,
                "quarter": quarter,
                "credit_request_id": request_id,
                "deadline_id": deadline["deadline_id"],
            }
        rt.conn.execute(
            "INSERT INTO hmda_row_completion VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                deadline["deadline_id"],
                quarter,
                request_id,
                row["row"],
                row["sources"],
                row["built_at"],
                rt.clock.now().isoformat(),
                by,
            ),
        )
        payload = {
            "deadline_id": deadline["deadline_id"],
            "deadline_rule_id": "DL-31",
            "trigger_event_id": deadline["trigger_event_id"],
            "subject_id": request_id,
        }
        record_event(rt, action.application_id, "register_row_recorded", by=by, occurred_at=built, payload=payload)
    return {"ok": True, "quarter": quarter, "credit_request_id": request_id, "deadline_id": deadline["deadline_id"]}


def record_submission(rt, year, body, *, by):
    if len(year) != 4 or not year.isdigit() or not 1900 <= int(year) <= 9998:
        raise FactError("A valid reporting year is required.")
    try:
        submitted = datetime.fromisoformat(body["submitted_at"].replace("Z", "+00:00"))
    except (KeyError, TypeError, ValueError):
        raise FactError("A submission time with an offset is required.") from None
    if submitted.tzinfo is None or submitted.utcoffset() is None or submitted > rt.clock.now():
        raise FactError("The submission time must have an offset and cannot be in the future.")
    from zoneinfo import ZoneInfo

    day = submitted.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    if day.year <= int(year):
        raise FactError("Submission must follow the reporting year.")
    names = ("issuing_agency", "acknowledgment", "certifier", "supporting_document")
    if any(not isinstance(body.get(name), str) or not body[name].strip() for name in names):
        raise FactError("Agency, acknowledgment, certifier and supporting document are required.")
    values = (submitted.isoformat(), *(body[name].strip() for name in names))
    from los.deadlines.notice_clocks import annual_due_for_year

    due = annual_due_for_year(int(year), rt=rt)
    if due is None:
        raise WorkflowError("The dated annual reporting clock needs review.")
    with transaction(rt.conn):
        old = rt.conn.execute("SELECT * FROM hmda_external_submission WHERE reporting_year=?", (int(year),)).fetchone()
        if old and tuple(old[name] for name in ("submitted_at", *names)) != values:
            raise WorkflowError("Different evidence is already recorded for this reporting year.")
        if not old:
            rt.conn.execute(
                "INSERT INTO hmda_external_submission VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (int(year), *values, rt.clock.now().isoformat(), by),
            )
        rows = rt.conn.execute(
            "SELECT d.*, e.occurred_at FROM deadline d JOIN event e ON e.event_id=d.trigger_event_id "
            "WHERE d.deadline_rule_id='DL-32' AND d.class='M'"
        ).fetchall()
        for item in rows:
            if datetime.fromisoformat(item["occurred_at"]).year != int(year):
                continue
            payload = {
                "deadline_id": item["deadline_id"],
                "deadline_rule_id": "DL-32",
                "trigger_event_id": item["trigger_event_id"],
                "subject_id": item["subject_id"],
                "reporting_year": int(year),
                "submission_id": int(year),
            }
            exists = rt.conn.execute(
                "SELECT 1 FROM event WHERE event_type='annual_register_submitted' "
                "AND json_extract(payload,'$.deadline_id')=?",
                (item["deadline_id"],),
            ).fetchone()
            if not exists:
                record_event(
                    rt,
                    item["application_id"],
                    "annual_register_submitted",
                    by=by,
                    occurred_at=submitted,
                    payload=payload,
                )
    return {"ok": True, "year": int(year), "status": "met" if day <= due else "missed"}


@on_event("reporting_year_ended")
def _reconcile_external_submission(rt, event):
    """Project already recorded institution evidence onto a later matching occurrence."""
    from los.deadlines.engine import sync

    year = event.occurred_at.year
    proof = rt.conn.execute("SELECT * FROM hmda_external_submission WHERE reporting_year=?", (year,)).fetchone()
    if proof is None:
        return
    sync(rt, event.application_id)
    body = {
        name: proof[name]
        for name in ("submitted_at", "issuing_agency", "acknowledgment", "certifier", "supporting_document")
    }
    record_submission(rt, str(year), body, by=proof["recorded_by"])
