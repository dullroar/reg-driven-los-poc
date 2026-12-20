"""The compliance mark of each regime of an application (decision D-5 of plan role-pilot).

A regime is a group of rules and deadlines of one regulation. `data/reference/regimes.csv` names them.
`data/reference/regime_outcomes.csv` says, for each outcome of each rule, if the regime applies. The
specification defines no compliance mark; see the issue file `e01-regime-status`.

The module reads the current determinations, the deadline rows and the gates. It writes nothing.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from los.deadlines.conditions import condition_state
from los.deadlines.ended_duties import closing_duty_ended, lifecycle
from los.deadlines.engine import SCORE_RULES, deadlines_of, event_day, load_rules
from los.rules import determinations
from los.rules.base import INDETERMINATE, RULES
from los.rules.engine import _describe, subjects
from los.rules.fca_rights_scope import decision_scope
from los.runtime import Runtime
from los.workflow.events import events_of
from los.workflow.gates import Blocker, check, g05_g07  # noqa: F401 - the import registers G-05 to G-07
from los.workflow.states import status_of

OUT_OF_COMPLIANCE = "out_of_compliance"
ATTENTION = "attention"
IN_COMPLIANCE = "in_compliance"
NOT_APPLICABLE = "not_applicable"
# The worst mark is first.
MARKS = (OUT_OF_COMPLIANCE, ATTENTION, IN_COMPLIANCE, NOT_APPLICABLE)

APPLIES_NOT = "N"
APPLIES_UNKNOWN = "Unknown"
LEGAL = "M"
NOT_BEFORE = "not_before"
LEAD_PARAMETER = "deadline_warning_lead_days"
OFFER_DECISIONS = ("approve", "approve_reduced", "counteroffer")
ADVERSE_DECISIONS = ("deny", "counteroffer", "approve_reduced")
CONSUMMATED_STATES = ("consummated", "funded", "booked")
# A gate blocker that does not name a rule or a deadline, and the rule whose regime it belongs to.
BLOCKER_RULES = {
    "G03_VALUATION_MISSING": "AR-13",
    "G04_NO_REASONS": "AR-06",
    "G04_REASON_NOT_IN_CODE_SET": "AR-06",
    "G04_REASONS_NOT_REVIEWED": "AR-06",
    "G04_REVIEWER_IS_DECIDER": "AR-06",
    "G04_REVIEW_RIGHTS_MISSING": "AR-09",
    "G05_JOINT_INTENT_EVIDENCE_MISSING": "AR-06",
    "G05_AT_RISK_DISCLOSURE_MISSING": "AR-09",
    "G07_YBS_FLAGS_MISSING": "AR-14",
}


@dataclass(frozen=True)
class Regime:
    """One row of `regimes.csv`."""

    regime_id: str
    label: str
    short_label: str
    regulator: str
    citation: str
    rules: tuple[str, ...]
    deadlines: tuple[str, ...]
    sort_order: int


@dataclass(frozen=True)
class Reason:
    """Why a regime has its mark. `rule` is a rule ID (`AR-nn`) or a deadline ID (`DL-nn`)."""

    mark: str
    rule: str
    subject_entity: str
    subject_id: str
    subject: str
    text: str
    citation: str


@dataclass(frozen=True)
class RegimeStatus:
    """The mark of one regime of one application, with its reasons."""

    regime_id: str
    mark: str
    reasons: tuple[Reason, ...]


def _read(reference_dir: str | Path, name: str) -> list[dict[str, str]]:
    with (Path(reference_dir) / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_regimes(reference_dir: str | Path) -> list[Regime]:
    """The regimes of `regimes.csv`, in `sort_order`."""
    found = [
        Regime(
            regime_id=row["regime_id"],
            label=row["label"],
            short_label=row["short_label"],
            regulator=row["regulator"],
            citation=row["citation"],
            rules=tuple(row["rules"].split()),
            deadlines=tuple(row["deadlines"].split()),
            sort_order=int(row["sort_order"]),
        )
        for row in _read(reference_dir, "regimes.csv")
    ]
    return sorted(found, key=lambda item: item.sort_order)


def load_outcomes(reference_dir: str | Path) -> dict[tuple[str, str], str]:
    """`{(rule, outcome): applies}` from `regime_outcomes.csv`."""
    return {(row["rule"], row["outcome"]): row["applies"] for row in _read(reference_dir, "regime_outcomes.csv")}


def _words(code: str) -> str:
    """The words of an outcome code, with the capital letters of the names in it."""
    text = code.replace("_", " ").replace("hpml", "HPML")
    return re.sub(r"\bregime ([a-c])\b", lambda found: f"regime {found[1].upper()}", text)


@dataclass(frozen=True)
class _Finding:
    """A condition of a gate that is not met although the application went past the milestone of the gate."""

    rule: str
    text: str
    review_only: bool = False


def _from_blockers(milestone: str, blockers: tuple[Blocker, ...]) -> list[_Finding]:
    """Keep the blockers that name a rule or a deadline. The other blockers belong to no regime."""
    found = []
    for blocker in blockers:
        rule_id = BLOCKER_RULES.get(blocker.code, blocker.spec_id)
        if rule_id.startswith(("AR-", "DL-")):
            review_only = blocker.code in {"G03_AR12_NO_RECORD", "G05_TERRITORY_REVIEW", "DL-33_NOT_MET"}
            found.append(
                _Finding(
                    rule_id, f"The application {milestone}, but a condition is not met. {blocker.text}", review_only
                )
            )
    return found


def _decisions(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute("SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)).fetchall()
    found = (rt.store.get("credit_decision", row["id"], "decision") for row in rows)
    return [str(fact.value) for fact in found if fact is not None]


def _released_disbursements(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute(
        "SELECT d.id FROM disbursement d JOIN loan l ON l.id = d.loan_id"
        " JOIN credit_request c ON c.id = l.credit_request_id WHERE c.application_id = ? ORDER BY d.rowid",
        (application_id,),
    ).fetchall()
    return [row["id"] for row in rows if rt.store.get("disbursement", row["id"], "released_by") is not None]


def _booked_loans(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute(
        "SELECT l.id FROM loan l JOIN credit_request c ON c.id = l.credit_request_id"
        " JOIN origination_snapshot s ON s.loan_id = l.id WHERE c.application_id = ? ORDER BY l.rowid",
        (application_id,),
    ).fetchall()
    return [row["id"] for row in rows]


def _milestone_findings(rt: Runtime, application_id: str) -> list[_Finding]:
    """Read each gate whose milestone the application went past, with the current rows."""
    found: list[_Finding] = []
    if set(_decisions(rt, application_id)) & set(OFFER_DECISIONS):
        blockers = check(rt, "G-03", application_id).blockers
        found += _from_blockers("has a decision to offer credit", blockers)
    for event in events_of(rt, application_id, "EV-11"):
        decision_id = event.payload.get("decision_id")
        if decision_id and event.payload.get("decision") in ADVERSE_DECISIONS:
            blockers = check(rt, "G-04", application_id, decision_id=decision_id).blockers
            found += _from_blockers("has an adverse action notice", blockers)
    consummations = events_of(rt, application_id, "EV-16")
    if consummations or status_of(rt, application_id) in CONSUMMATED_STATES:
        day = min((event_day(event) for event in consummations), default=rt.clock.today())
        blockers = check(rt, "G-05", application_id, consummation_date=day).blockers
        found += _from_blockers("is past consummation", blockers)
        # G-05 of the specification includes DL-30.
        if condition_state(rt, application_id, "DL-30") == "open":
            found.append(_Finding("DL-30", "The application is past consummation, but DL-30 is not met."))
    for disbursement_id in _released_disbursements(rt, application_id):
        blockers = check(rt, "G-06", application_id, disbursement_id=disbursement_id).blockers
        # Only the capital condition. The insurance of a later day is a duty of loan servicing.
        capital = tuple(b for b in blockers if b.spec_id == "AR-19")
        found += _from_blockers("has a released disbursement", capital)
    for loan_id in _booked_loans(rt, application_id):
        blockers = check(rt, "G-07", application_id, loan_id=loan_id).blockers
        found += _from_blockers("has a booked loan", blockers)
    return list(dict.fromkeys(found))


class _Application:
    """The rows of one application that each regime reads."""

    def __init__(self, rt: Runtime, application_id: str) -> None:
        self.rt = rt
        self.application_id = application_id
        self.outcomes = load_outcomes(rt.reference_dir)
        self.rules = {rule.spec_id: rule for rule in load_rules(rt.reference_dir)}
        self.deadlines = [item for item in deadlines_of(rt, application_id) if item.cls == LEGAL]
        self.final_action = lifecycle(rt, application_id)
        self.findings = _milestone_findings(rt, application_id)
        lead = rt.params.get(LEAD_PARAMETER, rt.clock.today())
        self.lead_days = int(lead[0]) if lead else 0
        self.requests = subjects(rt, application_id, "credit_request")

    def entity_of(self, subject_id: str) -> str:
        return "credit_request" if subject_id in self.requests else "application"

    def reason(self, mark: str, rule_id: str, entity: str, subject_id: str, text: str, citation: str) -> Reason:
        return Reason(mark, rule_id, entity, subject_id, _describe(self.rt, entity, subject_id), text, citation)

    def _deadline_reasons(self, regime: Regime) -> list[Reason]:
        today = self.rt.clock.today()
        found = []
        x_triggers = {}
        if regime.regime_id == "respa":
            from los.deadlines.respa_x_projection import OPENED

            x_triggers = {event.event_id: event for event in events_of(self.rt, self.application_id, OPENED)}
        for item in self.deadlines:
            if item.deadline_rule_id.split(" ")[0] not in regime.deadlines:
                continue
            if closing_duty_ended(self.rt, self.application_id, item.deadline_rule_id, state=self.final_action):
                continue  # Keep the recorded occurrence, but do not mark an ended future duty as current.
            if regime.regime_id == "fca_borrower_rights" and item.deadline_rule_id in {"DL-19", "DL-23"}:
                # These are applicant action windows, not lender completion duties.
                continue
            if regime.regime_id == "ecoa" and item.deadline_rule_id == "DL-09a":
                continue  # The cure window is for the applicant, not a lender completion duty.
            rule = self.rules.get(item.deadline_rule_id)
            title = rule.title if rule else item.deadline_rule_id
            due = item.due_at.isoformat() if item.due_at else ""
            if (
                regime.regime_id == "respa"
                and item.status == "met"
                and item.deadline_rule_id in {"DL-36", "DL-37", "DL-38"}
            ):
                from los.deadlines.respa_x_projection import evaluate

                trigger = x_triggers.get(item.trigger_event_id)
                if trigger is not None and trigger.payload.get("credit_request_id") != item.subject_id:
                    trigger = None
                if (
                    trigger is not None
                    and evaluate(self.rt, self.application_id, item.subject_id, trigger).status == "review"
                ):
                    entity = self.entity_of(item.subject_id)
                    citation = rule.cite if rule and rule.cite else regime.citation
                    found.append(
                        self.reason(
                            ATTENTION,
                            item.deadline_rule_id,
                            entity,
                            item.subject_id,
                            f"Current documentary scope needs review: {title}.",
                            citation,
                        )
                    )
            if item.status == "missed" and item.deadline_rule_id == "DL-33":
                mark = ATTENTION
                text = (
                    "Territory completion evidence needs review; a missing record does not prove when an act occurred."
                )
            elif item.status == "missed":
                mark = OUT_OF_COMPLIANCE
                if item.deadline_rule_id == "DL-25":
                    text = "The P-16 operational deadline is missed. Legal scope and notice proof need separate review."
                else:
                    text = f"A legal deadline is missed: {title}." + (f" It was due on {due}." if due else "")
            elif (
                regime.regime_id == "respa"
                and item.status == "open"
                and (item.due_at is None or item.deadline_rule_id in {"DL-36", "DL-37", "DL-38", "DL-39"})
            ):
                mark = ATTENTION
                text = f"Documentary evidence needs review: {title}. {item.note}"
            elif item.status == "open" and item.deadline_rule_id in SCORE_RULES.values():
                mark = ATTENTION
                text = f"The required notice is not on file: {title}. {item.note}"
            elif item.status == "open" and item.deadline_rule_id == "DL-41":
                mark = ATTENTION
                text = "The covered borrower's military lending disclosure evidence is not on file."
            elif (
                item.status == "open"
                and item.due_at is not None
                # A waiting date is the earliest date of an act. It is not a date that can be missed by delay.
                and (rule is None or rule.method != NOT_BEFORE)
                and (item.due_at - today).days <= self.lead_days
            ):
                mark = ATTENTION
                text = f"A legal deadline is near: {title}. It is due on {due}."
            else:
                continue
            entity = "party" if item.deadline_rule_id == "DL-41" else self.entity_of(item.subject_id)
            citation = rule.cite if rule and rule.cite else regime.citation
            found.append(self.reason(mark, item.deadline_rule_id, entity, item.subject_id, text, citation))
        return found

    def _gate_reasons(self, regime: Regime) -> list[Reason]:
        found = []
        for finding in self.findings:
            base = finding.rule.split(" ")[0]
            if base not in regime.rules and base not in regime.deadlines:
                continue
            rule = self.rules.get(finding.rule)
            citation = rule.cite if rule and rule.cite else regime.citation
            application_id = self.application_id
            found.append(
                self.reason(
                    ATTENTION if finding.review_only else OUT_OF_COMPLIANCE,
                    finding.rule,
                    "application",
                    application_id,
                    finding.text,
                    citation,
                )
            )
        return found

    def _rule_reasons(self, regime: Regime) -> tuple[list[Reason], list[Reason], bool]:
        """Return (problems, decided results, True when the regime applies to one subject or more)."""
        problems: list[Reason] = []
        decided: list[Reason] = []
        applies = False
        conn = self.rt.conn
        for rule_id in regime.rules:
            if rule_id not in RULES:
                problems.append(
                    self.reason(
                        ATTENTION,
                        rule_id,
                        "application",
                        self.application_id,
                        "The configured rule ID is not registered.",
                        regime.citation,
                    )
                )
                continue
            entity = RULES[rule_id].subject
            found = subjects(self.rt, self.application_id, entity)
            if not found:
                # A request with no collateral has no structure and no real estate. See the issue file.
                if entity == "collateral_link" and self.requests:
                    text = f"The application has no collateral, so {rule_id} has no subject."
                    args = (rule_id, "application", self.application_id, text, regime.citation)
                    decided.append(self.reason(NOT_APPLICABLE, *args))
                else:
                    text = f"{rule_id} has no determination. The application has no {_words(entity)}."
                    args = (rule_id, "application", self.application_id, text, regime.citation)
                    problems.append(self.reason(ATTENTION, *args))
                continue
            for subject_id in found:
                if rule_id == "AR-22":
                    reg_z = determinations.current(conn, "AR-03", subject_id)
                    if reg_z is not None and reg_z.outcome == "exempt_business_or_agricultural_purpose":
                        continue
                current = determinations.current(conn, rule_id, subject_id)
                if current is None:
                    text = f"{rule_id} has no determination."
                    problems.append(self.reason(ATTENTION, rule_id, entity, subject_id, text, regime.citation))
                    continue
                citation = "; ".join(current.cites) or regime.citation
                outcome = (
                    current.outcome
                    if rule_id in {"AR-20", "AR-21", "AR-22"}
                    else str(determinations.effective_outcome(conn, rule_id, subject_id))
                )
                value = self.outcomes.get((rule_id, outcome), APPLIES_UNKNOWN)
                if rule_id == "AR-20" and outcome == "covered":
                    if current.details.get("disclosure_route") not in ("partial_trid", "partial_3h", "other"):
                        problems.append(
                            self.reason(
                                ATTENTION,
                                rule_id,
                                entity,
                                subject_id,
                                "The RESPA disclosure route needs review.",
                                citation,
                            )
                        )
                    problems.append(
                        self.reason(
                            ATTENTION,
                            rule_id,
                            entity,
                            subject_id,
                            "The applicable RESPA duties need separate evidence.",
                            citation,
                        )
                    )
                if regime.regime_id == "mla" and rule_id == "AR-21" and current.outcome == "covered":
                    problems.append(
                        self.reason(
                            ATTENTION,
                            rule_id,
                            entity,
                            subject_id,
                            "The applicable Military Lending Act origination duties need separate evidence.",
                            citation,
                        )
                    )
                if rule_id == "AR-22" and current.details.get("scope") == "covered":
                    reviewed = current.details.get("general_atr_complete") is True
                    if reviewed and current.details.get("repayment_conclusion") == "can_repay":
                        applies = True
                        decided.append(
                            self.reason(
                                IN_COMPLIANCE,
                                rule_id,
                                entity,
                                subject_id,
                                "The Credit Analyst recorded a supported ability-to-repay conclusion.",
                                citation,
                            )
                        )
                    else:
                        problems.append(
                            self.reason(
                                ATTENTION,
                                rule_id,
                                entity,
                                subject_id,
                                "Review the Credit Analyst’s ability-to-repay conclusion and its evidence.",
                                citation,
                            )
                        )
                    continue
                if regime.regime_id == "collateral_evaluation" and rule_id == "AR-13":
                    duty = current.details.get("income_capacity_documentation_required", "not_recorded")
                    if duty is None or duty is True:
                        text = (
                            "The property income and debt-servicing capacity duty is not decided."
                            if duty is None
                            else "The property income and debt-servicing capacity documentation is required; "
                            "its completion is not verified."
                        )
                        problems.append(self.reason(ATTENTION, rule_id, entity, subject_id, text, citation))
                if (
                    regime.regime_id == "hpml"
                    and rule_id == "AR-05"
                    and current.outcome == "hpml"
                    and current.details.get("second_appraisal_status") == "pending"
                ):
                    cause = current.details.get("second_appraisal_reason")
                    text = f"The second appraisal is pending. {cause or 'Review the determination.'}"
                    problems.append(self.reason(ATTENTION, rule_id, entity, subject_id, text, citation))
                waiting = conn.execute(
                    "SELECT 1 FROM determination_override o WHERE determination_id = ? AND approved_by IS NULL "
                    "AND NOT EXISTS (SELECT 1 FROM determination_override_refusal r "
                    "WHERE r.override_id = o.override_id)",
                    (current.determination_id,),
                ).fetchone()
                if waiting is not None:
                    text = f"An override of {rule_id} waits for approval."
                    problems.append(self.reason(ATTENTION, rule_id, entity, subject_id, text, citation))
                if rule_id == "G-03" and current.outcome in {INDETERMINATE, "late_joint_intent"}:
                    text = current.rationale or "Joint intent at application is not established."
                    if outcome == "late_demo_exception":
                        text += " The approved demo exception does not prove joint intent at application."
                    problems.append(self.reason(ATTENTION, rule_id, entity, subject_id, text, citation))
                    continue
                if outcome == INDETERMINATE or value == APPLIES_UNKNOWN:
                    text = current.rationale or f"{rule_id} cannot decide. A fact is missing."
                    problems.append(self.reason(ATTENTION, rule_id, entity, subject_id, text, citation))
                    continue
                result = f"The outcome of {rule_id} is: {_words(outcome)}."
                if value == APPLIES_NOT:
                    mark, text = NOT_APPLICABLE, f"{result} The regime does not apply."
                else:
                    mark, text = IN_COMPLIANCE, f"{result} The regime applies."
                    applies = True
                decided.append(self.reason(mark, rule_id, entity, subject_id, text, citation))
        return problems, decided, applies

    def status(self, regime: Regime) -> RegimeStatus:
        problems, decided, applies = self._rule_reasons(regime)
        problems = self._gate_reasons(regime) + self._deadline_reasons(regime) + problems
        if regime.regime_id == "fca_borrower_rights":
            # AR-09 decides only EIR. A negative result cannot remove the other rights.
            applies = True
            decided = [
                self.reason(
                    IN_COMPLIANCE,
                    item.rule,
                    item.subject_entity,
                    item.subject_id,
                    "The effective interest rate disclosure is not required for this credit request.",
                    item.citation,
                )
                if item.rule == "AR-09" and item.mark == NOT_APPLICABLE
                else item
                for item in decided
            ]
            covered = False
            for request_id in self.requests:
                scope = decision_scope(self.rt, self.application_id, request_id)
                covered |= scope.state == "covered"
                mark = ATTENTION if scope.state == "unknown" else IN_COMPLIANCE
                reason = self.reason(mark, "DL-18", "credit_request", request_id, scope.reason, scope.citation)
                (problems if scope.state == "unknown" else decided).append(reason)
            if covered:
                problems.extend(self._missing_fca_receipts(regime))
        if problems:
            problems.sort(key=lambda reason: MARKS.index(reason.mark))
            mark = problems[0].mark
            return RegimeStatus(regime.regime_id, mark, tuple(problems + self._rate_review_note(regime, mark)))
        mark = IN_COMPLIANCE if applies else NOT_APPLICABLE
        return RegimeStatus(regime.regime_id, mark, tuple(decided + self._rate_review_note(regime, mark)))

    def _rate_review_note(self, regime: Regime, mark: str) -> list[Reason]:
        if regime.regime_id != "fca_borrower_rights":
            return []
        from los.deadlines.rdd_rights import assess

        assessment = assess(self.rt, self.application_id)
        text = (
            f"Rate-review legal scope: {assessment['legal_scope']}; legal status: {assessment['legal_status']}; "
            f"formal recipient: {assessment['formal_recipient']}; "
            f"institution courtesy: {assessment['courtesy_status']}. "
            "The regime mark is the P-16 operational mark."
        )
        return [self.reason(mark, "DL-25", "application", self.application_id, text, regime.citation)]

    def _missing_fca_receipts(self, regime: Regime) -> list[Reason]:
        """A sent adverse notice without actual receipt needs evidence, not a violation mark."""
        from los.deadlines.fca_notice_evidence import (
            latest_actual_receipt,
            required_notice_recipients,
            written_notice_sends,
        )

        found = []
        for event in events_of(self.rt, self.application_id, "EV-10"):
            decision_id = event.payload.get("decision_id")
            if not decision_id:
                continue
            decision = self.rt.store.get("credit_decision", decision_id, "decision")
            if not decision or decision.value not in ADVERSE_DECISIONS:
                continue
            sent = written_notice_sends(self.rt, self.application_id, decision_id)
            if not sent:
                continue
            for party_id in required_notice_recipients(self.rt, self.application_id):
                if (
                    party_id in sent
                    and latest_actual_receipt(self.rt, self.application_id, decision_id=decision_id, party_id=party_id)
                    is None
                ):
                    found.append(
                        self.reason(
                            ATTENTION,
                            "DL-19",
                            "application",
                            self.application_id,
                            f"The actual receipt of the adverse decision notice by {party_id} is not on file.",
                            regime.citation,
                        )
                    )
        return found


def regime_statuses(rt: Runtime, application_id: str, regimes: list[Regime] | None = None) -> list[RegimeStatus]:
    """The mark of each regime of one application, in the order of `regimes.csv`. It writes nothing.

    The worst mark wins. A red or yellow mark has the reasons of the problems. A green or grey mark has the
    decided results of the rules.
    """
    application = _Application(rt, application_id)
    return [application.status(regime) for regime in regimes or load_regimes(rt.reference_dir)]


_SUITE_LOCAL_IDS = {
    "elig": "fca_eligibility",
    "terr": "territory",
    "llim": "lending_limit",
    "brr": "fca_borrower_rights",
    "cev": "collateral_evaluation",
    "fzd": "flood",
}


def _monitoring_evidence(rt: Runtime, application_id: str, requests: list[str]) -> tuple[str, str]:
    required = []
    for request in requests:
        reading = determinations.current(rt.conn, "AR-07", request)
        required.append(reading.details.get("monitoring_information_required") if reading else None)
    if True in required:
        recorded = rt.conn.execute(
            "SELECT 1 FROM monitoring_information WHERE application_id = ? LIMIT 1", (application_id,)
        ).fetchone()
        if recorded is not None:
            return "local_evidence", "The local monitoring rule applies and a record exists."
        return "missing_evidence", "The local monitoring rule applies and its record is missing."
    if required and all(value is False for value in required):
        return "not_applicable", "The local Regulation B monitoring rule does not apply."
    return "missing_evidence", "The local Regulation B monitoring scope is undetermined."


def _electronic_delivery(rt: Runtime, application_id: str) -> tuple[str, str]:
    """Read agreement and delivery evidence without projecting recipients or text."""
    now = rt.clock.now()
    events = rt.conn.execute(
        "SELECT party_id, kind, occurred_at, recorded_at FROM electronic_delivery_evidence WHERE application_id=?",
        (application_id,),
    ).fetchall()
    scopes: dict[str, dict[str, datetime]] = {}
    for item in events:
        occurred, recorded = (datetime.fromisoformat(item[key]) for key in ("occurred_at", "recorded_at"))
        if occurred <= now and recorded <= now:
            scope = scopes.setdefault(item["party_id"], {})
            kind = item["kind"]
            scope[kind] = max(occurred, scope.get(kind, occurred))
    for scope in scopes.values():
        withdrawal = scope.get("withdrawal")
        if withdrawal is not None and ("agreement" not in scope or withdrawal >= scope["agreement"]):
            return "review_required", "An electronic agreement was withdrawn. Review any later delivery."
    sent = rt.conn.execute(
        "SELECT c.sent_at, c.received_at, c.receipt_basis, EXISTS (SELECT 1 FROM communication_electronic_evidence l "
        "WHERE l.communication_id=c.communication_id) AS linked "
        "FROM communication c WHERE c.application_id=? AND c.method='electronic'",
        (application_id,),
    ).fetchall()
    delivered = [row for row in sent if datetime.fromisoformat(row["sent_at"]) <= now]
    if not delivered:
        if scopes:
            return "missing_evidence", "Electronic evidence is recorded. No electronic notice is recorded yet."
        return "review_only", "No electronic agreement or delivery is recorded."
    if any(
        not row["linked"]
        or row["receipt_basis"] != "actual"
        or row["received_at"] is None
        or datetime.fromisoformat(row["received_at"]) > now
        for row in delivered
    ):
        return "missing_evidence", "An electronic notice lacks linked evidence or a recorded actual receipt."
    return "local_evidence", "Electronic deliveries have linked evidence and recorded actual receipts."


def _directory_mark(mark: RegimeStatus | None) -> tuple[str, str]:
    if mark is None or not mark.reasons:
        return "missing_evidence", "No local rule or deadline evidence is available."
    if mark.mark in {OUT_OF_COMPLIANCE, ATTENTION}:
        return "review_required", "At least one local rule or deadline needs review."
    if mark.mark == NOT_APPLICABLE:
        return "not_applicable", "The local rules or deadlines exclude this application."
    return "local_evidence", "Local evidence is available for the duties that LOS reads."


def suite_directory(
    rt: Runtime, application_id: str, known: list[Regime], legacy: list[RegimeStatus]
) -> dict[str, Any]:
    """Project current local evidence onto the released 18-domain directory."""
    from los.review.contract import ResponseError, _wire

    try:
        _, documents, _ = _wire()
        directory = documents["contracts/directory.json"]
    except (OSError, KeyError, ValueError, ResponseError):
        return {"status": "unavailable", "domains": [], "auditor": None}
    local = {regime.regime_id: regime for regime in known}
    marks = {item.regime_id: item for item in legacy}
    app = _Application(rt, application_id)
    common = local["reg_z_trid"]
    marks["atr"] = app.status(replace(common, rules=("AR-22",), deadlines=()))
    marks["trid"] = app.status(replace(common, rules=("AR-03", "AR-04")))
    # AR-07's combined flag also carries monitoring. The equity row reads
    # its own deadlines and decision rules; monitoring has its own row.
    marks["ecoa"] = app.status(replace(local["ecoa"], rules=("AR-06", "G-03")))
    stage = status_of(rt, application_id)
    evidence = {
        "esign": _electronic_delivery(rt, application_id),
        "vmi": _monitoring_evidence(rt, application_id, app.requests),
    }
    rows = []
    for domain in directory["domains"]:
        key = domain["key"]
        state, reason = evidence.get(key) or _directory_mark(marks.get(_SUITE_LOCAL_IDS.get(key, key)))
        rows.append({**domain, "stage": stage, "state": state, "reason": reason})
    return {"status": "available", "domains": rows, "auditor": {**directory["auditor"], "state": "review_only"}}
