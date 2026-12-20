"""The deadlines that are conditions before an act, and the waiver of the waiting period (DL-03 and others, DL-R3).

A condition has no day count: the act must be done before closing, before commitment or before the loan is made.
The rows are in `data/reference/deadline_rules/c06-deadlines-conditions.csv`. Gates call `condition_state`.

Where the rule is not a plain `AR-nn=value` test of the application or of a credit request, the row has `method`
`function`. The function returns `Computed(None, note)` when the duty exists, else `None`.

There are two readings of one condition. Gates call `condition_state`: it counts a duty that is not determined as a
duty that applies (DT-1). A person reads `condition_status`: it says `not_determined` in that case, and says why.
The expected closing date is the payload key `expected_closing_date` (a date) of the latest event that carries it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

from los.calendars import add_days
from los.db.connection import transaction
from los.deadlines.ended_duties import closing_duty_ended, lifecycle
from los.deadlines.engine import (
    Computed,
    DeadlineRule,
    _rules,
    _subjects,
    applies,
    deadline,
    deadlines_of,
    event_day,
    parse_day,
    score_condition,
    stop_events,
)
from los.errors import ControlError, FactError
from los.rules.determinations import current, effective_outcome
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, events_of, record_event, register_event_type

MET = "met"
OPEN = "open"
NOT_APPLICABLE = "not_applicable"
NOT_DETERMINED = "not_determined"
WAIVED = "waived"
# The answer of a predicate when a determination says that the duty exists.
APPLIES = "applies"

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
register_event_type(
    "risk_based_pricing_notice_sent", "The risk-based pricing notice or credit score disclosure was sent"
)

# {spec_id of a function row: does the duty exist for the application?}
# The answer is `APPLIES`, `NOT_APPLICABLE` or `NOT_DETERMINED`. For the engine and the gates, only
# `NOT_APPLICABLE` says that no duty exists (DT-1).
Predicate = Callable[[Runtime, str], str]
PREDICATES: dict[str, Predicate] = {}
# The rule whose determination a predicate reads.
PREDICATE_SOURCES = {"DL-26": "AR-16", "DL-27": "AR-16", "DL-28": "AR-16", "DL-29": "AR-16", "DL-33": "AR-12"}
# Why a duty with no determination rule does or does not exist: (reason when it exists, reason when it does not).
FIXED_REASONS = {
    "DL-25": (
        "the institution offers differential interest rates",
        "the institution does not offer differential rates",
    ),
}


def _links(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute(
        "SELECT id FROM collateral_link WHERE credit_request_id IN"
        " (SELECT id FROM credit_request WHERE application_id = ?) ORDER BY rowid",
        (application_id,),
    ).fetchall()
    return [r["id"] for r in rows]


def _flood(rt: Runtime, application_id: str, test: Callable[[str, dict], bool]) -> str:
    """`APPLIES` when `test(outcome, details)` holds for one link.

    Else `NOT_DETERMINED` when one link has no determination or an `indeterminate` one (DT-1). Else
    `NOT_APPLICABLE`. An application with no collateral link has no structure, so the flood duties do not apply.
    """
    result = NOT_APPLICABLE
    for link in _links(rt, application_id):
        determination = current(rt.conn, "AR-16", link)
        outcome = effective_outcome(rt.conn, "AR-16", link)
        if determination is None or outcome is None or outcome == "indeterminate":
            result = NOT_DETERMINED
        elif test(outcome, determination.details):
            return APPLIES
    return result


def _predicate(rule_id: str) -> Callable[[Predicate], Predicate]:
    def register(function: Predicate) -> Predicate:
        PREDICATES[rule_id] = function
        return function

    return register


@_predicate("DL-41")
def _mla_disclosure_predicate(rt: Runtime, application_id: str) -> str:
    from los.deadlines.mla_disclosure_occurrence_private import covered_requests

    return APPLIES if covered_requests(rt, application_id) else NOT_APPLICABLE


@_predicate("DL-03")
def _shopping_not_ruled_out(rt: Runtime, application_id: str) -> str:
    # f03-review-deadlines-shopping-evidence: a partial fee list does not prove that nobody may shop.
    return APPLIES


@_predicate("DL-25")
def _differential_rates(rt: Runtime, application_id: str) -> str:
    from los.deadlines.rdd_rights import differential_rates, policy

    mode = policy(rt, rt.clock.today())
    if mode == "unknown":
        return NOT_DETERMINED
    if mode == "historical":
        found = rt.params.get(DIFFERENTIAL_RATES_PARAMETER, rt.clock.today())
        value = found[0] if found else None
    else:
        value = differential_rates(rt, rt.clock.today())
    if value is None:
        return NOT_DETERMINED
    if str(value).lower() == "true":
        return APPLIES
    if str(value).lower() == "false":
        return NOT_APPLICABLE
    return NOT_DETERMINED


@_predicate("DL-26")
def _structure_taken(rt: Runtime, application_id: str) -> str:
    return _flood(rt, application_id, lambda outcome, details: outcome != "no_structure")


@_predicate("DL-27")
def _flood_notice(rt: Runtime, application_id: str) -> str:
    return _flood(rt, application_id, lambda outcome, details: str(details.get("notice_required")).lower() == "true")


@_predicate("DL-28")
def _designated_loan(rt: Runtime, application_id: str) -> str:
    return _flood(rt, application_id, lambda outcome, details: outcome == "designated_loan")


@_predicate("DL-29")
def _flood_escrow(rt: Runtime, application_id: str) -> str:
    from los.rules.flood_escrow_projection import request_escrow

    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,)).fetchall()
    results = [request_escrow(rt, row["id"]) for row in requests]
    if any(result.notice_required is True for result in results):
        return APPLIES
    if any(result.notice_required == "Unknown" or result.unknown_notice for result in results):
        return NOT_DETERMINED
    return NOT_APPLICABLE


@_predicate("DL-33")
def _outside_territory(rt: Runtime, application_id: str) -> str:
    determination = current(rt.conn, "AR-12", application_id)
    outcome = effective_outcome(rt.conn, "AR-12", application_id)
    if determination is None or outcome is None or outcome == "indeterminate":
        return NOT_DETERMINED
    return APPLIES if outcome != "in_territory" else NOT_APPLICABLE


def expected_closing_date(rt: Runtime, application_id: str) -> date | None:
    """The expected closing date from the latest event that has `expected_closing_date` in its payload."""
    for event in reversed(events_of(rt, application_id)):
        found = parse_day(event.payload.get("expected_closing_date"))
        if found is not None:
            return found
    return None


def flood_notice_lead_days(rt: Runtime, day: date) -> int | None:
    """Read the dated demo benchmark; actual shorter-period review is separate."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption, read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        found = rt.params.get(FLOOD_NOTICE_LEAD_PARAMETER, day)
        return int(found[0]) if found is not None else None
    if source.binding_status() != "matched":
        return None
    selected = read_los_setting(
        rt.conn,
        "reference.fzd.native_notice_lead_days",
        day,
        unit="day",
        selector="recorded_date",
        value_type="integer",
    )
    native = read_los_setting(
        rt.conn,
        "policy.native.flood_notice_lead_days",
        day,
        unit="day",
        selector="consummation_date",
        value_type="integer",
    )
    policy = read_los_policy_adoption(
        rt.conn, "lender.d11.shorter_review", day, unit="none", selector="event_date", value_type="text"
    )
    if (
        selected is None
        or native is None
        or native.bundle_id != source.matched_release()
        or type(native.value) is not int
        or native.value < 0
        or selected.bundle_id != source.matched_release()
        or type(selected.value) is not int
        or selected.value < 0
        or policy.bundle_id != source.matched_release()
        or policy.status not in ("before_adoption", "active")
        or (
            policy.status == "active"
            and (policy.selected is None or policy.selected.value != "document review for shorter period")
        )
    ):
        return None
    return max(selected.value, native.value)


@implements("073")
def flood_notice_due_date(rt: Runtime, application_id: str) -> date | None:
    """DL-27: the parameter `flood_notice_lead_days` before the expected closing date, when that date is known."""
    closing = expected_closing_date(rt, application_id)
    if closing is None:
        return None
    lead = flood_notice_lead_days(rt, closing)
    if lead is None:
        raise FactError("The deadline rule DL-27 needs a verified flood notice benchmark.")
    return closing - timedelta(days=lead)


def _register_function_rows() -> None:
    def make(rule_id: str) -> None:
        @deadline(rule_id)
        @implements(rule_id)
        def condition_row(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
            if PREDICATES[rule_id](rt, application_id) == NOT_APPLICABLE:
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
        rule.method != "function" or PREDICATES[rule.spec_id](rt, application_id) != NOT_APPLICABLE
    )


@implements("072", "074", "075")
def condition_state(rt: Runtime, application_id: str, rule_id: str) -> str:
    """Return `met`, `open` or `not_applicable` for one condition deadline. Gates call it.

    `not_applicable`: the determination says that the duty does not exist. `met`: the duty exists and its stop
    event is on file. `open`: the duty exists (or the determination is missing or `indeterminate`, DT-1) and no stop
    event is on file.
    """
    if rule_id == "DL-41":
        from los.deadlines.ended_duties import lifecycle
        from los.deadlines.mla_disclosure_evidence_private import assess_party, obligation_time
        from los.deadlines.mla_disclosure_occurrence_private import active_scopes, covered_requests

        if not covered_requests(rt, application_id):
            return NOT_APPLICABLE
        scopes = active_scopes(rt, application_id)
        if not scopes:
            return OPEN
        epoch = lifecycle(rt, application_id).epoch
        return (
            MET
            if all(
                assess_party(
                    rt,
                    application_id,
                    request,
                    party,
                    obligation_at=obligation_time(rt, application_id),
                    not_before=epoch,
                ).status
                == "met"
                for request, party, _ in scopes
            )
            else OPEN
        )
    if rule_id in ("DL-30", "DL-30 score"):
        state, _ = score_condition(rt, application_id, rule_id)
        return OPEN if state == NOT_DETERMINED else state
    if rule_id in ("DL-26", "DL-27", "DL-28"):
        from los.deadlines.flood_duties import OPENED as FLOOD_OPENED
        from los.deadlines.flood_duties import active_duties, building_scopes, sibling_scope_unknown

        if building_scopes(rt, application_id) or events_of(rt, application_id, FLOOD_OPENED):
            if closing_duty_ended(rt, application_id, rule_id):
                return NOT_APPLICABLE
            if rule_id in ("DL-27", "DL-28") and sibling_scope_unknown(rt, application_id):
                return OPEN
            duties = [d for d in active_duties(rt, application_id) if d.rule_id == rule_id]
            if not duties:
                return NOT_APPLICABLE if PREDICATES[rule_id](rt, application_id) == NOT_APPLICABLE else OPEN
            rows = {d.trigger_event_id: d for d in deadlines_of(rt, application_id) if d.deadline_rule_id == rule_id}
            if rule_id in ("DL-27", "DL-28"):
                from los.deadlines.flood_sibling_evidence import assess

                if any(
                    assess(
                        rt,
                        application_id,
                        d.request_id,
                        d.building_id,
                        rule_id,
                        epoch_id=d.epoch_id,
                        trigger_event_id=d.trigger.event_id,
                    ).state
                    != "met"
                    for d in duties
                ):
                    return OPEN
            return (
                MET
                if all(rows.get(d.trigger.event_id) and rows[d.trigger.event_id].status == "met" for d in duties)
                else OPEN
            )
    if closing_duty_ended(rt, application_id, rule_id):
        return NOT_APPLICABLE
    if rule_id == "DL-24":
        from los.deadlines.fca_eir_evidence import grouped_notice_status

        grouped = grouped_notice_status(rt, application_id)
        if grouped is not None and not all(grouped.values()):
            return OPEN
    live = [r for r in _rows_of(rt, rule_id) if _holds(rt, application_id, r)]
    if not live:
        return NOT_APPLICABLE
    if rule_id == "DL-25":
        from los.deadlines.rdd_rights import assess, historical_request_notice, policy

        current_policy = policy(rt, rt.clock.today())
        if current_policy != "historical":
            if historical_request_notice(rt, application_id):
                return MET
            status = assess(rt, application_id)
            if (
                status["legal_scope"] == "unknown"
                or status["legal_status"] not in {"met", "not_applicable"}
                or status["courtesy_status"] not in {"met", "not_applicable"}
            ):
                return OPEN
    if any(stop_events(rt, application_id, r) for r in live):
        return MET
    return OPEN


@dataclass(frozen=True)
class ConditionStatus:
    """The state of a condition for a person, and one sentence that says why."""

    state: str
    reason: str


def _says_so(rt: Runtime, application_id: str, condition: str) -> bool:
    """True when a determination that is not `indeterminate` satisfies one `applies_when` condition."""
    left, _, expected = condition.partition("=")
    rule_id, _, key = left.partition(".")
    for subject in _subjects(rt, application_id):
        determination = current(rt.conn, rule_id, subject)
        outcome = effective_outcome(rt.conn, rule_id, subject)
        if determination is None or outcome is None or outcome == "indeterminate":
            continue
        value = determination.details.get(key) if key else outcome
        if value is not None and str(value).lower() == expected.lower():
            return True
    return False


def _determined(rt: Runtime, application_id: str, rule: DeadlineRule) -> bool:
    """True when the duty of a row that holds does not rest on a missing or `indeterminate` determination."""
    if rule.method == "function" and PREDICATES[rule.spec_id](rt, application_id) != APPLIES:
        return False
    return all(_says_so(rt, application_id, c) for c in rule.applies_when)


def _sources(rules: list[DeadlineRule]) -> str:
    """The rules whose determinations decide if the condition applies, for example `AR-05`. Empty when none."""
    found = {c.partition("=")[0].partition(".")[0] for r in rules for c in r.applies_when}
    found |= {PREDICATE_SOURCES[r.spec_id] for r in rules if r.spec_id in PREDICATE_SOURCES}
    return " and ".join(sorted(found))


@implements("DT-1")
def condition_status(rt: Runtime, application_id: str, rule_id: str) -> ConditionStatus:
    """The state of one condition for a person: `not_applicable`, `not_determined`, `open`, `met` or `waived`.

    The state agrees with `condition_state`, which the gates read. `not_determined` and `open` are the two parts of
    its `open`: a gate blocks both (DT-1). A condition is `open` only when a determination says that the duty
    applies, or when no determination rule controls the duty. `waived`: each unfinished deadline row is waived.
    """
    if rule_id in ("DL-30", "DL-30 score"):
        state, reason = score_condition(rt, application_id, rule_id)
        return ConditionStatus(state, f"{rule_id} {state.replace('_', ' ')}: {reason}.")
    rules = _rows_of(rt, rule_id)
    source = _sources(rules)
    state = condition_state(rt, application_id, rule_id)
    if rule_id in ("DL-26", "DL-27", "DL-28") and state == OPEN:
        from los.deadlines.flood_duties import OPENED as FLOOD_OPENED
        from los.deadlines.flood_duties import building_scopes

        if building_scopes(rt, application_id) or events_of(rt, application_id, FLOOD_OPENED):
            return ConditionStatus(OPEN, f"{rule_id} is open: one or more building duties need evidence or review.")
    fixed = FIXED_REASONS.get(rule_id)
    if state == NOT_APPLICABLE:
        if closing_duty_ended(rt, application_id, rule_id):
            return ConditionStatus(
                NOT_APPLICABLE,
                f"{rule_id} does not apply: the application was {lifecycle(rt, application_id).terminal}.",
            )
        if source:
            why = f"the determination {source} says that the duty does not apply"
        else:
            why = fixed[1] if fixed else "the duty does not apply to this application"
        # The flood duties need collateral. With none, no AR-16 determination exists.
        if source == "AR-16" and not _links(rt, application_id):
            why = "the application has no collateral, so AR-16 has no subject"
        return ConditionStatus(NOT_APPLICABLE, f"{rule_id} does not apply: {why}.")
    if state == MET:
        return ConditionStatus(MET, f"{rule_id} is met: the record of the act is on file.")
    family = {r.spec_id for r in rules}
    statuses = {d.status for d in deadlines_of(rt, application_id) if d.deadline_rule_id in family}
    if WAIVED in statuses and not statuses & {"open", "missed"}:
        return ConditionStatus(WAIVED, f"{rule_id} is waived: the deadline record shows a waiver.")
    if not any(_determined(rt, application_id, r) for r in rules if _holds(rt, application_id, r)):
        why = (
            "the differential-rate parameter is missing or indeterminate"
            if rule_id == "DL-25"
            else f"the determination {source} is missing or indeterminate"
        )
        return ConditionStatus(NOT_DETERMINED, f"{rule_id} is not determined: {why}.")
    if source:
        why = f"the determination {source} says that the duty applies"
    else:
        why = fixed[0] if fixed else "the duty applies to each application"
    return ConditionStatus(OPEN, f"{rule_id} is open: {why}, and no record of the act is on file.")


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
