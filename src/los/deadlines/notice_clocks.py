"""The deadlines of notices, appraisal copies, credit review and the HMDA register (specification 7.2).

Most rows are data in `data/reference/deadline_rules/c05-deadlines-notice-clocks.csv`. This module holds the rows
that a day count cannot say, the internal warnings (DL-R1) and the test of a review request (DL-19).

Import this module to register its functions, its event types and its handlers. The engine does not import it.
The warnings (DL-R1) run when `warnings(rt, application_id)` is called. `install_warning_handler()` makes them
run after `sync` on every event; the start-up code calls it once.
"""

from __future__ import annotations

import calendar
import hashlib
import json
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from los.calendars import BD_G, CD, WAITING, add_days, reg_b_business_days
from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.engine import (
    REG_B,
    Computed,
    DeadlineRule,
    checked_qualitative_clock,
    checked_trid_clock,
    copy_receipt_day,
    dated_reg_b_calendar,
    deadline,
    event_day,
    load_rules,
    parse_day,
)
from los.deadlines.fca_notice_evidence import latest_actual_receipt, valid_actual_receipt
from los.deadlines.valuation_evidence import eligible_valuation_applicants
from los.errors import ControlError, FactError
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, events_of, on_event, register_event_type

NOTICE_DELIVERED = "EV-11"
APPRAISAL_COPY_DELIVERED = "appraisal_copy_delivered"
APPRAISAL_COPY_WAIVER = "appraisal_copy_waiver"
COMMITTEE_MEETING = "committee_meeting_scheduled"
REQUEST_WINDOW_DAYS = 60
REVIEW_REQUEST_DAYS = 30
REASONS_DAYS = 30
APPRAISAL_COPY_WAIT = 3
COMMITTEE_NOTICE_DAYS = 15
COMMITTEE_DECISION_DAYS = 30
REGISTER_DAYS = 30
REGISTER_CLOCK_REVIEW = "HMDA register dated clock needs review"
WARNING_LEAD_PARAMETER = "deadline_warning_lead_days"
WARNING_NOTE = "internal warning, not the legal deadline"
NOTICE_CAP_RULES = ("DL-08", "DL-08 regime b", "DL-12")


def incomplete_notice_proved(rt: Runtime, application_id: str, event: Event) -> tuple[bool, date | None]:
    """Check linked N-02 content; keep unbound legacy events as historical assertions."""
    from los.deadlines.fca_notice_evidence import WRITTEN, required_notice_recipients
    from los.notices.render import render

    ids = event.payload.get("communication_ids")
    if ids is None:
        return event.payload.get("method") != "oral", None
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i for i in ids):
        return False, None
    states = [
        e
        for e in events_of(rt, application_id, "state_changed")
        if (e.occurred_at, e.event_id) < (event.occurred_at, event.event_id)
    ]
    marked = max(states, key=lambda e: (e.occurred_at, e.event_id), default=None)
    if marked is None or marked.payload.get("to") != "incomplete":
        return False, None
    reason = marked.payload.get("reason")
    if not isinstance(reason, str) or not reason.startswith("Missing items: "):
        return False, None
    expected_items = reason.removeprefix("Missing items: ").split("; ")
    recipients = set(required_notice_recipients(rt, application_id))
    for communication_id in ids:
        send_events = [
            e
            for e in events_of(rt, application_id, "notice_sent:N-02")
            if communication_id in e.payload.get("communication_ids", [])
            and (marked.occurred_at, marked.event_id)
            < (e.occurred_at, e.event_id)
            <= (event.occurred_at, event.event_id)
        ]
        if not send_events:
            continue
        row = rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (communication_id,)).fetchone()
        if (
            row is None
            or row["application_id"] != application_id
            or row["template_id"] != "N-02"
            or row["recipient_party_id"] not in recipients
            or row["method"] not in WRITTEN
            or hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]
        ):
            continue
        try:
            data = json.loads(row["data_snapshot"])
            items = data["items_needed"]
            sent = datetime.fromisoformat(row["sent_at"])
            sent_day = sent.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
            respond_by = date.fromisoformat(data["respond_by"])
            if (
                not isinstance(data["creditor_name"], str)
                or not data["creditor_name"].strip()
                or not isinstance(items, list)
                or not items
                or items != expected_items
                or not all(isinstance(i, str) and i.strip() for i in items)
                or int(data["cure_days"]) <= 0
                or sent.utcoffset() is None
                or sent < marked.occurred_at
                or sent > event.occurred_at
                or not any(e.occurred_at == sent and e.payload.get("method") == row["method"] for e in send_events)
                or respond_by != add_days(sent_day, int(data["cure_days"]), CD, rt.calendars)
                or render("N-02", data).text != row["content"]
            ):
                continue
            return True, respond_by
        except (KeyError, TypeError, ValueError, FactError):
            continue
    return False, None


def combined_counteroffer_notice(rt: Runtime, application_id: str, trigger: Event) -> Event | None:
    """Find a bound written counteroffer notice with its adverse-action content."""
    from los.deadlines.fca_notice_evidence import decision_notice_recipients, written_notice_sends
    from los.notices.render import _ACTION_STATEMENTS, render
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption

    decision_id, ids = trigger.payload.get("decision_id"), trigger.payload.get("communication_ids")
    if (
        not isinstance(decision_id, str)
        or not isinstance(ids, list)
        or not ids
        or not all(isinstance(i, str) and i for i in ids)
        or len(set(ids)) != len(ids)
    ):
        return None
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() != "legacy":
        if source.binding_status() != "matched":
            return None
        row = read_los_policy_adoption(
            rt.conn,
            "lender.d03.combined_notice",
            event_day(trigger),
            unit="none",
            selector="event_date",
            value_type="text",
        )
        if row.bundle_id != source.matched_release() or row.status not in ("before_adoption", "active"):
            return None
        if row.status == "active" and (
            row.selected is None or row.selected.value != "counteroffer reasons and review rights at decision"
        ):
            return None
    decision = next(
        (e for e in events_of(rt, application_id, "EV-10") if e.payload.get("decision_id") == decision_id), None
    )
    if decision is None or decision.payload.get("decision") not in ("counteroffer", "approve_reduced"):
        return None
    recipients = decision_notice_recipients(rt, application_id, decision)
    if not recipients:
        return None
    valid = []
    for party in recipients:
        matched = next(
            (
                (i, event)
                for i in ids
                if (event := written_notice_sends(rt, application_id, decision_id, communication_id=i).get(party))
                and event.event_id < trigger.event_id
                and event.occurred_at <= trigger.occurred_at
            ),
            None,
        )
        if matched is None:
            return None
        communication_id, event = matched
        row = rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (communication_id,)).fetchone()
        try:
            data = json.loads(row["data_snapshot"])
            reasons = data["reasons"]
            if (
                data["action_statement"] != _ACTION_STATEMENTS[decision.payload["decision"]]
                or not all(
                    isinstance(data[k], str) and data[k].strip()
                    for k in ("creditor_name", "creditor_address", "ecoa_agency_name_address")
                )
                or not isinstance(reasons, list)
                or not reasons
                or not all(
                    isinstance(r, dict) and isinstance(r.get("label"), str) and r["label"].strip() for r in reasons
                )
                or render("N-01", data).text != row["content"]
            ):
                return None
        except (KeyError, TypeError, ValueError, FactError):
            return None
        valid.append(event)
    return max(valid, key=lambda e: (e.occurred_at, e.event_id))


for _name, _definition in (
    ("notice_of_incompleteness_sent", "Written notice of incompleteness sent to the applicant"),
    ("notice_sent:N-02", "Notice N-02 (incompleteness) sent"),
    ("counteroffer_notified", "Counteroffer notified to the applicant"),
    ("counteroffer_accepted", "Applicant accepted or used the counteroffer"),
    ("statement_of_reasons_requested", "Applicant asked for the statement of reasons"),
    ("appraisal_notice_sent", "Notice of the right to receive appraisal copies sent"),
    (APPRAISAL_COPY_DELIVERED, "Copy of an appraisal or written valuation delivered to the applicant"),
    (APPRAISAL_COPY_WAIVER, "Applicant waived the timing of the appraisal copy"),
    ("will_not_consummate", "Determination that consummation will not occur"),
    (COMMITTEE_MEETING, "Credit review committee meeting set; the payload `meeting_date` holds the date"),
    ("committee_notice_sent", "Applicant told when the committee will meet"),
    ("committee_decision_made", "Committee decision made"),
    ("independent_evaluation_requested", "Applicant asked for an independent collateral evaluation"),
    ("evaluator_list_provided", "List of three approved independent evaluators given to the applicant"),
    ("evaluator_engaged", "Applicant engaged an independent evaluator"),
    ("reporting_year_ended", "The HMDA reporting year ended"),
):
    register_event_type(_name, _definition)


@deadline("DL-09a")
@implements("DL-09a")
def incompleteness_cure_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """Start the applicant window only on a supported written notice."""
    proved, response_day = incomplete_notice_proved(rt, application_id, trigger)
    if not proved:
        return None
    key = "deadline.dl_09a.row_5" if trigger.event_type == "notice_of_incompleteness_sent" else "deadline.dl_09a.row_6"
    if not checked_qualitative_clock(rt, key, event_day(trigger)):
        return Computed(None, "Dated deadline clock needs review")
    if response_day is not None:
        return Computed(response_day)
    from los.notices.render import incomplete_cure_days

    try:
        days = incomplete_cure_days(rt, event_day(trigger))
    except (FactError, TypeError, ValueError):
        return None
    return Computed(add_days(event_day(trigger), days, CD, rt.calendars))


@deadline("DL-11")
@implements("DL-11")
def statement_of_reasons_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """30 CD after the request, when the request comes within 60 CD after the notification."""
    requested = event_day(trigger)
    notices = [e for e in events_of(rt, application_id, NOTICE_DELIVERED) if e.occurred_at <= trigger.occurred_at]
    if "notice_event_id" in trigger.payload:
        linked = next((e for e in notices if e.event_id == trigger.payload["notice_event_id"]), None)
        if linked is None:
            return None
        notified = _receipt_day(linked) if linked.payload.get("received_at") else event_day(linked)
    else:
        # Old tracked requests may predate an explicit notice linkage. An unrelated completion never matches them.
        sends = [e for e in notices if not e.payload.get("received_at")]
        if not notices:
            return None
        notified = event_day(sends[-1]) if sends else _receipt_day(notices[-1])
    if not notified <= requested <= add_days(notified, REQUEST_WINDOW_DAYS, CD, rt.calendars):
        return None
    count = checked_trid_clock(rt, "DL-11", requested, REASONS_DAYS)
    if count is None:
        return Computed(None, "Dated deadline clock needs review")
    return Computed(add_days(requested, count, CD, rt.calendars), "statement of reasons due")


@deadline("DL-14")
@implements("DL-14")
def appraisal_copy_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed:
    """Apply the institutional prompt-copy target effective on completion."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_setting, select_approved_local_parameter

    completed = event_day(trigger)
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    binding = source.binding_status()
    note = "institution prompt-copy target, not a legal deadline"
    try:
        if binding == "legacy":
            found = rt.params.get("valuation_copy_prompt_days", completed)
            days = int(found[0]) if found is not None else 0
        elif binding == "matched":
            selected = read_los_setting(
                rt.conn,
                "policy.native.valuation_copy_prompt_days",
                completed,
                unit="day",
                selector="effective_date",
                value_type="integer",
            )
            if selected is None or trigger.occurred_at.utcoffset() is None or trigger.recorded_at.utcoffset() is None:
                return Computed(None, "institution prompt-copy target needs review")
            observed = min(trigger.occurred_at, trigger.recorded_at, rt.clock.now())
            local = select_approved_local_parameter(
                rt.conn, name="valuation_copy_prompt_days", as_of=completed, baseline=selected, observed_at=observed
            )
            if local.status == "review" or type(local.value) is not int or local.value < 0:
                return Computed(None, "institution prompt-copy target needs review")
            days = local.value
            if local.status == "local_unpublished":
                note += f"; locally approved unpublished parameter version {local.version}"
        else:
            return Computed(None, "institution prompt-copy target needs review")
        return Computed(add_days(completed, days, CD, rt.calendars), note)
    except (KeyError, TypeError, ValueError, FactError, OverflowError):
        return Computed(None, "institution prompt-copy target needs review")


@deadline("DL-14 waiting")
@implements("DL-14")
def appraisal_copy_waiting(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """Consummation not before 3 REG-B business days after the copy is delivered."""
    received = copy_receipt_day(rt, trigger, hpml=False)
    if received is None:
        return None
    calendar = dated_reg_b_calendar(rt, received, notice=False, application_id=application_id)
    if calendar is None:
        return None
    due = (
        reg_b_business_days(received, APPRAISAL_COPY_WAIT, WAITING, rt.calendars)
        if calendar == REG_B
        else add_days(received, APPRAISAL_COPY_WAIT, calendar, rt.calendars)
    )
    return Computed(due, "DL-14 waiting")


@deadline("DL-14b")
@implements("DL-14b")
def appraisal_no_closing_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """The 30-day no-closing period applies only when an applicant gave a documented waiver."""
    for waiver in events_of(rt, application_id, APPRAISAL_COPY_WAIVER):
        p = waiver.payload
        if not (
            waiver.event_id < trigger.event_id
            and waiver.occurred_at <= trigger.occurred_at
            and p.get("affirmative") is True
            and p.get("form") in ("oral", "written")
            and str(p.get("evidence") or "").strip()
            and p.get("applicant_party_id")
        ):
            continue
        if p["applicant_party_id"] in eligible_valuation_applicants(rt, application_id):
            return Computed(add_days(event_day(trigger), 30, CD, rt.calendars))
    return None


@deadline("DL-15")
@implements("DL-15")
def hpml_disclosure_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """3 creditor business days after EV-03. No row exists before the first AR-05 determination.

    The row has `days_after` in the CSV, so the engine gives the same date when this function is not loaded.
    See the issue file: the engine reading (no determination counts as applies) would give every loan a row.
    """
    known = rt.conn.execute(
        "SELECT 1 FROM determination WHERE rule_id = 'AR-05' AND superseded_at IS NULL AND subject_id IN"
        " (SELECT ? UNION SELECT id FROM credit_request WHERE application_id = ?) LIMIT 1",
        (application_id, application_id),
    ).fetchone()
    if known is None:
        return None
    day = event_day(trigger)
    count = checked_trid_clock(rt, "DL-15", day, APPRAISAL_COPY_WAIT)
    if count is None:
        return Computed(None, "Dated deadline clock needs review")
    return Computed(add_days(day, count, BD_G, rt.calendars))


def hpml_later_trigger(rt: Runtime, application_id: str, trigger: Event) -> Event | None:
    """Find a later supported transition without replacing an earlier hold."""
    # Use a later transition only when its event identifies both persisted
    # determinations. Unknown earlier history keeps the conservative clock.
    from los.workflow.events import events_of

    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,)).fetchall()
    for request in requests:
        history = rt.conn.execute(
            "SELECT outcome, details, evaluated_at FROM determination WHERE rule_id = 'AR-05' AND subject_id = ? "
            "ORDER BY determination_id",
            (request[0],),
        ).fetchall()
        try:
            before = [row for row in history if datetime.fromisoformat(row["evaluated_at"]) <= trigger.occurred_at]
        except (TypeError, ValueError):
            return None
        if not before:
            return None
        old = before[-1]
        if old["outcome"] not in {"not_hpml", "not_applicable"} and not (
            old["outcome"] == "hpml" and json.loads(old["details"]).get("appraisal_required") is False
        ):
            return None
    for event in events_of(rt, application_id, "determinations_changed"):
        if event.occurred_at <= trigger.occurred_at:
            continue
        for item in event.payload.get("hpml_history", []):
            if item.get("outcome") != "hpml" or item.get("appraisal_required") is not True:
                continue
            rows = rt.conn.execute(
                "SELECT determination_id, outcome, details FROM determination WHERE rule_id='AR-05' AND subject_id=? "
                "AND determination_id IN (?, ?)",
                (item.get("request_id"), item.get("previous_determination_id"), item.get("determination_id")),
            ).fetchall()
            actual = {row["determination_id"]: row for row in rows}
            previous = actual.get(item.get("previous_determination_id"))
            current = actual.get(item.get("determination_id"))
            if previous is None or current is None or current["outcome"] != "hpml":
                continue
            if previous["outcome"] != item.get("previous_outcome") or current["outcome"] != item["outcome"]:
                continue
            old_duty = json.loads(previous["details"]).get("appraisal_required")
            new_duty = json.loads(current["details"]).get("appraisal_required")
            if new_duty is not True or not (
                previous["outcome"] in {"not_hpml", "not_applicable"}
                or (previous["outcome"] == "hpml" and old_duty is False)
            ):
                continue
            # Any intervening unknown or existing duty retains the original hold.
            prior = rt.conn.execute(
                "SELECT outcome, details, evaluated_at FROM determination WHERE rule_id='AR-05' "
                "AND subject_id IN (SELECT id FROM credit_request WHERE application_id=?) AND determination_id < ?",
                (application_id, current["determination_id"]),
            ).fetchall()
            for row in prior:
                try:
                    after_trigger = datetime.fromisoformat(row["evaluated_at"]) > trigger.occurred_at
                except (TypeError, ValueError):
                    return None
                if after_trigger and (
                    row["outcome"] == "indeterminate"
                    or (row["outcome"] == "hpml" and json.loads(row["details"]).get("appraisal_required") is not False)
                ):
                    return None
            return event
    return None


@deadline("DL-16")
@implements("DL-16")
def hpml_copy_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed:
    """Track the appraisal receipt timing duty before consummation."""
    if not checked_qualitative_clock(rt, "deadline.dl_16.row_17", event_day(trigger)):
        return Computed(None, "Dated deadline clock needs review")
    return Computed(None, "HPML appraisal copy receipt timing before consummation")


@deadline("DL-16 waiting")
@implements("DL-16")
def hpml_copy_waiting(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """Consummation not before 3 general business days after receipt. No waiver counts."""
    received = copy_receipt_day(rt, trigger)
    if received is None:
        return None
    count = checked_trid_clock(rt, "DL-16 waiting", received, APPRAISAL_COPY_WAIT)
    if count is None:
        return Computed(None, "Dated deadline clock needs review")
    due = add_days(received, count, BD_G, rt.calendars)
    return Computed(due, "DL-16 waiting")


@deadline("DL-18")
@implements("DL-18")
def decision_notice_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """Keep the existing FCA notice clock separate from the institutional D01 targets."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_setting

    start = event_day(trigger)
    if not checked_qualitative_clock(rt, "deadline.dl_18.row_20", start):
        return Computed(None, "Dated deadline clock needs review")
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        found = rt.params.get("prompt_decision_notice_days", start)
        count = int(found[0]) if found is not None else 30
    else:
        row = read_los_setting(
            rt.conn,
            "policy.native.prompt_decision_notice_days",
            start,
            unit="day",
            selector="event_date",
            value_type="integer",
        )
        if (
            source.binding_status() != "matched"
            or row is None
            or row.bundle_id != source.matched_release()
            or type(row.value) is not int
            or row.value < 0
        ):
            return None
        count = row.value
    due = add_days(start, count, CD, rt.calendars)
    marks = ",".join("?" for _ in NOTICE_CAP_RULES)
    rows = rt.conn.execute(
        f"SELECT due_at FROM deadline WHERE application_id = ? AND class = 'M' AND due_at IS NOT NULL"
        f" AND status IN ('open', 'met', 'missed') AND deadline_rule_id IN ({marks})",
        (application_id, *NOTICE_CAP_RULES),
    ).fetchall()
    for row in rows:
        due = min(due, date.fromisoformat(row["due_at"]))
    return Computed(due, "FCA notice of decision")


def _receipt_day(event: Event) -> date:
    return parse_day(event.payload.get("received_at")) or event_day(event)


def review_window_end(rt: Runtime, event: Event) -> date:
    day = _receipt_day(event)
    count = checked_trid_clock(rt, "DL-19", day, REVIEW_REQUEST_DAYS)
    if count is None:
        raise ControlError("The dated review request clock needs review.", spec_ids=("DL-19",))
    return add_days(day, count, CD, rt.calendars)


@deadline("DL-19")
@implements("DL-19")
def review_request_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """30 CD after the applicant receives the notice. A send is not evidence of receipt."""
    if not valid_actual_receipt(rt, application_id, trigger):
        return None
    row = rt.conn.execute(
        "SELECT recipient_party_id FROM communication WHERE communication_id = ?",
        (trigger.payload.get("communication_id"),),
    ).fetchone()
    first = latest_actual_receipt(rt, application_id, party_id=row["recipient_party_id"]) if row else None
    if first is None or first.payload.get("communication_id") != trigger.payload.get("communication_id"):
        return None
    try:
        due = review_window_end(rt, trigger)
    except ControlError:
        return Computed(None, "Dated review request clock needs review")
    return Computed(due, "request for review window")


def latest_review_receipt(rt: Runtime, application_id: str) -> Event | None:
    """Return the designated applicant's latest verified actual receipt."""
    return latest_actual_receipt(rt, application_id)


@implements("DL-19")
def review_request_is_timely(rt: Runtime, application_id: str, received_on: date) -> bool:
    """True when a review request that arrives on `received_on` is inside the window of the last notice."""
    notice = latest_review_receipt(rt, application_id)
    if notice is None:
        return False
    return _receipt_day(notice) <= received_on <= review_window_end(rt, notice)


def _meeting_date(trigger: Event) -> date | None:
    return parse_day(trigger.payload.get("meeting_date"))


@deadline("DL-20")
@implements("DL-20")
def committee_notice_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """At least 15 CD before the meeting: the meeting date minus 15 days."""
    meeting = _meeting_date(trigger)
    if meeting is None:
        return None
    count = checked_trid_clock(rt, "DL-20", meeting, COMMITTEE_NOTICE_DAYS)
    if count is None:
        return Computed(None, "Dated deadline clock needs review")
    return Computed(meeting - timedelta(days=count), "committee meeting notice")


def actual_committee_meeting(rt: Runtime, application_id: str, scheduled: Event) -> date | None:
    """Return the evidenced meeting day for the exact scheduled review."""
    from los.services.facts import _escrow_document

    matching = [
        event
        for event in events_of(rt, application_id, "committee_meeting_held")
        if event.payload.get("schedule_event_id") == scheduled.event_id
    ]
    if len(matching) != 1:
        return None
    event = matching[0]
    try:
        doc = event.payload["document"]
        day = date.fromisoformat(event.payload["meeting_date"])
        if (
            day.isoformat() != event.payload["meeting_date"]
            or day > event_day(event)
            or day < event_day(scheduled)
            or not event.recorded_by
            or event.evidence_document_ids != (doc["document_id"],)
            or _escrow_document(rt, application_id, doc["document_id"], event.recorded_at) != doc
            or _escrow_document(rt, application_id, doc["document_id"], rt.clock.now()) != doc
        ):
            return None
    except (ValueError, TypeError, KeyError, FactError):
        return None
    return day


@deadline("DL-21")
@implements("DL-21")
def committee_decision_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """30 CD after the meeting."""
    scheduled = _meeting_date(trigger)
    if scheduled is None:
        return None
    actual = actual_committee_meeting(rt, application_id, trigger)
    has_attestation = any(
        event.payload.get("schedule_event_id") == trigger.event_id
        for event in events_of(rt, application_id, "committee_meeting_held")
    )
    if has_attestation and actual is None:
        return Computed(None, "Actual meeting evidence needs review")
    meeting = actual or scheduled
    count = checked_trid_clock(rt, "DL-21", meeting, COMMITTEE_DECISION_DAYS)
    if count is None:
        return Computed(None, "Dated deadline clock needs review")
    note = "committee decision" if actual else "Scheduled projection; actual meeting evidence needs review"
    return Computed(add_days(meeting, count, CD, rt.calendars), note)


@deadline("DL-31")
@implements("DL-31")
def register_row_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """30 CD after the end of the calendar quarter of the final action."""
    from los.rdd_continuity import load_continuity_overlay
    from los.rules.sources import DatabaseSource
    from los.suite_data import _CONTINUITY_DIGEST, _TRUSTED_CONTINUITY_ROOT, read_los_setting

    action = parse_day(trigger.payload.get("final_action_on"))
    if action is None:
        return None
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    count = REGISTER_DAYS
    if source.binding_status() != "legacy":
        if source.binding_status() != "matched":
            return Computed(None, REGISTER_CLOCK_REVIEW)
        key = "deadline.dl_31.row_26"
        row = read_los_setting(rt.conn, key, action, unit="none", selector="event_date", value_type="object")
        historical = False
        if row is None:
            try:
                decisions = load_continuity_overlay(_TRUSTED_CONTINUITY_ROOT, expected_digest=_CONTINUITY_DIGEST)
                first = min(date.fromisoformat(item["effective_start"]) for item in decisions if item["key"] == key)
                if action < first:
                    row = read_los_setting(rt.conn, key, first, unit="none", selector="event_date", value_type="object")
                    historical = True
            except (OSError, ValueError, KeyError):
                return Computed(None, REGISTER_CLOCK_REVIEW)
        if row is None or row.bundle_id != source.matched_release() or not isinstance(row.value, dict):
            return Computed(None, REGISTER_CLOCK_REVIEW)
        value = row.value
        if (
            value.get("native_id") != "DL-31"
            or value.get("legal_event") != "end of calendar quarter of final action"
            or value.get("condition")
            != "Native final-action trigger must use the end of its quarter, not 30 days from action."
        ):
            return Computed(None, REGISTER_CLOCK_REVIEW)
        clock = value.get("clock")
        match = re.fullmatch(r"([1-9][0-9]*) calendar days", clock) if isinstance(clock, str) else None
        if match is None:
            return Computed(None, REGISTER_CLOCK_REVIEW)
        count = REGISTER_DAYS if historical else int(match.group(1))
    month = (action.month - 1) // 3 * 3 + 3
    quarter_end = date(action.year, month, calendar.monthrange(action.year, month)[1])
    return Computed(add_days(quarter_end, count, CD, rt.calendars), "register row")


@deadline("DL-32")
@implements("DL-32")
def annual_register_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed:
    """Use the annual reporting row at the reporting year end."""
    due = annual_due_for_year(event_day(trigger).year, rt=rt)
    return Computed(due, "annual register submission" if due else "Dated annual reporting clock needs review")


def annual_due_for_year(year: int, *, rt: Runtime | None = None) -> date | None:
    """Select the annual deadline without changing the separate register clock."""
    month, day = 3, 1
    if rt is not None:
        from los.rdd_continuity import load_continuity_overlay
        from los.rules.sources import DatabaseSource
        from los.suite_data import _CONTINUITY_DIGEST, _TRUSTED_CONTINUITY_ROOT, read_los_setting

        source = DatabaseSource(rt.conn, rt.catalog, rt.params)
        if source.binding_status() != "legacy":
            if source.binding_status() != "matched":
                return None
            row = read_los_setting(
                rt.conn,
                "hmda.annual_reporting",
                date(year, 12, 31),
                unit="none",
                selector="event_date",
                value_type="object",
            )
            historical = False
            if row is None:
                try:
                    decisions = load_continuity_overlay(_TRUSTED_CONTINUITY_ROOT, expected_digest=_CONTINUITY_DIGEST)
                    first = min(
                        date.fromisoformat(item["effective_start"])
                        for item in decisions
                        if item["key"] == "hmda.annual_reporting"
                    )
                    if date(year, 12, 31) < first:
                        row = read_los_setting(
                            rt.conn,
                            "hmda.annual_reporting",
                            first,
                            unit="none",
                            selector="event_date",
                            value_type="object",
                        )
                        historical = True
                except (OSError, ValueError, KeyError):
                    return None
            if row is None or row.bundle_id != source.matched_release() or not isinstance(row.value, dict):
                return None
            value = row.value
            if (
                value.get("scope") != "annual_register"
                or value.get("year") != "following_reporting_year"
                or value.get("weekend") != "next_monday"
                or value.get("minimum_retention_years") != "3"
                or not isinstance(value.get("month_day"), str)
                or not re.fullmatch(r"[0-9]{2}-[0-9]{2}", value["month_day"])
            ):
                return None
            if not historical:
                month, day = map(int, value["month_day"].split("-"))
    try:
        due = date(year + 1, month, day)
    except ValueError:
        return None
    if due.weekday() >= 5:
        due += timedelta(days=7 - due.weekday())
    return due


@implements("DL-R1")
def warnings(rt: Runtime, application_id: str) -> None:
    """Add a class O row for each open class M row that has a date. It records no event.

    The O row is due at the M date minus `deadline_warning_lead_days` (calendar days). A `not_before` row is
    not a deadline and gets no warning. When the M row is no longer open, its O row becomes `not_applicable`.
    """
    waiting = {r.spec_id for r in load_rules(rt.reference_dir) if r.method == "not_before"}
    now = rt.clock.now()
    found = rt.params.get(WARNING_LEAD_PARAMETER, now.date())
    lead = int(found[0]) if found is not None else 0
    with transaction(rt.conn):
        for row in rt.conn.execute(
            "SELECT * FROM deadline WHERE application_id = ? AND class = 'M' AND due_at IS NOT NULL"
            " ORDER BY deadline_id",
            (application_id,),
        ).fetchall():
            if row["deadline_rule_id"] in waiting:
                continue
            warn_on = date.fromisoformat(row["due_at"]) - timedelta(days=lead)
            existing = rt.conn.execute(
                "SELECT deadline_id, status, due_at FROM deadline WHERE application_id = ? AND deadline_rule_id = ?"
                " AND trigger_event_id = ? AND class = 'O'",
                (application_id, row["deadline_rule_id"], row["trigger_event_id"]),
            ).fetchone()
            if existing is not None:
                if row["status"] == "open" and (
                    existing["status"] == "not_applicable" or existing["due_at"] != warn_on.isoformat()
                ):
                    rt.conn.execute(
                        "UPDATE deadline SET due_at = ?, status = 'open' WHERE deadline_id = ?",
                        (warn_on.isoformat(), existing["deadline_id"]),
                    )
                elif row["status"] != "open" and existing["status"] == "open":
                    rt.conn.execute(
                        "UPDATE deadline SET status = 'not_applicable' WHERE deadline_id = ?",
                        (existing["deadline_id"],),
                    )
                continue
            if row["status"] != "open":
                continue
            rt.conn.execute(
                "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
                " satisfied_by_event_id, class, note, created_at) VALUES (?,?,?,?,?,'open',NULL,'O',?,?)",
                (
                    application_id,
                    row["deadline_rule_id"],
                    row["trigger_event_id"],
                    row["subject_id"],
                    warn_on.isoformat(),
                    WARNING_NOTE,
                    now.isoformat(),
                ),
            )


def _warn_on_event(rt: Runtime, event: Event) -> None:
    warnings(rt, event.application_id)


def install_warning_handler() -> None:
    """Run `warnings` after each event. Call it once at start-up, after `los.deadlines.engine` is imported.

    The handler is not registered on import: a handler for every event would add class O rows to each test
    that imports this module. The engine handler registered first, so `sync` runs before `warnings`.
    """
    on_event("*")(_warn_on_event)
