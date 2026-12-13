"""Regulation X counseling list occurrences backed by exact documentary events."""

from datetime import datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.deadlines.ended_duties import lifecycle
from los.deadlines.respa_work import sync_task
from los.deadlines.score_closure import denial_includes
from los.rules import determinations
from los.rules.respa_transaction import iso_date
from los.spec import implements
from los.workflow.events import events_of, register_event_type

OPENED = "respa_counseling_information_received"
PROVIDED = "respa_counseling_list_provided"
HELOC_ANCHOR = "respa_counseling_heloc_anchor_recorded"
SOURCES = ("cfpb_website", "cfpb_hud_data")
ZONE = ZoneInfo(INSTITUTION_ZONE)
register_event_type(HELOC_ANCHOR, "Staff record evidence of a proposed HELOC timing anchor for review.")
register_event_type(OPENED, "Staff record a scoped Regulation X application or sufficient information.")
register_event_type(PROVIDED, "Staff record the provision of a counseling list for one occurrence.")


def instant(value):
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return None
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        return None
    return value.astimezone(ZONE)


def _day(event):
    return event.occurred_at.astimezone(ZONE).date()


def _order(event):
    return event.occurred_at, event.event_id


def _current(event, rt):
    return event.occurred_at <= rt.clock.now() and event.recorded_at <= rt.clock.now()


def _documents(rt, event, keys):
    values = [event.payload.get(key) for key in keys]
    return all(
        isinstance(value, str)
        and value in event.evidence_document_ids
        and rt.conn.execute("SELECT 1 FROM document WHERE id=?", (value,)).fetchone() is not None
        for value in values
    )


def primary_recipient(rt, app, party):
    for row in rt.conn.execute("SELECT id FROM application_party WHERE application_id=? AND party_id=?", (app, party)):
        role = rt.store.get("application_party", row["id"], "role")
        liability = rt.store.get("application_party", row["id"], "liability")
        if (
            role
            and role.value in ("applicant", "co_applicant", "borrower", "co_borrower")
            and (liability and liability.value == "primary")
        ):
            return True
    return False


def _due(rt, trigger):
    if not _documents(rt, trigger, ("calendar_document_id",)):
        return None
    through = iso_date(trigger.payload.get("calendar_through"))
    days = trigger.payload.get("office_open_dates")
    if not through or not isinstance(days, list):
        return None
    dates = {day for value in days if (day := iso_date(value)) and _day(trigger) < day <= through}
    return sorted(dates)[2] if len(dates) >= 3 else None


def _valid_provision(rt, trigger, provided):
    payload = provided.payload
    if payload.get("credit_request_id") != trigger.payload.get("credit_request_id") or (
        payload.get("trigger_event_id") != trigger.event_id or _order(provided) < _order(trigger)
    ):
        return False
    acquired = iso_date(payload.get("source_acquired_on"))
    provided_on = _day(provided)
    recipient = payload.get("recipient_party_id")
    return (
        payload.get("source_kind") in SOURCES
        and payload.get("delivery_method") in ("in_person", "us_mail")
        and acquired is not None
        and 0 <= (provided_on - acquired).days <= 30
        and isinstance(recipient, str)
        and primary_recipient(rt, trigger.application_id, recipient)
        and _documents(rt, provided, ("list_document_id", "delivery_document_id"))
    )


@implements("DL-35", "227")
def sync_counseling(rt, application_id, now, *, recheck=False):
    """Project ordinary §1024.20 timing without using the Regulation Z trigger."""
    triggers = events_of(rt, application_id, OPENED)
    if not triggers:
        return
    provided = events_of(rt, application_id, PROVIDED)
    terminal_events = [
        event
        for kind in ("EV-10", "EV-12")
        for event in events_of(rt, application_id, kind)
        if _current(event, rt) and (kind == "EV-12" or event.payload.get("decision") == "deny")
    ]
    terminal_events.sort(key=_order)
    first_by_request = set()
    for trigger in triggers:
        request = trigger.payload.get("credit_request_id")
        if (
            not isinstance(request, str)
            or not _current(trigger, rt)
            or not _documents(rt, trigger, ("evidence_document_id",))
        ):
            continue
        parent = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
        if parent is None or parent[0] != application_id:
            continue
        if request in first_by_request:
            if rt.conn.execute(
                "UPDATE deadline SET status='not_applicable', note=? WHERE application_id=? "
                "AND deadline_rule_id='DL-35' AND trigger_event_id=? AND class='M' AND status='open'",
                ("An earlier documented receipt started the duty.", application_id, trigger.event_id),
            ).rowcount:
                sync_task(rt, application_id, "DL-35", trigger.event_id, "not_applicable", "")
            continue
        first_by_request.add(request)
        actual = determinations.current(rt.conn, "AR-20", request)
        existing = rt.conn.execute(
            "SELECT status FROM deadline WHERE application_id=? AND deadline_rule_id='DL-35' "
            "AND trigger_event_id=? AND class='M'",
            (application_id, trigger.event_id),
        ).fetchone()
        if recheck and (existing is None or existing["status"] != "open"):
            continue
        if existing is not None and existing["status"] == "met":
            continue  # Keep evidence of a prior timely act even after a later disposition.
        due, proof = _due(rt, trigger), None
        match = next(
            (event for event in provided if _current(event, rt) and _valid_provision(rt, trigger, event)), None
        )
        terminal = next(
            (
                event
                for event in terminal_events
                if _order(event) >= _order(trigger) and denial_includes(rt, application_id, event, request)
            ),
            None,
        )
        if actual is not None and actual.outcome == "exempt":
            status, note = "not_applicable", "The credit request is outside RESPA coverage."
        elif actual is None or actual.outcome != "covered":
            status, note = "open", "Determine the scope of RESPA coverage."
        elif due is None:
            status, note = "open", "The office calendar needs documentary evidence."
        elif match is not None and _day(match) <= due and (terminal is None or _order(match) < _order(terminal)):
            status, proof, note = "met", match.event_id, "Documented timely provision."
        elif terminal is not None and _day(terminal) < due:
            status, note = "not_applicable", "The applicant withdrew or the lender denied before the last business day."
        elif terminal is not None and _day(terminal) == due:
            status, note = "open", "Verify whether the disposition was before the end of the period."
        elif not recheck and rt.clock.today() > due:
            status, note = "missed", "No timely qualifying provision is on record."
        else:
            status, note = "open", "Written counseling list provision is due."
        # The daily job marks every open row with an expired due date. Do not give
        # it an operative deadline while coverage or same-day disposition is unresolved.
        effective_due = due
        if (
            actual is None
            or actual.outcome != "covered"
            or (terminal is not None and due is not None and _day(terminal) == due and status == "open")
        ):
            effective_due = None
            if due is not None and status == "open":
                note += f" Calendar review date: {due.isoformat()}."
        rt.conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
            " satisfied_by_event_id, class, note, created_at) VALUES (?, 'DL-35', ?, ?, ?, ?, ?, 'M', ?, ?)"
            " ON CONFLICT (application_id, deadline_rule_id, trigger_event_id, class) DO UPDATE SET"
            " due_at=excluded.due_at, status=excluded.status, satisfied_by_event_id=excluded.satisfied_by_event_id,"
            " note=excluded.note",
            (
                application_id,
                trigger.event_id,
                request,
                effective_due.isoformat() if effective_due else None,
                status,
                proof,
                note,
                now,
            ),
        )
        sync_task(
            rt, application_id, "DL-35", trigger.event_id, status, "Provide the written homeownership counseling list."
        )

    if recheck:
        return

    # Do not reuse or rewrite the historical ended occurrence after an actual reversal.
    # This prototype is limited to one request because reversal event keys are not subject-scoped.
    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application_id,)).fetchall()
    if len(requests) != 1:
        return
    request = requests[0]["id"]
    state = lifecycle(rt, application_id)
    if state.terminal is not None:
        return
    actual = determinations.current(rt.conn, "AR-20", request)
    if actual is None or actual.outcome != "covered":
        return
    for reversal, denial in state.reversals:
        if (
            not _current(reversal, rt)
            or not _current(denial, rt)
            or not denial_includes(rt, application_id, denial, request)
        ):
            continue
        for trigger in triggers:
            if trigger.payload.get("credit_request_id") != request or _order(trigger) >= _order(denial):
                continue
            previous = rt.conn.execute(
                "SELECT status, note FROM deadline WHERE application_id=? AND deadline_rule_id='DL-35' "
                "AND trigger_event_id=? AND class='M'",
                (application_id, trigger.event_id),
            ).fetchone()
            if (
                previous is None
                or previous["status"] != "not_applicable"
                or previous["note"] != "The applicant withdrew or the lender denied before the last business day."
            ):
                continue
            inserted = rt.conn.execute(
                "INSERT OR IGNORE INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, "
                "due_at, status, satisfied_by_event_id, class, note, created_at) "
                "VALUES (?, 'DL-35', ?, ?, NULL, 'open', NULL, 'M', ?, ?)",
                (
                    application_id,
                    reversal.event_id,
                    request,
                    "Review the counseling obligation after the denial reversal; timing is not determined.",
                    now,
                ),
            ).rowcount
            if inserted:
                sync_task(
                    rt,
                    application_id,
                    "DL-35",
                    reversal.event_id,
                    "open",
                    "Review the counseling obligation after the denial reversal.",
                )
