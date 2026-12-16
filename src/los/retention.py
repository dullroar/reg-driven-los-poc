"""Record retention (specification Part II section 9, requirements 082, RR-1, RR-2).

Each document and each communication has a list of retention classes. The disposal date is computed from the
classes and from the events of the application. It is never typed. The longest period wins. `None` means keep.

Keep (no date) when one of these is true: a legal hold is open, an investigation or enforcement notice is open,
a credit review is open, the institution still owns the loan (for the loan classes), or the event that starts a
period has not happened yet.

The proof of concept deletes nothing. `disposal_report` only lists the records that can be disposed of.

Event types that this module registers:

- `legal_hold_placed`, `legal_hold_released`: a legal hold on the records of an application.
- `investigation_opened`, `investigation_closed`: an investigation or an enforcement notice (12 CFR 1002.12(b)(4)).
- `retention_requested`: the applicant asks in writing for the reasons or for retention (12 CFR 1002.12(b)(5)).
- `loan_ownership_ended`: the loan is paid off or sold. The institution no longer owns it.
- `register_submitted`: the annual register went to the agency.
"""

from __future__ import annotations

import calendar
import csv
from dataclasses import dataclass
from datetime import date, timedelta

from los.calendars import CD, add_days
from los.deadlines.engine import event_day, parse_day
from los.deadlines.notice_clocks import NOTICE_DELIVERED, REVIEW_REQUEST_DAYS
from los.errors import FactError
from los.rules.base import RuleContext
from los.rules.determinations import effective_outcome
from los.rules.sources import DatabaseSource
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import REGISTERED_TYPES, Event, events_of, register_event_type
from los.workflow.states import status_of

PARAMETER = "retention_policy_years_after_payoff"
NOTICE_ACTION = NOTICE_DELIVERED
INCOMPLETE_NOTICE = "notice_of_incompleteness_sent"
CONSUMMATION = "EV-16"
LARGE_BUSINESS_REQUEST_MONTHS = 12
REVIEW_WINDOW_DAYS = REVIEW_REQUEST_DAYS
REVIEW_STATES = ("denied", "under_review")
OPEN_REVIEW_RULES = ("DL-20", "DL-21")
TRID_RULES = frozenset({"DL-01", "DL-02", "DL-04", "DL-05", "DL-06", "DL-07a", "DL-07b"})

ECOA_CLASS_OF_REGIME = {"regime_b": "ecoa_business", "regime_c": "ecoa_business_large"}
DEFAULT_ECOA = "ecoa_consumer"

# What a record type of the catalog or a named record holds. Each entry is a list of record types of the CSV.
# An application record also carries the ECOA class (marker `ecoa`), so a record is never without a period.
ECOA = "ecoa"
CLASSES_OF_TYPE: dict[str, list[str]] = {
    "application_form": [ECOA],
    "identity_document": [ECOA],
    "tax_return": [ECOA],
    "financial_statement": [ECOA],
    "credit_report": [ECOA],
    "title_evidence": [ECOA],
    "note": [ECOA],
    "notice": [ECOA],
    "other": [ECOA],
    "appraisal_report": [ECOA, "appraisal_exemption"],
    "flood_determination_form": [ECOA, "flood_form"],
    "flood_notice_receipt": [ECOA, "flood_notice_receipt"],
    "flood_seller_assurance": [ECOA, "flood_notice_receipt"],
    "loan_estimate": ["trid_evidence"],
    "closing_disclosure": ["closing_disclosure", "trid_evidence"],
    "reg_z_disclosure": ["reg_z_other"],
    "hmda_register": ["hmda_register"],
    "credit_review_file": ["credit_review_file"],
    "appraisal_exemption": ["appraisal_exemption"],
    "origination_snapshot": ["origination_snapshot"],
}
NOTICE_ECOA = "ecoa_notice"

for _name, _definition in (
    ("legal_hold_placed", "A legal hold on the records of the application started"),
    ("legal_hold_released", "The legal hold on the records of the application ended"),
    ("investigation_opened", "An investigation or enforcement notice that covers the records started"),
    ("investigation_closed", "The final disposition of the investigation or enforcement notice"),
    ("retention_requested", "Applicant asked in writing for the reasons or for retention of the records"),
    ("loan_ownership_ended", "The loan was paid off or sold; the institution no longer owns it"),
    ("register_submitted", "The annual loan/application register was submitted"),
):
    if _name not in REGISTERED_TYPES:
        register_event_type(_name, _definition)


@dataclass(frozen=True)
class Rule:
    """One row of `retention_rules.csv`."""

    record_type: str
    period_value: str
    unit: str
    runs_from: str
    mark: str
    cite: str


@dataclass(frozen=True)
class Record:
    """A document or a communication, with its retention classes and its application."""

    record_id: str
    kind: str
    application_id: str | None
    classes: tuple[str, ...]
    legal_hold: bool = False


@dataclass(frozen=True)
class DisposalItem:
    """A record that can be disposed of."""

    record_id: str
    kind: str
    application_id: str | None
    disposal_date: date
    classes: tuple[str, ...]


def load_rules(rt: Runtime) -> dict[str, Rule]:
    """Read `retention_rules.csv`: `{record_type: Rule}`."""
    with (rt.reference_dir / "retention_rules.csv").open(newline="", encoding="utf-8") as handle:
        return {
            row["record_type"]: Rule(
                row["record_type"],
                row["period_value"],
                row["period_unit"],
                row["runs_from"],
                row["mark"],
                row["cite"],
            )
            for row in csv.DictReader(handle)
        }


def add_months(start: date, months: int) -> date:
    """Move `months` calendar months forward. A day that the target month lacks becomes its last day."""
    index = start.year * 12 + (start.month - 1) + months
    year, month = divmod(index, 12)
    return date(year, month + 1, min(start.day, calendar.monthrange(year, month + 1)[1]))


def _ecoa_class(rt: Runtime, application_id: str | None, context: dict) -> str:
    """The ECOA class of an application by the Regulation B regime (AR-06). Unknown gives the consumer class."""
    regime = context.get("regime")
    if regime is None and application_id is not None:
        regime = effective_outcome(rt.conn, "AR-06", application_id)
    return ECOA_CLASS_OF_REGIME.get(regime or "", DEFAULT_ECOA)


@implements("RR-1", "082")
def retention_class_for(rt: Runtime, key: str, context: dict | None = None) -> list[str]:
    """The retention classes of a record. `key` is a document type or a notice ID.

    `context` may hold `application_id` and `regime` (the AR-06 outcome). Without `regime`, AR-06 is read for the
    application. A notice of action on consumer credit is `ecoa_consumer`; on business credit, `ecoa_business`.
    """
    context = context or {}
    application_id = context.get("application_id")
    rules = load_rules(rt)
    from los.notices.send import load_notices

    notice = load_notices(rt).get(key)
    if notice is not None:
        names = [NOTICE_ECOA if notice["retention_class"] in ("", NOTICE_ECOA) else notice["retention_class"]]
    elif key in CLASSES_OF_TYPE:
        names = list(CLASSES_OF_TYPE[key])
    elif key in rules:
        names = [key]
    else:
        raise FactError(f"The retention class of '{key}' is not known.")
    classes: list[str] = []
    for name in names:
        resolved = _ecoa_class(rt, application_id, context) if name in (ECOA, NOTICE_ECOA) else name
        if resolved not in rules:
            raise FactError(f"The retention class '{resolved}' is not in retention_rules.csv.")
        if resolved not in classes:
            classes.append(resolved)
    return classes


def _last_of(events: list[Event]) -> Event | None:
    return events[-1] if events else None


def _is_open(rt: Runtime, application_id: str, opened: str, closed: str) -> bool:
    """True when the newest event of the pair is the opening one."""
    both = sorted(
        events_of(rt, application_id, opened) + events_of(rt, application_id, closed),
        key=lambda e: (e.occurred_at, e.event_id),
    )
    return bool(both) and both[-1].event_type == opened


def _action_notification_day(rt: Runtime, application_id: str) -> date | None:
    action = _last_of(events_of(rt, application_id, NOTICE_ACTION))
    return None if action is None else parse_day(action.payload.get("received_at")) or event_day(action)


def _notification_day(rt: Runtime, application_id: str) -> date | None:
    """Date of notification of action or of incompleteness: the latest of the two."""
    action = _action_notification_day(rt, application_id)
    incomplete = _last_of(events_of(rt, application_id, INCOMPLETE_NOTICE))
    days = [day for day in (action, event_day(incomplete) if incomplete else None) if day is not None]
    return max(days, default=None)


def _event_day_of(rt: Runtime, application_id: str, event_type: str) -> date | None:
    last = _last_of(events_of(rt, application_id, event_type))
    return None if last is None else event_day(last)


def _due_or_required_day(rt: Runtime, application_id: str) -> date | None:
    rows = rt.conn.execute(
        "SELECT deadline_rule_id, due_at FROM deadline WHERE application_id = ? AND class = 'M'"
        " AND due_at IS NOT NULL AND status <> 'not_applicable'",
        (application_id,),
    ).fetchall()
    days = [date.fromisoformat(r["due_at"]) for r in rows if r["deadline_rule_id"].split(" ")[0] in TRID_RULES]
    return max(days) if days else None


def _has_loan(rt: Runtime, application_id: str) -> bool:
    return bool(events_of(rt, application_id, CONSUMMATION))


def _years(rt: Runtime, rule: Rule, as_of: date) -> int:
    value = rule.period_value
    if value.isdigit():
        return int(value)
    found = rt.params.get(value, as_of)
    if found is None:
        raise FactError(f"The parameter '{value}' has no value.")
    return int(found[0])


def _independent_anchor_proof(conn, ctx: RuleContext, rule: Rule) -> bool:
    """Prove the narrow expired-snapshot case without treating it as an active table."""
    from los.suite_data import verified_expired_retention_anchor_snapshot

    if not verified_expired_retention_anchor_snapshot(conn, ctx.as_of):
        return False
    required = {
        "lender.d21.class_retention": "select schedule by record class and actual trigger",
        "lender.d21.holds_and_loan_life": "preserve legal holds and loan-life triggers",
        "lender.d21.longest_legal_floor": "preserve longest applicable minimum",
        "lender.d21.missing_trigger_review": "Escalate a missing trigger or unsupported period and retain the record.",
    }
    for key, expected in required.items():
        selected = ctx.setting(key, unit="none", selector="event_date", value_type="text")
        if selected is None or selected.value != expected or selected.bundle_id != ctx.matched_release():
            return False
    return rule.period_value == "retention_policy_years_after_payoff"


def _class_date(rt: Runtime, rule: Rule, application_id: str) -> tuple[bool, date | None]:
    """Return `(applies, date)` for one class. `date` is `None` when the record must stay."""
    unit = rule.unit
    governed = {
        "credit_review_file": ("final_disposition", "years", "committee_decision_made"),
        "appraisal_exemption": ("payoff", "life_of_loan_plus_years", "loan_ownership_ended"),
        "origination_snapshot": ("payoff", "life_of_loan_plus_years", "loan_ownership_ended"),
    }
    independent_anchor = False
    if rule.record_type in governed:
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        if ctx.binding_status() != "legacy":
            selected = ctx.setting(
                "policy.native.retention_class_anchors", unit="none", selector="recorded_date", value_type="table"
            )
            expected_anchor, expected_unit, event_name = governed[rule.record_type]
            if ctx.binding_status() != "matched" or rule.runs_from != expected_anchor or rule.unit != expected_unit:
                return True, None
            if selected is None:
                independent_anchor = _independent_anchor_proof(rt.conn, ctx, rule)
                if not independent_anchor:
                    return True, None
            else:
                try:
                    matches = [item for item in selected.value if item["record_type"] == rule.record_type]
                    if (
                        len(matches) != 1
                        or matches[0]["native_runs_from"] != rule.runs_from
                        or matches[0]["period_parameter"] != rule.period_value
                        or matches[0]["runtime_anchor"] != event_name
                    ):
                        return True, None
                except (AttributeError, TypeError, KeyError):
                    return True, None
    if rule.record_type == "credit_review_file" and (rule.runs_from != "final_disposition" or unit != "years"):
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        if ctx.binding_status() != "legacy":
            return True, None
    if unit in ("while_owned", "life_of_loan_plus_years"):
        if not _has_loan(rt, application_id):
            return False, None  # No loan was made: the class does not apply.
        # A backdated payoff recorded later cannot release a record at an earlier review time.
        observed = [
            event
            for event in events_of(rt, application_id, "loan_ownership_ended")
            if event.recorded_at <= rt.clock.now()
        ]
        latest = _last_of(observed)
        ended = event_day(latest) if latest is not None else None
        if ended is None:
            return True, None
        if independent_anchor:
            dated = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), ended)
            years = dated.setting(
                "policy.native.retention_policy_years_after_payoff",
                unit="year",
                selector="effective_date",
                value_type="integer",
            )
            try:
                native_years = _years(rt, rule, ended)
            except (FactError, TypeError, ValueError, OverflowError):
                return True, None
            if (
                years is None
                or type(years.value) is not int
                or not 0 < years.value <= date.max.year - ended.year
                or years.value != native_years
            ):
                return True, None
        # A future recorded end is a forecast, not evidence of an already ended loan.
        return True, ended if unit == "while_owned" else add_months(ended, 12 * _years(rt, rule, ended))
    if unit == "until_disposition":
        return False, None  # Handled as a hold.
    anchor: date | None
    committee_event = None
    if rule.runs_from == "notification":
        anchor = _notification_day(rt, application_id)
    elif rule.runs_from == "action_notification":
        anchor = _action_notification_day(rt, application_id)
    elif rule.runs_from == "consummation":
        anchor = _event_day_of(rt, application_id, CONSUMMATION)
    elif rule.runs_from == "later_of_consummation_or_due":
        found = [
            d for d in (_event_day_of(rt, application_id, CONSUMMATION), _due_or_required_day(rt, application_id)) if d
        ]
        anchor = max(found) if found else None
    elif rule.runs_from == "due_or_required":
        anchor = _due_or_required_day(rt, application_id)
    elif rule.runs_from == "submission":
        anchor = _event_day_of(rt, application_id, "register_submitted")
    elif rule.runs_from == "final_disposition":
        committee_event = _last_of(events_of(rt, application_id, "committee_decision_made"))
        anchor = event_day(committee_event) if committee_event is not None else None
    else:
        raise FactError(f"The retention rule '{rule.record_type}' runs from '{rule.runs_from}', which is not known.")
    if anchor is None:
        return True, None
    if rule.record_type == "credit_review_file" and rule.runs_from == "final_disposition" and unit == "years":
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), anchor)
        binding = ctx.binding_status()
        if binding != "legacy":
            now = rt.clock.now()
            if (
                binding != "matched"
                or committee_event is None
                or committee_event.occurred_at > now
                or committee_event.recorded_at > now
            ):
                return True, None
            adoption = ctx.policy_adoption(
                "lender.d21.committee_disposition_years", unit="year", selector="event_date", value_type="integer"
            )
            if adoption.status == "active":
                selected = adoption.selected
                if (
                    selected is None
                    or type(selected.value) is not int
                    or not 0 < selected.value <= date.max.year - anchor.year
                ):
                    return True, None
                return True, add_months(anchor, 12 * selected.value)
            if adoption.status != "before_adoption":
                return True, None
        try:
            years = _years(rt, rule, anchor)
        except (FactError, TypeError, ValueError):
            return True, None
        return (True, add_months(anchor, 12 * years)) if 0 < years <= date.max.year - anchor.year else (True, None)
    if unit == "days":
        return True, _large_business_date(rt, rule, application_id, anchor)
    if unit == "months":
        return True, add_months(anchor, int(rule.period_value))
    if unit == "years":
        return True, add_months(anchor, 12 * _years(rt, rule, anchor))
    raise FactError(f"The retention unit '{unit}' is not known.")


@implements("RR-1")
def _large_business_date(rt: Runtime, rule: Rule, application_id: str, anchor: date) -> date:
    """Regime C: 60 days, or 12 months when the applicant asks in writing inside the 60 days."""
    end = add_days(anchor, int(rule.period_value), CD, rt.calendars)
    for request in events_of(rt, application_id, "retention_requested"):
        if anchor <= event_day(request) <= end:
            return add_months(anchor, LARGE_BUSINESS_REQUEST_MONTHS)
    return end


def _on_hold(rt: Runtime, record: Record) -> bool:
    if record.legal_hold:
        return True
    if record.application_id is None:
        return False
    return _is_open(rt, record.application_id, "legal_hold_placed", "legal_hold_released") or _is_open(
        rt, record.application_id, "investigation_opened", "investigation_closed"
    )


def _review_open(rt: Runtime, application_id: str) -> bool:
    if status_of(rt, application_id) == "under_review":
        return True
    marks = ",".join("?" for _ in OPEN_REVIEW_RULES)
    row = rt.conn.execute(
        f"SELECT 1 FROM deadline WHERE application_id = ? AND status = 'open' AND class = 'M'"
        f" AND deadline_rule_id IN ({marks}) LIMIT 1",
        (application_id, *OPEN_REVIEW_RULES),
    ).fetchone()
    return row is not None


def _review_window_end(rt: Runtime, application_id: str) -> date | None:
    """End of the DL-19 window: 30 calendar days after the applicant received the notice of action."""
    notice = _last_of(events_of(rt, application_id, NOTICE_ACTION))
    if notice is None:
        return None
    received = parse_day(notice.payload.get("received_at")) or event_day(notice)
    return add_days(received, REVIEW_WINDOW_DAYS, CD, rt.calendars)


@implements("RR-1", "RR-2", "082")
def disposal_date(rt: Runtime, record: Record) -> date | None:
    """The first day on which the record may be disposed of, or `None` to keep it.

    The longest period of the classes wins. A legal hold, an open investigation, an open credit review (RR-2) or an
    unfinished event gives `None`. A denied application is never disposed of before the end of the DL-19 window.
    Withdrawn, denied and incomplete applications use the same schedule as originated ones (RR-2).
    """
    if not record.classes:
        return None
    if _on_hold(rt, record):
        return None
    application_id = record.application_id
    if application_id is None:
        return None
    if _review_open(rt, application_id):
        return None
    rules = load_rules(rt)
    dates: list[date] = []
    for name in record.classes:
        if name not in rules:
            raise FactError(f"The retention class '{name}' is not in retention_rules.csv.")
        applies, when = _class_date(rt, rules[name], application_id)
        if not applies:
            continue
        if when is None:
            return None
        dates.append(when)
    if not dates:
        return None
    result = max(dates)
    if status_of(rt, application_id) in REVIEW_STATES:
        floor = _review_window_end(rt, application_id)
        if floor is not None:
            result = max(result, floor + timedelta(days=1))
    return result


def _application_of_document(rt: Runtime, document_id: str) -> str | None:
    row = rt.conn.execute(
        "SELECT application_id FROM event"
        " WHERE EXISTS (SELECT 1 FROM json_each(event.evidence_document_ids) WHERE value = ?)"
        " ORDER BY event_id LIMIT 1",
        (document_id,),
    ).fetchone()
    return None if row is None else row["application_id"]


def _communication_classes(rt: Runtime, application_id: str, notice_id: str, stored: str) -> tuple[str, ...]:
    """The retention rules of a sent notice. `notices.csv` names a group, and the rules have other names.

    No rule holds a disclosure of the Farm Credit Administration (`fca_disclosure`). The product then keeps the
    record: it gets no class and thus no disposal date.
    """
    names = [name for name in stored.split(",") if name]
    if "fca_disclosure" in names:
        return ()
    others = {
        NOTICE_ECOA: _ecoa_class(rt, application_id, {}),
        "reg_z_disclosure": "closing_disclosure" if notice_id == "N-08-CD" else "trid_evidence",
        "flood_notice": "flood_notice_receipt",
    }
    return tuple(others.get(name, name) for name in names)


def record_of(rt: Runtime, record_id: str, *, application_id: str | None = None) -> Record:
    """Load a document or a communication as a `Record`."""
    comm = rt.conn.execute(
        "SELECT application_id, template_id, retention_class FROM communication WHERE communication_id = ?",
        (record_id,),
    ).fetchone()
    if comm is not None:
        classes = _communication_classes(rt, comm["application_id"], comm["template_id"], comm["retention_class"])
        return Record(record_id, "communication", comm["application_id"], classes)
    if rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (record_id,)).fetchone() is None:
        raise FactError(f"The record '{record_id}' is not a document or a communication.")
    fact = rt.store.get("document", record_id, "retention_class")
    hold = rt.store.get("document", record_id, "legal_hold")
    classes = tuple(c for c in str(fact.value).split(",") if c) if fact is not None else ()
    atr_use = rt.conn.execute(
        "SELECT 1 FROM event WHERE event_type='atr_conclusion_recorded' "
        "AND EXISTS (SELECT 1 FROM json_each(event.evidence_document_ids) WHERE value=?) LIMIT 1",
        (record_id,),
    ).fetchone()
    if atr_use is not None and "regz_atr_evidence" not in classes:
        classes = (*classes, "regz_atr_evidence")
    return Record(
        record_id,
        "document",
        application_id or _application_of_document(rt, record_id),
        classes,
        bool(hold is not None and hold.value),
    )


@implements("RR-1", "082")
def set_retention_class(
    rt: Runtime, record_id: str, *, application_id: str | None = None, by: str = "system"
) -> list[str]:
    """Store the retention class of a document, or read the class of a communication. Return the classes.

    A document's class comes from `document_type` (and the regime of its application). It is stored as the fact
    `document.retention_class`, a comma list. A communication keeps the class that `notices.csv` gave at send time;
    this function checks it and does not change the `communication` table.
    """
    comm = rt.conn.execute(
        "SELECT template_id, application_id FROM communication WHERE communication_id = ?", (record_id,)
    ).fetchone()
    if comm is not None:
        classes = retention_class_for(rt, comm["template_id"], {"application_id": comm["application_id"]})
        return classes
    if rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (record_id,)).fetchone() is None:
        raise FactError(f"The record '{record_id}' is not a document or a communication.")
    kind = rt.store.get("document", record_id, "document_type")
    if kind is None:
        raise FactError(f"The document '{record_id}' has no document type.")
    app = application_id or _application_of_document(rt, record_id)
    classes = retention_class_for(rt, str(kind.value), {"application_id": app})
    rt.store.set("document", record_id, "retention_class", ",".join(classes), source="system_derived", collected_by=by)
    return classes


@implements("RR-1", "RR-2", "082")
def disposal_report(rt: Runtime, today: date) -> list[DisposalItem]:
    """The records that can be disposed of on `today`. The proof of concept deletes nothing."""
    context = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), today)
    binding = context.binding_status()
    if binding == "review":
        raise FactError("Verify the retention reporting policy before listing disposal candidates.")
    if binding == "matched":
        policy = context.policy_adoption(
            "lender.d21.no_automatic_purge", unit="none", selector="event_date", value_type="text"
        )
        if policy.status != "before_adoption" and (
            policy.status != "active"
            or policy.selected is None
            or policy.selected.source != "D21"
            or policy.selected.value != "true"
        ):
            raise FactError("Verify the retention reporting policy before listing disposal candidates.")

    ids = [("document", r["id"]) for r in rt.conn.execute("SELECT id FROM document ORDER BY id").fetchall()]
    ids += [
        ("communication", r["communication_id"])
        for r in rt.conn.execute("SELECT communication_id FROM communication ORDER BY communication_id").fetchall()
    ]
    items: list[DisposalItem] = []
    for _kind, record_id in ids:
        record = record_of(rt, record_id)
        when = disposal_date(rt, record)
        if when is not None and when <= today:
            items.append(DisposalItem(record_id, record.kind, record.application_id, when, record.classes))
    return items
