"""The deadlines that are conditions before an act, and the waiver of the waiting period (DL-03 and others, DL-R3).

A condition has no day count: the act must be done before closing, before commitment or before the loan is made.
The rows are in `data/reference/deadline_rules/c06-deadlines-conditions.csv`. Gates call `condition_state`.

Where the rule is not a plain `AR-nn=value` test of the application or of a credit request, the row has `method`
`function`. The function returns `Computed(None, note)` when the duty exists, else `None`.
The expected closing date is the payload key `expected_closing_date` (a date) of the latest event that carries it.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, timedelta

from los.calendars import add_days
from los.db.connection import transaction
from los.deadlines.engine import Computed, DeadlineRule, _rules, applies, deadline, event_day, parse_day, stop_events
from los.errors import ControlError, FactError
from los.rules.determinations import current, effective_outcome
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, events_of, record_event, register_event_type

MET = "met"
OPEN = "open"
NOT_APPLICABLE = "not_applicable"

WAIVER_EVENT = "waiting_period_waived"
PREPRINTED_FORM = "preprinted_waiver_form"
WAIVED_RULES = ("DL-02", "DL-05")
FLOOD_NOTICE_LEAD_PARAMETER = "flood_notice_lead_days"
DIFFERENTIAL_RATES_PARAMETER = "offers_differential_rates"

PLAIN_EVENTS = {
    "settlement_provider_list_sent": "The written list of settlement providers was sent",
    "flood_determination_completed": "The flood hazard determination on the standard form is complete",
    "flood_insurance_in_force": "Flood insurance is in force",
    "escrow_account_established": "The HPML escrow account is established",
    "risk_based_pricing_notice_sent": "The risk-based pricing notice or credit score disclosure was sent",
    "territory_requirement_met": "The territory notice or concurrence requirement is met",
    "lending_limit_checked": "The lending limit check is done",
    "notice_sent:N-04": "Notice N-04 (effective interest rate disclosure) sent",
    "notice_sent:N-05": "Notice N-05 (right to request interest-rate review) sent",
    "notice_received:N-06": "Notice N-06 (special flood hazards) received by the borrower",
    "notice_sent:N-07": "Notice N-07 (flood escrow) sent",
    WAIVER_EVENT: "The consumer waived the waiting period for a bona fide personal financial emergency",
}
for _name, _definition in PLAIN_EVENTS.items():
    register_event_type(_name, _definition)

# {spec_id of a function row: does the duty exist for the application?}
Predicate = Callable[[Runtime, str], bool]
PREDICATES: dict[str, Predicate] = {}


def _links(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute(
        "SELECT id FROM collateral_link WHERE credit_request_id IN"
        " (SELECT id FROM credit_request WHERE application_id = ?) ORDER BY id",
        (application_id,),
    ).fetchall()
    return [r["id"] for r in rows]


def _flood(rt: Runtime, application_id: str, test: Callable[[str, dict], bool]) -> bool:
    """True when `test(outcome, details)` holds for one link. No determination or `indeterminate`: True (DT-1).

    An application with no collateral link has no structure, so the flood duties do not apply.
    """
    for link in _links(rt, application_id):
        determination = current(rt.conn, "AR-16", link)
        outcome = effective_outcome(rt.conn, "AR-16", link)
        if determination is None or outcome is None or outcome == "indeterminate":
            return True
        if test(outcome, determination.details):
            return True
    return False


def _predicate(rule_id: str) -> Callable[[Predicate], Predicate]:
    def register(function: Predicate) -> Predicate:
        PREDICATES[rule_id] = function
        return function

    return register


@_predicate("DL-03")
def _shopping_not_ruled_out(rt: Runtime, application_id: str) -> bool:
    # f03-review-deadlines-shopping-evidence: a partial fee list does not prove that nobody may shop.
    return True


@_predicate("DL-25")
def _differential_rates(rt: Runtime, application_id: str) -> bool:
    found = rt.params.get(DIFFERENTIAL_RATES_PARAMETER, rt.clock.today())
    return found is not None and str(found[0]).lower() == "true"


@_predicate("DL-26")
def _structure_taken(rt: Runtime, application_id: str) -> bool:
    return _flood(rt, application_id, lambda outcome, details: outcome != "no_structure")


@_predicate("DL-27")
def _flood_notice(rt: Runtime, application_id: str) -> bool:
    return _flood(rt, application_id, lambda outcome, details: str(details.get("notice_required")).lower() == "true")


@_predicate("DL-28")
def _designated_loan(rt: Runtime, application_id: str) -> bool:
    return _flood(rt, application_id, lambda outcome, details: outcome == "designated_loan")


@_predicate("DL-29")
def _flood_escrow(rt: Runtime, application_id: str) -> bool:
    return _flood(rt, application_id, lambda outcome, details: str(details.get("escrow_required")).lower() == "true")


@_predicate("DL-33")
def _outside_territory(rt: Runtime, application_id: str) -> bool:
    determination = current(rt.conn, "AR-12", application_id)
    outcome = effective_outcome(rt.conn, "AR-12", application_id)
    if determination is None or outcome is None or outcome == "indeterminate":
        return True
    return outcome != "in_territory"


def expected_closing_date(rt: Runtime, application_id: str) -> date | None:
    """The expected closing date from the latest event that has `expected_closing_date` in its payload."""
    for event in reversed(events_of(rt, application_id)):
        found = parse_day(event.payload.get("expected_closing_date"))
        if found is not None:
            return found
    return None


@implements("073")
def flood_notice_due_date(rt: Runtime, application_id: str) -> date | None:
    """DL-27: the parameter `flood_notice_lead_days` before the expected closing date, when that date is known."""
    closing = expected_closing_date(rt, application_id)
    if closing is None:
        return None
    found = rt.params.get(FLOOD_NOTICE_LEAD_PARAMETER, closing)
    if found is None:
        raise FactError(f"The deadline rule DL-27 needs the parameter '{FLOOD_NOTICE_LEAD_PARAMETER}'.")
    return closing - timedelta(days=int(found[0]))


def _register_function_rows() -> None:
    def make(rule_id: str) -> None:
        @deadline(rule_id)
        @implements(rule_id)
        def condition_row(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
            if not PREDICATES[rule_id](rt, application_id):
                return None
            if rule_id == "DL-03":
                return Computed(add_days(event_day(trigger), int(rule.days), rule.calendar, rt.calendars), rule.title)
            if rule_id == "DL-27":
                return Computed(flood_notice_due_date(rt, application_id), rule.title)
            return Computed(None, rule.title)

    for rule_id in PREDICATES:
        make(rule_id)


_register_function_rows()


def _rows_of(rt: Runtime, rule_id: str) -> list[DeadlineRule]:
    rules = [r for r in _rules(rt) if r.spec_id == rule_id or r.spec_id.startswith(rule_id + " ")]
    if not rules or any(r.method not in ("condition", "function") for r in rules):
        raise FactError(f"'{rule_id}' is not a condition deadline.")
    return rules


def _holds(rt: Runtime, application_id: str, rule: DeadlineRule) -> bool:
    return applies(rt, application_id, rule) and (
        rule.method != "function" or PREDICATES[rule.spec_id](rt, application_id)
    )


@implements("072", "074", "075")
def condition_state(rt: Runtime, application_id: str, rule_id: str) -> str:
    """Return `met`, `open` or `not_applicable` for one condition deadline. Gates call it.

    `not_applicable`: the determination says that the duty does not exist. `met`: the duty exists and its stop
    event is on file. `open`: the duty exists (or the determination is missing or `indeterminate`, DT-1) and no stop
    event is on file.
    """
    live = [r for r in _rows_of(rt, rule_id) if _holds(rt, application_id, r)]
    if not live:
        return NOT_APPLICABLE
    if any(stop_events(rt, application_id, r) for r in live):
        return MET
    return OPEN


def _is_consumer(rt: Runtime, party_id: str) -> bool:
    row = rt.conn.execute(
        "SELECT value FROM fact WHERE entity = 'party' AND entity_id = ? AND attribute = 'party_kind'"
        " AND superseded_at IS NULL",
        (party_id,),
    ).fetchone()
    return row is None or row["value"] == "individual"


def _primary_consumers(rt: Runtime, application_id: str) -> set[str]:
    found: set[str] = set()
    for link in rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ?", (application_id,)
    ).fetchall():
        liability = rt.conn.execute(
            "SELECT value FROM fact WHERE entity = 'application_party' AND entity_id = ? AND attribute = 'liability'"
            " AND superseded_at IS NULL",
            (link["id"],),
        ).fetchone()
        if liability is not None and liability["value"] == "primary" and _is_consumer(rt, link["party_id"]):
            found.add(link["party_id"])
    return found


def _document_type(rt: Runtime, document_id: str) -> str | None:
    if rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (document_id,)).fetchone() is None:
        raise FactError(f"The document '{document_id}' does not exist.")
    row = rt.conn.execute(
        "SELECT value FROM fact WHERE entity = 'document' AND entity_id = ? AND attribute = 'document_type'"
        " AND superseded_at IS NULL",
        (document_id,),
    ).fetchone()
    return row["value"] if row else None


@implements("DL-R3")
def record_waiting_period_waiver(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    statement_document_id: str,
    signed_by_party_ids: list[str] | tuple[str, ...],
    emergency_description: str,
) -> Event:
    """Record the waiver of the waiting periods (DL-R3) and set the open DL-02 and DL-05 rows to `waived`.

    The consumer writes the dated statement (by hand or typed) that describes a bona fide personal financial
    emergency. All consumers who are primarily liable sign it. The system has no template for this statement and
    must never generate one: a pre-printed form is prohibited. The caller gives the document of the statement.

    Raise `ControlError` when a consumer who is primarily liable did not sign, when the description is empty, or when
    the document is a pre-printed form (`document_type` `preprinted_waiver_form`).
    """
    if not emergency_description.strip():
        raise ControlError("The waiver needs the description of the bona fide personal financial emergency.")
    if _document_type(rt, statement_document_id) == PREPRINTED_FORM:
        raise ControlError("A pre-printed waiver form is prohibited. The consumer must write the statement.")
    missing = _primary_consumers(rt, application_id) - set(signed_by_party_ids)
    if missing:
        raise ControlError(
            "Each consumer who is primarily liable must sign the waiver. Not signed: "
            + ", ".join(sorted(missing))
            + "."
        )
    with transaction(rt.conn):
        rt.conn.execute(
            "UPDATE deadline SET status = 'waived' WHERE application_id = ? AND status = 'open'"
            " AND deadline_rule_id IN (?, ?)",
            (application_id, *WAIVED_RULES),
        )
    return record_event(
        rt,
        application_id,
        WAIVER_EVENT,
        by=by,
        payload={
            "statement_document_id": statement_document_id,
            "signed_by_party_ids": sorted(signed_by_party_ids),
            "emergency_description": emergency_description,
        },
        evidence=[statement_document_id],
    )
