"""The deadline engine (specification 3.10, 7.2; architecture section 10).

A deadline rule is a row of a file in `data/reference/deadline_rules/`. A row that cannot say the rule has
`method` `function`, or it is a `not_before` row with a function registered under its `spec_id`.
`sync` turns the events of one application into `deadline` rows. It is idempotent and it records no event.
"""

from __future__ import annotations

import csv
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo

from los.calendars import BD_G, BD_P, DEADLINE, WAITING, add_days, reg_b_business_days
from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.ended_duties import CLOSING_ONLY, PRIOR_TO_EXTENSION, Lifecycle, closing_duty_ended, lifecycle
from los.errors import FactError
from los.rules.determinations import current, effective_outcome
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, events_of, on_event

METHODS = ("days_after", "not_before", "condition", "function")
STATUSES = ("open", "met", "missed", "waived", "not_applicable")
REG_B = "REG-B"
NOT_BEFORE = "not_before"
STATE_TRIGGER = "determinations_changed"
CONSUMMATION = "EV-16"
VALUATION_COMPLETED = "EV-08"
COPY_DELIVERED = "appraisal_copy_delivered"
WAIVER_OF_TIMING = "DL-14a"
SCORE_RULES = {"N-12": "DL-30", "N-13": "DL-30 score"}
COMPLETION_EVENTS = {
    "DL-07a": "tolerance_refund_and_corrected_disclosure_completed",
    "DL-07b": "post_consummation_corrected_disclosure_delivered",
    "DL-11": "statement_of_reasons_delivered",
    "DL-14b": "valuation_copies_delivered",
    "DL-16": "valuation_copies_delivered",
    "DL-16 not closed": "valuation_copies_delivered",
    "DL-23": "evaluation_contract_entered",
    "DL-31": "register_row_recorded",
    "DL-32": "annual_register_submitted",
}
VALUATION_COMPLETIONS = {"DL-14b", "DL-16", "DL-16 not closed"}
# The loan will not close. The duty ends when the copy of each completed valuation went out.
ALL_COPIES_RULES = ("DL-14b", "DL-16 not closed")
# The act has no value after consummation. A row that is open then is missed.
ENDS_AT_CONSUMMATION = (WAIVER_OF_TIMING,)
DATED_NOTICES = {"DL-01", "DL-03", "DL-04", "DL-08", "DL-08 regime b", "DL-09", "DL-10", "DL-12", "DL-18"}
DATED_NOTICES.update(COMPLETION_EVENTS)
WITHDRAWABLE = {
    "DL-01",
    "DL-02",
    "DL-03",
    "DL-04",
    "DL-04 receipt",
    "DL-05",
    "DL-06",
    "DL-08",
    "DL-08 regime b",
    "DL-09",
    "DL-09a",
    "DL-10",
    "DL-12",
    "DL-13",
    "DL-15",
    "DL-17",
    "DL-18",
    "DL-19",
    "DL-20",
    "DL-21",
    "DL-22",
    "DL-23",
    "DL-24",
    "DL-25",
    "DL-26",
    "DL-27",
    "DL-28",
    "DL-29",
    "DL-33",
    "DL-34",
}


@dataclass(frozen=True)
class DeadlineRule:
    """One row of a deadline rule file."""

    spec_id: str
    title: str
    trigger: str
    stops_on: str
    applies_when: tuple[str, ...]
    method: str
    days: str
    calendar: str
    obligation_class: str
    cite: str
    part_i: str


@dataclass(frozen=True)
class Computed:
    """The result of a deadline function: a date (or `None` for no date) and a note."""

    due_at: date | None
    note: str = ""
    cutoff: date | None = None


@dataclass(frozen=True)
class Deadline:
    """One row of the table `deadline`."""

    deadline_id: int
    application_id: str
    deadline_rule_id: str
    trigger_event_id: int
    subject_id: str
    due_at: date | None
    status: str
    satisfied_by_event_id: int | None
    cls: str
    note: str
    created_at: str


DeadlineFunction = Callable[[Runtime, str, DeadlineRule, Event], "Computed | None"]

# {spec_id of the rule row: function}
FUNCTIONS: dict[str, DeadlineFunction] = {}

_RULE_CACHE: dict[Path, tuple[tuple[tuple[str, float], ...], list[DeadlineRule]]] = {}


def deadline(rule_id: str) -> Callable[[DeadlineFunction], DeadlineFunction]:
    """Register the function of a rule row. It returns `Computed` or `None` (no deadline yet)."""

    def register(function: DeadlineFunction) -> DeadlineFunction:
        FUNCTIONS[rule_id] = function
        return function

    return register


def load_rules(reference_dir: str | Path) -> list[DeadlineRule]:
    """Read every CSV file of `deadline_rules/` (in name order) and return the rows."""
    folder = Path(reference_dir) / "deadline_rules"
    rules: list[DeadlineRule] = []
    for path in sorted(folder.glob("*.csv")):
        with path.open(newline="", encoding="utf-8") as handle:
            for number, row in enumerate(csv.DictReader(handle), start=2):
                method = (row.get("method") or "").strip()
                if method not in METHODS:
                    raise FactError(f"{path.name} line {number}: the method '{method}' is not known.")
                rules.append(
                    DeadlineRule(
                        spec_id=row["spec_id"].strip(),
                        title=row.get("title", "").strip(),
                        trigger=row["trigger"].strip(),
                        stops_on=(row.get("stops_on") or "").strip(),
                        applies_when=tuple((row.get("applies_when") or "").split()),
                        method=method,
                        days=(row.get("days") or "").strip(),
                        calendar=(row.get("calendar") or "").strip(),
                        obligation_class=(row.get("obligation_class") or "M").strip() or "M",
                        cite=row.get("cite", "").strip(),
                        part_i=row.get("part_i", "").strip(),
                    )
                )
    return rules


def _rules(rt: Runtime) -> list[DeadlineRule]:
    folder = Path(rt.reference_dir) / "deadline_rules"
    stamp = tuple((p.name, p.stat().st_mtime) for p in sorted(folder.glob("*.csv")))
    cached = _RULE_CACHE.get(folder)
    if cached is None or cached[0] != stamp:
        cached = (stamp, load_rules(rt.reference_dir))
        _RULE_CACHE[folder] = cached
    return cached[1]


def event_day(event: Event) -> date:
    """The calendar day of the event time in the institution zone."""
    return event.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()


def _subjects(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,)).fetchall()
    return [application_id, *[r["id"] for r in rows]]


def _condition_holds(rt: Runtime, application_id: str, condition: str) -> bool:
    left, _, expected = condition.partition("=")
    rule_id, _, key = left.partition(".")
    outcomes = [
        (effective_outcome(rt.conn, rule_id, s), current(rt.conn, rule_id, s)) for s in _subjects(rt, application_id)
    ]
    outcomes = [(o, d) for o, d in outcomes if d is not None]
    if not outcomes:
        return True  # no determination yet: the more restrictive reading (DT-1); see the issue file
    for outcome, determination in outcomes:
        if rule_id == "AR-05" and key in {"appraisal_required", "escrow_required"} and expected.lower() == "true":
            # A classification override is not evidence that the actual statutory duty ended.
            actual = determination.details
            if determination.outcome == "hpml" and key in actual:
                value = actual[key]
                if value is True or value is None or str(value).lower() == "unknown":
                    return True
        if outcome == "indeterminate":
            return True
        value = outcome if not key else determination.details.get(key)  # type: ignore[union-attr]
        if condition == "AR-05.appraisal_required=true":
            if outcome == "not_hpml":
                continue
            if value is None or str(value).lower() == "unknown":
                return True
        if value is not None and str(value).lower() == expected.lower():
            return True
    return False


def applies(rt: Runtime, application_id: str, rule: DeadlineRule) -> bool:
    """True when every `applies_when` condition holds. An `indeterminate` outcome counts as applies (DT-1)."""
    return all(_condition_holds(rt, application_id, c) for c in rule.applies_when)


def _count(rt: Runtime, rule: DeadlineRule, start: date) -> int:
    if rule.days.lstrip("-").isdigit():
        return int(rule.days)
    found = rt.params.get(rule.days, start)
    if found is None:
        raise FactError(f"The deadline rule {rule.spec_id} needs the parameter '{rule.days}'.")
    return int(found[0])


def dated_reg_b_calendar(rt: Runtime, day: date, *, notice: bool, application_id: str) -> str | None:
    """Select adopted Reg B calendar, or preserve legacy behavior before adoption."""
    from los.rules import determinations
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption, read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return REG_B
    if source.binding_status() != "matched":
        return None
    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,)).fetchall()
    current = [determinations.current(rt.conn, "AR-07", row[0]) for row in requests]
    scoped = [item for item in current if item is not None and item.details.get("appraisal_copies_required") is True]
    statuses = [item.details.get("valuation_timing_source") for item in scoped]
    if not statuses or all(status is None for status in statuses):
        return REG_B
    if any(status != "selected" for status in statuses):
        return None
    for item in scoped:
        evidence = item.details.get("valuation_timing_evidence")
        if (
            not isinstance(evidence, dict)
            or evidence.get("bundle_id") != source.matched_release()
            or not evidence.get("row_id")
            or not evidence.get("source")
        ):
            return None
    legal = read_los_setting(
        rt.conn, "ecoa.valuation_copy_requirements", day, unit="none", selector="event_date", value_type="object"
    )
    if legal is None or legal.bundle_id != source.matched_release() or legal.value.get("notice_business_days") != "3":
        return None
    keys = {
        "lender.d19.creditor_open_days": "Monday through Friday",
        "lender.d19.holidays_closures": "exclude observed holidays and dated office closures",
        "lender.d19.precise_calendar_separate": "precise business days and calendar days separate",
    }
    adoption = [
        read_los_policy_adoption(rt.conn, key, day, unit="none", selector="event_date", value_type="text")
        for key in keys
    ]
    if all(row.status == "before_adoption" and row.bundle_id == source.matched_release() for row in adoption):
        return REG_B
    if not all(
        row.status == "active"
        and row.selected is not None
        and row.selected.bundle_id == source.matched_release()
        and row.selected.value == expected
        for row, expected in zip(adoption, keys.values(), strict=True)
    ):
        return None
    return BD_G if notice else BD_P


def _trid_loan_estimate_count(rt: Runtime, day: date) -> int | None:
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return 3
    selected = read_los_setting(
        rt.conn, "trid.loan_estimate_timing", day, unit="none", selector="event_date", value_type="object"
    )
    if (
        source.binding_status() != "matched"
        or selected is None
        or selected.bundle_id != source.matched_release()
        or selected.value.get("act") != "deliver_or_place_in_mail"
        or selected.value.get("application_calendar") != "creditor_open_for_substantially_all_business"
    ):
        return None
    try:
        count = int(selected.value["application_notice_business_days"])
        return count if count > 0 else None
    except (TypeError, ValueError, KeyError):
        return None


TRID_CLOCK_REVIEW = "TRID dated clock needs review"

_TRID_CLOCKS = {
    "DL-04": (
        "deadline.dl_04.row_4",
        "business days",
        "sufficient information establishing a permissible revision reason",
        "Applies when revised estimate is used for good-faith analysis; revised Closing Disclosure "
        "can be used subject to timing.",
    ),
    "DL-04 receipt": (
        "deadline.dl_04_receipt.row_5",
        "business days",
        "receipt before consummation",
        "Revised Loan Estimate cannot be provided on or after Closing Disclosure; receipt presumption is separate.",
    ),
    "DL-05": (
        "deadline.dl_05.row_6",
        "business days",
        "consumer receipt before consummation",
        "Exceptions and the business-day definition remain material.",
    ),
    "DL-06": (
        "deadline.dl_06.row_7",
        "business days",
        "consumer receipt before consummation",
        "Only listed inaccurate APR, product or added prepayment penalty changes restart the wait.",
    ),
    "DL-07a": (
        "deadline.dl_07a.row_8",
        "calendar days",
        "consummation",
        "Refund excess and deliver or mail correction; keep both acts distinct.",
    ),
    "DL-07b": (
        "deadline.dl_07b.row_9",
        "days",
        "receipt of sufficient information about qualifying event",
        "Event must occur during 30 days after consummation and change amount actually paid.",
    ),
    "DL-11": (
        "deadline.dl_11.row_8",
        "days",
        "request for reasons",
        "Applicant must request within 60 days of notification; oral and written confirmation duties differ.",
    ),
    "DL-15": (
        "deadline.dl_15.row_16",
        "business days",
        "application receipt or later determination of HPML subject to appraisal rules",
        "The later-determination legal trigger is distinct from the native EV-03 fallback.",
    ),
    "DL-16 waiting": (
        "deadline.dl_16_waiting.row_18",
        "business days",
        "before consummation",
        "Determine applicable legal definition of business day independently of native BD-G label.",
    ),
    "DL-19": (
        "deadline.dl_19.row_21",
        "days",
        "applicant receives lender notice",
        "Source text describes notice of applicant request deadline; actual receipt evidence matters.",
    ),
    "DL-20": (
        "deadline.dl_20.row_22",
        "days",
        "before committee meeting",
        "Native trigger is scheduling, but due date is relative to the meeting; "
        "do not substitute days after scheduling.",
    ),
    "DL-21": (
        "deadline.dl_21.row_23",
        "days",
        "after the meeting",
        "Native scheduling trigger must not replace the actual meeting date; written notice must be prompt.",
    ),
    "DL-09": (
        "deadline.dl_09.row_4",
        "days",
        "receipt of incomplete application",
        "Only matters applicant can complete; notice of action or incompleteness is an alternative.",
    ),
    "DL-16 not closed": (
        "deadline.dl_16_not_closed.row_19",
        "days",
        "creditor determination no consummation",
        "Confirm native event is the actual determination event.",
    ),
    "DL-22": (
        "deadline.dl_22.row_24",
        "days",
        "request for independent collateral evaluation",
        "Three approved independent evaluators; other appraisal standards apply.",
    ),
    "DL-23": (
        "deadline.dl_23.row_25",
        "days",
        "receipt of approved evaluator names",
        "Written contract for services; completion within reasonable time.",
    ),
}


def checked_trid_clock(rt: Runtime, native_id: str, day: date, legacy: int) -> int | None:
    """Read only the named clock without changing its event or applicability."""
    import re

    from los.rdd_continuity import load_continuity_overlay
    from los.rules.sources import DatabaseSource
    from los.suite_data import _CONTINUITY_DIGEST, _TRUSTED_CONTINUITY_ROOT, read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return legacy
    if source.binding_status() != "matched":
        return None
    key, unit, event, condition = _TRID_CLOCKS[native_id]
    row = read_los_setting(rt.conn, key, day, unit="none", selector="event_date", value_type="object")
    historical = False
    if row is None:
        # A checked continuation has an explicit first date. Authenticate both
        # its catalog and the underlying projection before retaining an older
        # native calculation; a damaged or missing current source stays review.
        try:
            decisions = [
                item
                for item in load_continuity_overlay(_TRUSTED_CONTINUITY_ROOT, expected_digest=_CONTINUITY_DIGEST)
                if item["key"] == key
            ]
            first = min(date.fromisoformat(item["effective_start"]) for item in decisions)
            if day < first:
                row = read_los_setting(rt.conn, key, first, unit="none", selector="event_date", value_type="object")
                historical = True
        except (OSError, ValueError, KeyError):
            return None
    if row is None or row.bundle_id != source.matched_release() or not isinstance(row.value, dict):
        return None
    data = row.value
    if data.get("native_id") != native_id or data.get("legal_event") != event or data.get("condition") != condition:
        return None
    clock = data.get("clock")
    match = re.fullmatch(r"([1-9][0-9]*) " + re.escape(unit), clock) if isinstance(clock, str) else None
    return (legacy if historical else int(match.group(1))) if match else None


_QUALITATIVE_CLOCKS = {
    "deadline.dl_09a.row_5": (
        "DL-09a",
        "reasonable period",
        "notice specifies missing information",
        "The regulation does not set one numeric period; a fixed number requires separate policy.",
    ),
    "deadline.dl_09a.row_6": (
        "DL-09a",
        "reasonable period",
        "notice specifies missing information",
        "This is the alternate native trigger for the same duty; avoid double-counting.",
    ),
    "deadline.dl_16.row_17": (
        "DL-16",
        "3 business days or 30 days",
        "before consummation or after determination no consummation",
        "Subject to appraisal rule and exceptions; a Regulation B waiver does not itself waive this duty.",
    ),
    "deadline.dl_18.row_20": (
        "DL-18",
        "prompt",
        "decision on application",
        "Source does not supply a fixed number; lender target is separate from legal promptness.",
    ),
}


def checked_qualitative_clock(rt: Runtime, key: str, day: date) -> bool:
    """Check a nonnumeric duty without inventing a legal numeric period."""
    from los.rdd_continuity import load_continuity_overlay
    from los.rules.sources import DatabaseSource
    from los.suite_data import _CONTINUITY_DIGEST, _TRUSTED_CONTINUITY_ROOT, read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return True
    if source.binding_status() != "matched":
        return False
    row = read_los_setting(rt.conn, key, day, unit="none", selector="event_date", value_type="object")
    if row is None:
        try:
            decisions = load_continuity_overlay(_TRUSTED_CONTINUITY_ROOT, expected_digest=_CONTINUITY_DIGEST)
            first = min(date.fromisoformat(item["effective_start"]) for item in decisions if item["key"] == key)
            if day < first:
                row = read_los_setting(rt.conn, key, first, unit="none", selector="event_date", value_type="object")
        except (OSError, ValueError, KeyError):
            return False
    if row is None or row.bundle_id != source.matched_release() or not isinstance(row.value, dict):
        return False
    native, clock, event, condition = _QUALITATIVE_CLOCKS[key]
    return all(
        row.value.get(name) == expected
        for name, expected in (
            ("native_id", native),
            ("clock", clock),
            ("legal_event", event),
            ("condition", condition),
        )
    )


def checked_presumed_receipt(rt: Runtime, sent: date) -> date | None:
    """Select the TRID non-personal delivery presumption at the delivery date."""
    from los.rdd_continuity import load_continuity_overlay
    from los.rules.sources import DatabaseSource
    from los.suite_data import _CONTINUITY_DIGEST, _TRUSTED_CONTINUITY_ROOT, read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return add_days(sent, 3, BD_P, rt.calendars)
    if source.binding_status() != "matched":
        return None
    key = "trid.presumed_receipt.after_mailing"
    row = read_los_setting(rt.conn, key, sent, unit="business_day", selector="event_date", value_type="integer")
    historical = False
    if row is None:
        try:
            decisions = load_continuity_overlay(_TRUSTED_CONTINUITY_ROOT, expected_digest=_CONTINUITY_DIGEST)
            first = min(date.fromisoformat(item["effective_start"]) for item in decisions if item["key"] == key)
            if sent < first:
                row = read_los_setting(
                    rt.conn, key, first, unit="business_day", selector="event_date", value_type="integer"
                )
                historical = True
        except (OSError, ValueError, KeyError):
            return None
    if row is None or row.bundle_id != source.matched_release() or type(row.value) is not int or row.value <= 0:
        return None
    return add_days(sent, 3 if historical else row.value, BD_P, rt.calendars)


def creditor_nonconsummation_proved(rt: Runtime, trigger: Event) -> bool:
    """Verify a denial decision and its exact linked final-action transition."""
    if trigger.event_type != "will_not_consummate" or trigger.payload.get("final_action") != "denied":
        return False
    events = events_of(rt, trigger.application_id)
    if trigger not in events:
        return False
    transitions = [event for event in events if event.event_id == trigger.payload.get("source_transition_event_id")]
    if len(transitions) != 1:
        return False
    transition = transitions[0]
    if (
        transition.payload.get("to") != "denied"
        or transition.event_id >= trigger.event_id
        or transition.occurred_at != trigger.occurred_at
        or not transition.recorded_by
        or transition.recorded_by != trigger.recorded_by
    ):
        return False
    candidates = [
        event
        for event in events
        if event.event_type == "EV-10"
        and event.payload.get("decision") == "deny"
        and event.payload.get("state") == "denied"
        and event.recorded_by == transition.recorded_by
        and event.event_id < transition.event_id
        and event.occurred_at <= transition.occurred_at
        and transition.payload.get("reason") == f"credit decision {event.payload.get('decision_id')}: deny"
    ]
    if len(candidates) != 1:
        return False
    decision = candidates[0]
    decision_id = decision.payload.get("decision_id")
    if not isinstance(decision_id, str) or not decision_id:
        return False
    row = rt.conn.execute(
        "SELECT application_id, created_by FROM credit_decision WHERE id=?", (decision_id,)
    ).fetchone()
    if row is None or row["application_id"] != trigger.application_id or row["created_by"] != decision.recorded_by:
        return False
    facts = {
        name: rt.store.get("credit_decision", decision_id, name) for name in ("decision", "decided_at", "decided_by")
    }
    return bool(
        all(facts.values())
        and facts["decision"].value == "deny"
        and facts["decided_at"].value == decision.occurred_at
        and facts["decided_by"].value == [decision.recorded_by]
        and all(fact.collected_by == decision.recorded_by for fact in facts.values())
    )


def _arithmetic(rt: Runtime, rule: DeadlineRule, trigger: Event) -> Computed | None:
    if rule.method == "condition":
        return Computed(None, rule.title)
    start = event_day(trigger)
    count = _count(rt, rule, start)
    if rule.spec_id == "DL-01":
        count = _trid_loan_estimate_count(rt, start)
        if count is None:
            return None
    if rule.spec_id in {"DL-09", "DL-16 not closed", "DL-22", "DL-23"}:
        count = checked_trid_clock(rt, rule.spec_id, start, count)
        if count is None:
            return Computed(None, "Dated deadline clock needs review")
    if rule.spec_id in {"DL-05", "DL-07a"}:
        source_day = start
        if rule.spec_id == "DL-07a" and trigger.event_type == "tolerance_cure_occurrence":
            closing = next(
                (
                    event
                    for event in events_of(rt, trigger.application_id, "EV-16")
                    if event.event_id == trigger.payload.get("consummation_event_id")
                ),
                None,
            )
            if closing is None:
                return None
            source_day = event_day(closing)
        count = checked_trid_clock(rt, rule.spec_id, source_day, count)
        if count is None:
            return Computed(None, TRID_CLOCK_REVIEW)
    if rule.calendar == REG_B:
        direction = WAITING if rule.method == NOT_BEFORE else DEADLINE
        calendar = dated_reg_b_calendar(
            rt, start, notice=rule.spec_id == "DL-13", application_id=trigger.application_id
        )
        if calendar is None:
            return None
        return Computed(
            reg_b_business_days(start, count, direction, rt.calendars)
            if calendar == REG_B
            else add_days(start, count, calendar, rt.calendars)
        )
    due = add_days(start, count, rule.calendar, rt.calendars)
    if rule.spec_id == "DL-16 not closed":
        note = (
            "Creditor denial determination"
            if creditor_nonconsummation_proved(rt, trigger)
            else ("Native projection; creditor determination needs review")
        )
        return Computed(due, note)
    return Computed(due)


def compute(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """Compute the due date of a rule for a trigger event, by function or by day count."""
    function = FUNCTIONS.get(rule.spec_id)
    if function is not None:
        return function(rt, application_id, rule, trigger)
    if rule.method == "function":
        raise FactError(f"No function is registered for the deadline rule {rule.spec_id}.")
    return _arithmetic(rt, rule, trigger)


def _row_of(row: sqlite3.Row) -> Deadline:
    return Deadline(
        deadline_id=row["deadline_id"],
        application_id=row["application_id"],
        deadline_rule_id=row["deadline_rule_id"],
        trigger_event_id=row["trigger_event_id"],
        subject_id=row["subject_id"],
        due_at=date.fromisoformat(row["due_at"]) if row["due_at"] else None,
        status=row["status"],
        satisfied_by_event_id=row["satisfied_by_event_id"],
        cls=row["class"],
        note=row["note"],
        created_at=row["created_at"],
    )


def deadlines_of(rt: Runtime, application_id: str, status: str | None = None) -> list[Deadline]:
    """Return the deadline rows of an application, in creation order. Filter by status when given."""
    sql = "SELECT * FROM deadline WHERE application_id = ?"
    args: list[object] = [application_id]
    if status is not None:
        sql += " AND status = ?"
        args.append(status)
    return [_row_of(r) for r in rt.conn.execute(sql + " ORDER BY deadline_id", args).fetchall()]


def _score_rows(rt: Runtime, application_id: str) -> dict[tuple[int, str], Deadline]:
    rows = rt.conn.execute(
        "SELECT * FROM deadline WHERE application_id = ? AND deadline_rule_id IN (?, ?) AND class = 'M'",
        (application_id, *SCORE_RULES.values()),
    )
    return {(r["trigger_event_id"], r["deadline_rule_id"]): _row_of(r) for r in rows}


def _fca_decision_applies(rt: Runtime, application_id: str, trigger: Event | None = None) -> bool:
    from los.rules.fca_rights_scope import decision_scope

    requests = trigger.payload.get("affected_request_ids") if trigger is not None else None
    if not isinstance(requests, list) or not requests:
        requests = [
            row["id"]
            for row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,))
        ]
    return not requests or any(decision_scope(rt, application_id, request).state != "excluded" for request in requests)


def _receipt_communication(rt: Runtime, application_id: str, event: Event) -> sqlite3.Row | None:
    identifier = event.payload.get("communication_id")
    if not isinstance(identifier, str):
        return None
    return rt.conn.execute(
        "SELECT recipient_party_id, is_copy FROM communication WHERE application_id = ?"
        " AND communication_id = ? AND template_id = 'N-01'",
        (application_id, identifier),
    ).fetchone()


def score_condition(rt: Runtime, application_id: str, rule_id: str) -> tuple[str, str]:
    """Read the same current DL-30 duties as the deadline projection."""
    from los.deadlines.score_closure import score_task_ended
    from los.deadlines.score_duties import current_assessment

    state = lifecycle(rt, application_id)
    if state.terminal == "withdrawn":
        return "not_applicable", "the applicant withdrew and no grant proceeds"
    unresolved, kinds, active = current_assessment(rt, application_id)
    if unresolved:
        if state.terminal == "denied":
            requests = rt.conn.execute(
                "SELECT id FROM credit_request WHERE application_id = ?", (application_id,)
            ).fetchall()
            if requests and all(score_task_ended(rt, application_id, row["id"], state) for row in requests):
                return "not_applicable", "the required FCRA adverse action notice is on file for each consumer"
        return "not_determined", "AR-18 or the consumers for the notice are not determined"
    if not kinds or (rule_id == "DL-30 score" and "N-13" not in kinds):
        return "not_applicable", "AR-18 does not require this notice"
    duties = [d for d in active if rule_id == "DL-30" or d.notice_id == "N-13"]
    if not duties:
        return "open", "current AR-18 duties have not been registered"
    stored = _score_rows(rt, application_id)
    rows = [stored.get((d.trigger.event_id, SCORE_RULES[d.notice_id])) for d in duties]
    if all(row is not None and row.status == "not_applicable" for row in rows):
        return "not_applicable", "the applicable AR-18 duties ended without closing"
    if all(row is not None and row.status in ("met", "not_applicable") for row in rows):
        return "met", "the matching send is on file for each current AR-18 duty"
    return "open", "one or more current AR-18 duties do not have a matching timely send"


def _sync_score_duties(rt: Runtime, application_id: str, rules: list[DeadlineRule], now: str, state: Lifecycle) -> None:
    from los.deadlines.score_closure import score_end_evidence
    from los.deadlines.score_delivery import matching_stop
    from los.deadlines.score_duties import active_duties, registered_duties

    registered = registered_duties(rt, application_id)
    active = {d.trigger.event_id: d for d in active_duties(rt, application_id)}
    stored = _score_rows(rt, application_id)
    known_ids = {d.trigger.event_id for d in registered}
    legacy = [row for (event_id, _rule_id), row in stored.items() if event_id not in known_ids]
    closed = _consummation(rt, application_id)
    names = {r.spec_id: r.title for r in rules}
    reused: set[int] = set()
    for event_id, duty in active.items():
        rule_id = SCORE_RULES[duty.notice_id]
        if rule_id not in names:
            continue
        stop = matching_stop(rt, application_id, duty, registered)
        if stop and state.terminal_event and event_order(stop) >= event_order(state.terminal_event):
            stop = None  # A send after denial or withdrawal is not evidence of a grant.
        ended = score_end_evidence(rt, application_id, duty.request_id, duty.party_id, state) if not stop else None
        status = "met" if stop else "not_applicable" if ended else "missed" if closed else "open"
        stop_id = stop.event_id if stop else None
        note = f"{names[rule_id]}. Consumer {duty.party_id}. See the trigger event for the duty occurrence."
        if ended:
            proof = "withdrawal" if state.terminal == "withdrawn" else "FCRA adverse action notice"
            note += f" The duty ended with the {proof} recorded as event {ended.event_id}."
        existing = stored.get((event_id, rule_id))
        if existing is not None:
            if existing.status != "missed" and (existing.status, existing.satisfied_by_event_id, existing.note) != (
                status,
                stop_id,
                note,
            ):
                rt.conn.execute(
                    "UPDATE deadline SET status = ?, satisfied_by_event_id = ?, note = ? WHERE deadline_id = ?",
                    (status, stop_id, note, existing.deadline_id),
                )
            continue
        reusable = [row for row in legacy if row.deadline_rule_id == rule_id]
        if (
            len(registered) == 1
            and len(reusable) == 1
            and stop_id is not None
            and reusable[0].status != "missed"
            and reusable[0].satisfied_by_event_id in (None, stop_id)
        ):
            old = reusable[0]
            reused.add(old.deadline_id)
            rt.conn.execute(
                "UPDATE deadline SET trigger_event_id = ?, subject_id = ?, status = ?, "
                "satisfied_by_event_id = ?, note = ? WHERE deadline_id = ?",
                (event_id, duty.request_id, status, stop_id, note, old.deadline_id),
            )
            continue
        rt.conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, "
            "status, satisfied_by_event_id, class, note, created_at) VALUES (?, ?, ?, ?, NULL, ?, ?, 'M', ?, ?)",
            (application_id, rule_id, event_id, duty.request_id, status, stop_id, note, now),
        )
    for (event_id, _rule_id), row in stored.items():
        if event_id in active or row.deadline_id in reused:
            continue
        if event_id not in known_ids:
            prefix = "Superseded application-wide tracking."
            if not row.note.startswith(prefix):
                note = f"{prefix} Prior status: {row.status}. Review earlier evidence separately."
                rt.conn.execute(
                    "UPDATE deadline SET status = 'not_applicable', note = ? WHERE deadline_id = ?",
                    (note, row.deadline_id),
                )
        elif row.status == "open":
            rt.conn.execute("UPDATE deadline SET status = 'not_applicable' WHERE deadline_id = ?", (row.deadline_id,))


@implements("DL-01", "DL-02", "DL-05", "DL-07a", "DL-14b", "DL-R2")
def sync(rt: Runtime, application_id: str) -> None:
    """Bring deadline rows up to date and register new building-scoped flood occurrences.

    For each rule row and each trigger event: insert a row when the row applies and none exists (the date comes
    from the time of the trigger event, also for an old event); set an open row to `met` when a stop event
    follows (consummation ends a `not_before` row, see `stop_events`); set an open row to
    `not_applicable` when the row no longer applies; open it again when it applies again.

    The trigger `determinations_changed` is different. It says that the state of the application changed, not that
    a new duty started. Such a rule has one row for each subject. The latest event updates that row.
    """
    import los.deadlines.trid  # noqa: F401  (registers the TRID functions)
    from los.deadlines.escrow_statement import sync_escrow_statements
    from los.deadlines.flood_duties import OPENED as FLOOD_OPENED
    from los.deadlines.flood_duties import building_scopes, register_duties
    from los.deadlines.mla_disclosure_occurrence_private import sync_mla
    from los.deadlines.respa_counseling import sync_counseling
    from los.deadlines.respa_referral_projection import sync_referrals
    from los.deadlines.respa_x_projection import sync as sync_respa_x

    rules = _rules(rt)
    now = rt.clock.now().isoformat()
    file_lifecycle = lifecycle(rt, application_id)
    with transaction(rt.conn):
        register_duties(rt, application_id)
        sync_mla(rt, application_id, now)
        scoped_flood = bool(building_scopes(rt, application_id) or events_of(rt, application_id, FLOOD_OPENED))
        _retire_replaced_triggers(rt, application_id)
        for rule in rules:
            if rule.spec_id == "DL-40":
                sync_escrow_statements(rt, application_id, now)
                continue
            if rule.spec_id == "DL-41":
                continue
            if rule.spec_id == "DL-35":
                sync_counseling(rt, application_id, now)
                continue
            if rule.spec_id == "DL-39":
                sync_referrals(rt, application_id, now)
                continue
            if rule.spec_id in ("DL-36", "DL-37", "DL-38"):
                if rule.spec_id == "DL-36":
                    sync_respa_x(rt, application_id, now)
                continue
            if rule.spec_id in SCORE_RULES.values() or (scoped_flood and rule.spec_id in ("DL-26", "DL-27", "DL-28")):
                continue
            triggers = events_of(rt, application_id, rule.trigger)
            if rule.spec_id == "DL-15":
                from los.deadlines.notice_clocks import hpml_later_trigger

                existing = rt.conn.execute(
                    "SELECT trigger_event_id FROM deadline WHERE application_id = ? AND deadline_rule_id = 'DL-15' "
                    "AND status != 'not_applicable' LIMIT 1",
                    (application_id,),
                ).fetchone()
                if existing is None:
                    triggers = [hpml_later_trigger(rt, application_id, trigger) or trigger for trigger in triggers]
                else:
                    saved = next(
                        (
                            event
                            for event in events_of(rt, application_id, "determinations_changed")
                            if event.event_id == existing[0]
                        ),
                        None,
                    )
                    if saved is not None:
                        triggers = [saved]
            if rule.spec_id == "DL-07a":
                from los.workflow.closing import TOLERANCE_OCCURRENCE

                # Complete computations have request-scoped children. Unknown or
                # legacy computations retain the historical review occurrence.
                triggers = [
                    event
                    for event in triggers
                    if not (
                        isinstance(event.payload.get("tolerance_results"), dict)
                        and event.payload["tolerance_results"]
                        and all(result is not None for result in event.payload["tolerance_results"].values())
                    )
                ]
                closes = {event.event_id: event for event in events_of(rt, application_id, "EV-16")}
                for child in events_of(rt, application_id, TOLERANCE_OCCURRENCE):
                    close = closes.get(child.payload.get("consummation_event_id"))
                    request = child.payload.get("credit_request_id")
                    results = close.payload.get("tolerance_results") if close else None
                    result = results.get(request) if isinstance(results, dict) else None
                    if (
                        close is not None
                        and close.event_id < child.event_id
                        and close.occurred_at == child.occurred_at
                        and isinstance(request, str)
                        and child.payload.get("subject_id") == request
                        and rt.conn.execute(
                            "SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?",
                            (request, application_id),
                        ).fetchone()
                        and isinstance(result, dict)
                        and result.get("refund") == child.payload.get("refund")
                    ):
                        try:
                            if Decimal(str(result["refund"])) > 0:
                                triggers.append(child)
                        except (InvalidOperation, ValueError, TypeError):
                            pass
            if rule.spec_id == "DL-19":
                # Original sends also record a named receipt. Only copies add a distinct clock here.
                triggers.extend(
                    event
                    for event in events_of(rt, application_id, "notice_received:N-01")
                    if (comm := _receipt_communication(rt, application_id, event)) is not None and comm["is_copy"]
                )
            if rule.trigger != STATE_TRIGGER:
                for trigger in triggers:
                    _sync_one(rt, application_id, rule, trigger, now, file_lifecycle=file_lifecycle)
                continue
            by_subject: dict[str, list[Event]] = {}
            for trigger in triggers:
                by_subject.setdefault(_subject_of(application_id, trigger), []).append(trigger)
            for found in by_subject.values():
                _sync_one(rt, application_id, rule, found[-1], now, first=found[0], file_lifecycle=file_lifecycle)
        _sync_score_duties(rt, application_id, rules, now, file_lifecycle)
        if scoped_flood:
            _sync_flood_duties(rt, application_id, now)


def _sync_flood_duties(rt: Runtime, application_id: str, now: str) -> None:
    """Project current typed flood occurrences without borrowing generic completion events."""
    from los.deadlines.conditions import flood_notice_due_date
    from los.deadlines.flood_duties import OPENED, RULES, active_duties, sibling_scope_unknown

    active = active_duties(rt, application_id)
    all_opened = {event.event_id for event in events_of(rt, application_id, OPENED)}
    existing_rows = rt.conn.execute(
        "SELECT * FROM deadline WHERE application_id = ? "
        "AND deadline_rule_id IN ('DL-26','DL-27','DL-28') AND class = 'M'",
        (application_id,),
    ).fetchall()
    current_ids = {d.trigger.event_id for d in active}
    for rule_id in RULES:
        duties = [d for d in active if d.rule_id == rule_id]
        old = [r for r in existing_rows if r["deadline_rule_id"] == rule_id and r["trigger_event_id"] not in all_opened]
        # An uncompleted application-wide placeholder can be assigned to the only provable occurrence.
        if (
            len(duties) == 1
            and len(old) == 1
            and old[0]["status"] == "open"
            and old[0]["satisfied_by_event_id"] is None
        ):
            duty = duties[0]
            if not any(r["trigger_event_id"] == duty.trigger.event_id for r in existing_rows):
                rt.conn.execute(
                    "UPDATE deadline SET trigger_event_id = ?, subject_id = ? WHERE deadline_id = ?",
                    (duty.trigger.event_id, duty.request_id, old[0]["deadline_id"]),
                )
        if duties or (rule_id != "DL-26" and not sibling_scope_unknown(rt, application_id)):
            for obsolete in old:
                if obsolete["status"] == "open" and obsolete["satisfied_by_event_id"] is None:
                    rt.conn.execute(
                        "UPDATE deadline SET status = 'not_applicable' WHERE deadline_id = ? AND trigger_event_id = ?",
                        (obsolete["deadline_id"], obsolete["trigger_event_id"]),
                    )
        for duty in duties:
            row = rt.conn.execute(
                "SELECT * FROM deadline WHERE application_id = ? AND deadline_rule_id = ? "
                "AND trigger_event_id = ? AND class = 'M'",
                (application_id, rule_id, duty.trigger.event_id),
            ).fetchone()
            if row is None:
                rt.conn.execute(
                    "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, "
                    "due_at, status, satisfied_by_event_id, class, note, created_at) "
                    "VALUES (?, ?, ?, ?, NULL, 'open', NULL, 'M', ?, ?)",
                    (
                        application_id,
                        rule_id,
                        duty.trigger.event_id,
                        duty.request_id,
                        "Building-scoped flood duty.",
                        now,
                    ),
                )
                row = rt.conn.execute(
                    "SELECT * FROM deadline WHERE application_id = ? AND deadline_rule_id = ? "
                    "AND trigger_event_id = ? AND class = 'M'",
                    (application_id, rule_id, duty.trigger.event_id),
                ).fetchone()
            if row["status"] == "met" or (row["status"] == "missed" and row["satisfied_by_event_id"] is not None):
                continue
            due = parse_day(row["due_at"])
            if rule_id == "DL-27" and row["status"] == "open":
                due = flood_notice_due_date(rt, application_id)
            if rule_id == "DL-26":
                stops = [
                    e
                    for e in events_of(rt, application_id, "flood_determination_completed")
                    if e.payload.get("deadline_id") == row["deadline_id"]
                    and e.payload.get("trigger_event_id") == duty.trigger.event_id
                    and e.payload.get("deadline_rule_id") == rule_id
                    and e.payload.get("subject_id") == duty.request_id
                    and event_order(e) > event_order(duty.trigger)
                ]
                stop_id = min(stops, key=event_order).event_id if stops else None
            else:
                from los.deadlines.flood_sibling_evidence import assess

                evidence = assess(
                    rt,
                    application_id,
                    duty.request_id,
                    duty.building_id,
                    rule_id,
                    epoch_id=duty.epoch_id,
                    trigger_event_id=duty.trigger.event_id,
                )
                stop_id = evidence.evidence_event_id if evidence.state == "met" else None
            stop_event = (
                next((e for e in events_of(rt, application_id) if e.event_id == stop_id), None) if stop_id else None
            )
            late = bool(stop_event and due and event_day(stop_event) > due)
            status = "missed" if row["status"] == "missed" or late else "met" if stop_id else "open"
            due_text = due.isoformat() if due else None
            if row["status"] != status or row["satisfied_by_event_id"] != stop_id or row["due_at"] != due_text:
                rt.conn.execute(
                    "UPDATE deadline SET status = ?, satisfied_by_event_id = ?, due_at = ? WHERE deadline_id = ?",
                    (status, stop_id, due_text, row["deadline_id"]),
                )
    for row in existing_rows:
        if (
            row["trigger_event_id"] in all_opened
            and row["trigger_event_id"] not in current_ids
            and row["status"] == "open"
        ):
            rt.conn.execute(
                "UPDATE deadline SET status = 'not_applicable' WHERE deadline_id = ?", (row["deadline_id"],)
            )


def _subject_of(application_id: str, trigger: Event) -> str:
    return str(trigger.payload.get("subject_id") or application_id)


def _retire_replaced_triggers(rt: Runtime, application_id: str | None = None) -> None:
    """Keep old rows for audit, but stop presenting a send or a decision as the current clock."""
    sql = (
        "UPDATE deadline SET status = 'not_applicable', note = note || ' Earlier trigger replaced.'"
        " WHERE status <> 'not_applicable' AND deadline_rule_id IN ('DL-23', 'DL-31')"
        " AND EXISTS (SELECT 1 FROM event WHERE event_id = deadline.trigger_event_id AND ("
        " (deadline.deadline_rule_id = 'DL-23' AND event_type = 'evaluator_list_provided') OR"
        " (deadline.deadline_rule_id = 'DL-31' AND event_type = 'EV-10')))"
    )
    if application_id is not None:
        rt.conn.execute(sql + " AND application_id = ?", (application_id,))
    else:
        rt.conn.execute(sql)


def event_order(event: Event) -> tuple[datetime, int]:
    """Order by when an act happened. Use record order to break a tie."""
    return event.occurred_at, event.event_id


def stop_events(rt: Runtime, application_id: str, rule: DeadlineRule, *, as_of: datetime | None = None) -> list[Event]:
    """Return the events that can satisfy the rule, in occurrence order.

    A `not_before` row ends at consummation. DL-14a ends at consummation when each copy went out by that day.
    The rules of `ALL_COPIES_RULES` end with the delivery that completes the set of copies.
    """
    if rule.method == NOT_BEFORE:
        return sorted(events_of(rt, application_id, CONSUMMATION), key=event_order)
    if rule.spec_id in ALL_COPIES_RULES:
        from los.deadlines.valuation_evidence import completion_proof

        proof = completion_proof(rt, application_id, rule.spec_id)
        if proof is None:
            return []
        return [
            max(
                proof.copies,
                key=lambda e: (
                    copy_receipt_day(rt, e, hpml=rule.spec_id == "DL-16 not closed") or event_day(e),
                    event_order(e),
                ),
            )
        ]
    if rule.spec_id == WAIVER_OF_TIMING:
        closed = _consummation(rt, application_id)
        last = _last_copy(rt, application_id)
        return [closed] if closed and last and event_day(last) <= event_day(closed) else []
    if rule.spec_id in SCORE_RULES.values():
        return []  # A DL-30 send can be matched only to a particular duty occurrence.
    if rule.spec_id == "DL-29":
        from los.deadlines.flood_escrow_evidence import completed_escrow_delivery

        completed = completed_escrow_delivery(rt, application_id)
        return [completed] if completed else []
    stops = [event for event_type in rule.stops_on.split() for event in events_of(rt, application_id, event_type)]
    if rule.spec_id == "DL-25":
        from los.deadlines.rdd_rights import policy, written_send

        stops = [
            e
            for e in stops
            if e.payload.get("method") != "oral"
            and (
                policy(rt, event_day(e)) == "historical"
                or (policy(rt, event_day(e)) == "active" and written_send(rt, application_id, e))
            )
        ]
    if rule.spec_id == "DL-16":
        stops = [e for e in stops if copy_receipt_day(rt, e) is not None]
    if rule.spec_id in ("DL-09", "DL-08", "DL-08 regime b", "DL-12", "DL-18"):
        stops = [e for e in stops if e.event_type != "EV-11" or not e.payload.get("received_at")]
    if rule.spec_id == "DL-09":
        from los.deadlines.notice_clocks import incomplete_notice_proved

        stops = [
            e
            for e in stops
            if e.event_type not in ("notice_sent:N-02", "notice_of_incompleteness_sent")
            or incomplete_notice_proved(rt, application_id, e)[0]
        ]
    if rule.spec_id == "DL-10":
        stops = [
            e
            for e in stops
            if e.event_type == "counteroffer_accepted"
            or (e.payload.get("decision") == "deny" and not e.payload.get("received_at"))
        ]
    if (
        rule.spec_id in PRIOR_TO_EXTENSION
        and rt.conn.execute(
            "SELECT 1 FROM event WHERE application_id = ? AND event_type = 'committee_decision_made' LIMIT 1",
            (application_id,),
        ).fetchone()
    ):
        from los.deadlines.reversal_evidence import prior_reuse

        epoch = lifecycle(rt, application_id).epoch
        if epoch is not None:
            stops = [
                event
                for event in stops
                if event_order(event) >= event_order(epoch)
                or prior_reuse(
                    rt, application_id, rule.spec_id, event, reversal_event=epoch, subject_id=application_id
                ).allowed
            ]
    stops = sorted(stops, key=event_order)
    if rule.spec_id == "DL-17":
        from los.deadlines.escrow_evidence import complete_accounts

        return complete_accounts(rt, application_id, stops, as_of=as_of)
    return stops


def _consummation(rt: Runtime, application_id: str) -> Event | None:
    return min(events_of(rt, application_id, CONSUMMATION), key=event_order, default=None)


def copy_receipt_day(rt: Runtime, event: Event, *, hpml: bool = True) -> date | None:
    """Receipt proven by evidence, in-person delivery, or the mail presumption."""
    sent = event_day(event)
    payload = event.payload
    if payload.get("method") == "electronic":
        from los.deadlines.valuation_evidence import electronic_copy_evidence
        from los.errors import ControlError

        try:
            ids = electronic_copy_evidence(
                rt,
                event.application_id,
                payload["recipient_party_id"],
                payload["valuation_id"],
                payload["version_event_id"],
                event.occurred_at,
            )
            if "electronic_evidence_ids" in payload and payload["electronic_evidence_ids"] != ids:
                return None
        except (ControlError, KeyError, TypeError, ValueError):
            return None
    actual = parse_day(payload.get("received_at")) if str(payload.get("receipt_evidence") or "").strip() else None
    if actual is not None and actual < sent:
        actual = None
    if payload.get("method") == "us_mail":
        calendar = BD_G if hpml else dated_reg_b_calendar(rt, sent, notice=False, application_id=event.application_id)
        if calendar is None:
            return actual
        presumed = (
            reg_b_business_days(sent, 3, WAITING, rt.calendars)
            if calendar == REG_B
            else add_days(sent, 3, calendar, rt.calendars)
        )
        return min(actual, presumed) if actual else presumed
    if payload.get("method") == "in_person":
        return actual or sent
    return actual


def _last_copy(rt: Runtime, application_id: str, *, receipt: bool = False) -> Event | None:
    """The delivery that completes the copies of all completed valuations, or `None` while one copy is missing.

    With no completed valuation on file, nothing proves that the copies went out: the answer is `None`.
    """
    versions = events_of(rt, application_id, VALUATION_COMPLETED)
    wanted = {e.payload.get("valuation_id") for e in versions}
    if receipt:
        wanted = {e.event_id for e in versions}
    firsts: dict[object, Event] = {}
    for event in sorted(events_of(rt, application_id, COPY_DELIVERED), key=event_order):
        if not receipt or copy_receipt_day(rt, event) is not None:
            key = event.payload.get("valuation_id")
            if receipt:
                same = [v for v in versions if v.payload.get("valuation_id") == key]
                key = event.payload.get("version_event_id") or (same[0].event_id if len(same) == 1 else None)
                if not any(v.event_id == key and event_order(v) <= event_order(event) for v in same):
                    continue
            if key not in firsts or (receipt and copy_receipt_day(rt, event) < copy_receipt_day(rt, firsts[key])):
                firsts[key] = event
    if not wanted or not wanted <= firsts.keys():
        return None
    return max(
        (firsts[v] for v in wanted),
        key=lambda e: (copy_receipt_day(rt, e), event_order(e)) if receipt else (event_day(e), event_order(e)),
    )


def _bound_completion(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Event | None:
    """An attested act closes only the legal occurrence it explicitly names."""
    row = rt.conn.execute(
        "SELECT deadline_id, subject_id FROM deadline WHERE application_id = ? AND deadline_rule_id = ?"
        " AND trigger_event_id = ? AND class = 'M'",
        (application_id, rule.spec_id, trigger.event_id),
    ).fetchone()
    if row is None:
        return None
    for event in sorted(events_of(rt, application_id, COMPLETION_EVENTS[rule.spec_id]), key=event_order):
        payload = event.payload
        if (
            event.event_id > trigger.event_id
            and payload.get("deadline_id") == row["deadline_id"]
            and payload.get("deadline_rule_id") == rule.spec_id
            and payload.get("trigger_event_id") == trigger.event_id
            and payload.get("subject_id") == row["subject_id"]
            and (rule.spec_id in VALUATION_COMPLETIONS or event.occurred_at >= trigger.occurred_at)
        ):
            if rule.spec_id in VALUATION_COMPLETIONS:
                from los.deadlines.valuation_evidence import completion_proof

                copy_ids = payload.get("copy_event_ids")
                if not isinstance(copy_ids, list) or any(type(item) is not int for item in copy_ids):
                    continue
                proof = completion_proof(
                    rt,
                    application_id,
                    rule.spec_id,
                    version_id=trigger.event_id if rule.spec_id == "DL-16" else None,
                    copy_event_ids=tuple(copy_ids),
                    electronic_consent=bool(payload.get("electronic_consent_evidence")),
                )
                if proof is None or proof.completed_on != event_day(event):
                    continue
            return event
    return None


def _stop_event(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Event | None:
    if rule.spec_id in COMPLETION_EVENTS:
        proven = _bound_completion(rt, application_id, rule, trigger)
        if proven is not None or rule.spec_id not in VALUATION_COMPLETIONS:
            return proven
    # These ends are facts about the whole file. The order against the trigger does not matter.
    if rule.spec_id == "DL-18":
        from los.deadlines.fca_notice_evidence import decision_notice_recipients, written_notice_sends

        decision_id = trigger.payload.get("decision_id")
        if not isinstance(decision_id, str):
            return None
        required = decision_notice_recipients(rt, application_id, trigger)
        sends = written_notice_sends(rt, application_id, decision_id)
        return (
            max((sends[party] for party in required), key=event_order)
            if required and set(required) <= sends.keys()
            else None
        )
    if rule.spec_id == "DL-10":
        from los.deadlines.notice_clocks import combined_counteroffer_notice

        combined = combined_counteroffer_notice(rt, application_id, trigger)
        if combined is not None:
            return combined
    whole_file = rule.method == NOT_BEFORE or rule.spec_id in (*ALL_COPIES_RULES, WAIVER_OF_TIMING)
    for event in stop_events(rt, application_id, rule):
        if whole_file:
            return event
        if rule.spec_id == "DL-19":
            receipt = parse_day(trigger.payload.get("received_at"))
            communication_id = trigger.payload.get("communication_id")
            if (
                receipt is not None
                and communication_id is not None
                and event.payload.get("communication_id") == communication_id
                and event_day(event) >= receipt
                and event.event_id > trigger.event_id
            ):
                return event
            continue
        if rule.spec_id in ("DL-14", "DL-16") and (
            event.payload.get("valuation_id") != trigger.payload.get("valuation_id")
        ):
            continue
        if rule.spec_id == "DL-16" and event.payload.get("version_event_id") not in (None, trigger.event_id):
            continue
        if (
            rule.spec_id == "DL-10"
            and event.event_type == "counteroffer_accepted"
            and (event.payload.get("decision_id") != trigger.payload.get("decision_id"))
        ):
            continue
        if (
            rule.spec_id == "DL-10"
            and event.event_type == "EV-11"
            and trigger.payload.get("decision_id")
            and event.payload.get("decision_id")
            and trigger.payload["decision_id"] != event.payload["decision_id"]
        ):
            continue
        if rule.trigger == STATE_TRIGGER or event_order(event) > event_order(trigger):
            return event
    return None


def _sync_one(
    rt: Runtime,
    application_id: str,
    rule: DeadlineRule,
    trigger: Event,
    now: str,
    *,
    first: Event | None = None,
    file_lifecycle: Lifecycle | None = None,
) -> None:
    """Bring one row up to date. `first` is the oldest trigger event of a state rule (see `sync`)."""
    holds = applies(rt, application_id, rule)
    if rule.spec_id == "DL-07a" and trigger.event_type == "tolerance_cure_occurrence":
        outcome = effective_outcome(rt.conn, "AR-04", trigger.payload["credit_request_id"])
        holds = outcome in (None, "indeterminate", "covered")
    if rule.spec_id in ALL_COPIES_RULES and "source_transition_event_id" in trigger.payload:
        rule_id = "AR-07" if rule.spec_id == "DL-14b" else "AR-05"
        detail = "appraisal_copies_required" if rule.spec_id == "DL-14b" else "appraisal_required"
        holds = any(
            (assessment := current(rt.conn, rule_id, subject)) is not None and assessment.details.get(detail) is True
            for subject in _subjects(rt, application_id)
        )
    if rule.spec_id == "DL-31" and trigger.event_type == "hmda_final_action_recorded":
        request_id = trigger.payload.get("credit_request_id")
        holds = isinstance(request_id, str) and effective_outcome(rt.conn, "AR-08", request_id) in (
            None,
            "indeterminate",
            "reportable",
        )
    if rule.spec_id in ("DL-18", "DL-19"):
        holds = holds and _fca_decision_applies(rt, application_id, trigger if rule.spec_id == "DL-18" else None)
    state_rule = rule.trigger == STATE_TRIGGER
    use_subject = state_rule or (rule.spec_id in PRIOR_TO_EXTENSION and file_lifecycle and file_lifecycle.epoch)
    column, value = (
        ("subject_id", _subject_of(application_id, trigger)) if use_subject else ("trigger_event_id", trigger.event_id)
    )
    existing = rt.conn.execute(
        "SELECT deadline_id, status, due_at, satisfied_by_event_id, trigger_event_id, note FROM deadline"
        " WHERE application_id = ? AND deadline_rule_id = ?"
        f" AND {column} = ? AND class = ? ORDER BY deadline_id DESC LIMIT 1",
        (application_id, rule.spec_id, value, rule.obligation_class),
    ).fetchone()
    stop = _stop_event(rt, application_id, rule, trigger)
    old_due = None
    epoch = file_lifecycle.epoch if file_lifecycle else None
    if (
        rule.spec_id in PRIOR_TO_EXTENSION
        and epoch
        and holds
        and existing is not None
        and existing["status"] in ("met", "missed")
        and existing["trigger_event_id"] != epoch.event_id
        and (stop is None or existing["satisfied_by_event_id"] != stop.event_id)
    ):
        old_due = parse_day(existing["due_at"])
        existing = None
        trigger = epoch
    # A withdrawal after the oldest trigger event ends the duty. A later run of the rules does not start it again.
    start = first or trigger
    withdrawal = (
        next((e for e in events_of(rt, application_id, "EV-12") if event_order(e) > event_order(start)), None)
        if rule.spec_id in WITHDRAWABLE and rule.spec_id not in CLOSING_ONLY
        else None
    )
    refresh = state_rule or rule.spec_id in _TRID_CLOCKS or rule.spec_id == "DL-31"
    can_invalidate = rule.spec_id in ("DL-04", "DL-09", "DL-10") or rule.spec_id in ALL_COPIES_RULES
    if rule.spec_id == "DL-25" and existing is not None and existing["status"] == "met":
        oral_completion = any(
            event.event_id == existing["satisfied_by_event_id"] and event.payload.get("method") == "oral"
            for event in events_of(rt, application_id, "notice_sent:N-05")
        )
        from los.deadlines.rdd_rights import policy, written_send

        recorded = next(
            (
                event
                for event in events_of(rt, application_id, "notice_sent:N-05")
                if event.event_id == existing["satisfied_by_event_id"]
            ),
            None,
        )
        invalid_current = (
            recorded is not None
            and policy(rt, event_day(recorded)) != "historical"
            and not written_send(rt, application_id, recorded)
        )
        can_invalidate = (oral_completion or invalid_current) and _consummation(rt, application_id) is None
    result = compute(rt, application_id, rule, trigger) if holds and (existing is None or refresh) else None
    due = old_due or (result.due_at if result is not None else parse_day(existing["due_at"]) if existing else None)
    source_review = result is not None and result.note in (TRID_CLOCK_REVIEW, "HMDA register dated clock needs review")
    if source_review and (rule.spec_id == "DL-31" or _consummation(rt, application_id) is None):
        can_invalidate = True
    if source_review and rule.spec_id == "DL-31":
        due = None
    withdrawn = closing_duty_ended(rt, application_id, rule.spec_id, state=file_lifecycle) or (
        withdrawal is not None
        and (stop is None or event_order(withdrawal) < event_order(stop))
        and (due is None or rule.method == NOT_BEFORE or event_day(withdrawal) <= due)
    )
    cutoff_missed = (
        result is not None and result.cutoff is not None and (stop is None or event_day(stop) >= result.cutoff)
    )
    dated = rule.spec_id in DATED_NOTICES or rule.spec_id in (*ALL_COPIES_RULES, "DL-14")
    stop_day = None
    if stop is not None:
        stop_day = event_day(stop)
        if rule.spec_id in ALL_COPIES_RULES and stop.event_type == COPY_DELIVERED:
            stop_day = copy_receipt_day(rt, stop, hpml=rule.spec_id == "DL-16 not closed") or stop_day
    late = dated and stop_day is not None and due is not None and stop_day > due
    # Consummation before the date of a waiting row. G-05 refuses it, so this shows an act that went around the gate.
    early = rule.method == NOT_BEFORE and stop is not None and due is not None and event_day(stop) < due
    closed = _consummation(rt, application_id)
    ended = (
        stop is None
        and closed is not None
        and (
            rule.spec_id in ENDS_AT_CONSUMMATION
            or (rule.spec_id == "DL-03" and due is not None and due < event_day(closed))
        )
    )
    list_short_wait = (
        rule.spec_id == "DL-03"
        and stop is not None
        and closed is not None
        and add_days(event_day(stop), 7, BD_P, rt.calendars) > event_day(closed)
    )
    missed = cutoff_missed or late or early or ended or list_short_wait
    satisfied = (
        stop.event_id if stop and not cutoff_missed and not early and not withdrawn and not source_review else None
    )
    if existing is not None:
        status = existing["status"]
        if (
            rule.spec_id in CLOSING_ONLY
            and status in ("met", "missed")
            and not (rule.spec_id == "DL-25" and can_invalidate)
        ):
            return  # The terminal act cannot erase an earlier completed or missed occurrence.
        new = status
        if (
            status in ("open", "not_applicable")
            or (status == "missed" and source_review and rule.spec_id == "DL-31")
            or (rule.spec_id == "DL-03" and status == "met" and list_short_wait)
            or (can_invalidate and status == "met")
            or (
                status == "missed"
                and rule.spec_id in (*DATED_NOTICES, *ALL_COPIES_RULES, "DL-14")
                and satisfied is not None
                and holds
            )
        ):
            if not holds or withdrawn or (refresh and result is None):
                new = "not_applicable"
            elif missed:
                new = "missed"
            else:
                new = "met" if satisfied is not None else "open"
        evidence = satisfied if new in ("met", "missed") else None
        if new != status or evidence != existing["satisfied_by_event_id"]:
            rt.conn.execute(
                "UPDATE deadline SET status = ?, satisfied_by_event_id = ? WHERE deadline_id = ?",
                (new, evidence, existing["deadline_id"]),
            )
        if (
            refresh
            and result is not None
            and (status in ("open", "not_applicable") or source_review and rule.spec_id == "DL-31")
        ):
            due_at = due.isoformat() if due else None
            if due_at != existing["due_at"] or result.note != existing["note"]:
                rt.conn.execute(
                    "UPDATE deadline SET due_at = ?, note = ? WHERE deadline_id = ?",
                    (due_at, result.note, existing["deadline_id"]),
                )
        return
    if result is None:
        return
    status = "not_applicable" if withdrawn else "missed" if missed else "met" if satisfied else "open"
    subject_id = _subject_of(application_id, trigger)
    if rule.spec_id == "DL-19" and (receipt_party := _receipt_communication(rt, application_id, trigger)) is not None:
        subject_id = receipt_party["recipient_party_id"]
    rt.conn.execute(
        "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
        " satisfied_by_event_id, class, note, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (
            application_id,
            rule.spec_id,
            trigger.event_id,
            subject_id,
            due.isoformat() if due else None,
            status,
            satisfied,
            rule.obligation_class,
            result.note,
            now,
        ),
    )


@on_event("*")
def _sync_on_event(rt: Runtime, event: Event) -> None:
    from los.deadlines.flood_duties import ASSESSED as FLOOD_ASSESSED
    from los.deadlines.flood_duties import OPENED as FLOOD_OPENED
    from los.deadlines.mla_disclosure_occurrence_private import OPENED as MLA_OPENED
    from los.deadlines.score_duties import ASSESSED, OPENED, register_duties

    if event.event_type in (ASSESSED, OPENED, FLOOD_OPENED, FLOOD_ASSESSED, MLA_OPENED):
        return  # Project once, after the registrar has recorded the full set.
    register_duties(rt, event.application_id)
    sync(rt, event.application_id)


def mark_missed(rt: Runtime, today: date) -> int:
    """Set open rows whose `due_at` is before `today` to `missed`. Return the count.

    A `not_before` row is the earliest date of an act, not a date that can pass unmet; this function never marks it.
    Only `sync` ends such a row, at consummation.
    """
    waiting = {r.spec_id for r in _rules(rt) if r.method == NOT_BEFORE}
    count = 0
    with transaction(rt.conn):
        _retire_replaced_triggers(rt)
        from los.deadlines.escrow_statement import sync_escrow_statements
        from los.deadlines.respa_counseling import sync_counseling
        from los.deadlines.respa_referral_projection import sync_referrals
        from los.deadlines.respa_x_projection import sync as sync_respa_x

        refreshers = {
            "DL-35": sync_counseling,
            "DL-39": sync_referrals,
            "DL-40": sync_escrow_statements,
        }
        candidates = rt.conn.execute(
            "SELECT DISTINCT application_id, deadline_rule_id FROM deadline "
            "WHERE status='open' AND (due_at < ? OR (deadline_rule_id='DL-40' AND due_at IS NULL)) "
            "AND deadline_rule_id IN ('DL-35', 'DL-36', 'DL-37', 'DL-38', 'DL-39', 'DL-40')",
            (today.isoformat(),),
        ).fetchall()
        for candidate in candidates:
            rule_id = candidate["deadline_rule_id"]
            if rule_id in {"DL-36", "DL-37", "DL-38"}:
                sync_respa_x(
                    rt, candidate["application_id"], rt.clock.now().isoformat(), recheck=True, rule_filter=rule_id
                )
            else:
                refreshers[rule_id](rt, candidate["application_id"], rt.clock.now().isoformat(), recheck=True)
        for row in rt.conn.execute(
            "SELECT deadline_id, deadline_rule_id FROM deadline WHERE status = 'open' AND due_at IS NOT NULL"
            " AND due_at < ?",
            (today.isoformat(),),
        ).fetchall():
            if row["deadline_rule_id"] in waiting:
                continue
            rt.conn.execute("UPDATE deadline SET status = 'missed' WHERE deadline_id = ?", (row["deadline_id"],))
            count += 1
    return count


@implements("DL-R2")
def earliest_consummation_date(rt: Runtime, application_id: str) -> date | None:
    """The latest `due_at` of the open or met `not_before` rows of the application (DL-R2)."""
    waiting = [r.spec_id for r in _rules(rt) if r.method == NOT_BEFORE]
    if not waiting:
        return None
    marks = ",".join("?" for _ in waiting)
    row = rt.conn.execute(
        f"SELECT MAX(due_at) AS latest FROM deadline WHERE application_id = ? AND status IN ('open', 'met')"
        f" AND class = 'M' AND due_at IS NOT NULL AND deadline_rule_id IN ({marks})",
        (application_id, *waiting),
    ).fetchone()
    return date.fromisoformat(row["latest"]) if row["latest"] else None


def parse_day(value: object) -> date | None:
    """Read a date or a date-time text (for example a payload `received_at`) as a day. Empty gives `None`."""
    if not value:
        return None
    moment = datetime.fromisoformat(str(value))
    if moment.tzinfo is not None:
        moment = moment.astimezone(ZoneInfo(INSTITUTION_ZONE))
    return moment.date()
