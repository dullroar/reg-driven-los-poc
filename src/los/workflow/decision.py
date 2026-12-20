"""The credit decision: delegated authority, exceptions and separation of duties.

Specification 3.11, 6.1 (WF-3) and section 10 (IC-1, IC-2). `record_decision` is the one way to write a
credit decision. Nothing else in the product writes a `credit_decision` row.

Risk rating scale (PD scale): the integers 1 (best) to 14 (worst). A delegation has a weakest risk rating:
the largest number that the role can approve. A rating of 9 is inside a weakest rating of 10 and outside 8.
The current catalog supplies the permitted decision grades.

Shapes of the inputs:

- `standards`: one dict for each standard: `standard`, `measured`, `threshold`, `met` (a bool).
- `exceptions`: one dict for each standard that is not met: `standard`, `compensating_factors`, `approved_by`.
- `counteroffer_terms` and `approved_terms`: `{credit_request_id: {field: value}}`. The fields are those of
  `los.workflow.terms.FIELDS`. A field that is not given comes from the facts of the credit request.
"""

from __future__ import annotations

import contextlib
import csv
import importlib
import json
from collections.abc import Iterable, Mapping
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from functools import wraps
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.controls import ENTER_FACTS_VS_APPROVE, ORDER_VALUATION_VS_DECIDE, check_duty_pair, who_entered
from los.db.connection import transaction
from los.db.loader import reference_loader
from los.errors import ControlError, FactError, WorkflowError
from los.rules import determinations
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.spec import implements
from los.types import money, new_id
from los.workflow.events import events_of, record_event
from los.workflow.states import allowed_next, state_for_decision, status_of, transition
from los.workflow.terms import FIELDS, _text, record_terms

DECISION_EVENT = "EV-10"
DECISION_GATE = "G-03"
DECISION_SOURCE = "staff_observed"
DECISIONS = ("approve", "approve_reduced", "counteroffer", "deny")
ADVERSE_STATES = ("denied", "counter_offered")
RATING_RANGE = range(1, 15)
DENIAL_REASON_SET = "DenialReason"

_AMOUNT_FACTS = ("note_amount", "commitment_amount", "approved_amount", "requested_amount")


@reference_loader("delegations.csv")
def _load_delegations(conn: Any, path: Path) -> None:
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            conn.execute(
                "INSERT OR REPLACE INTO delegation (delegation_id, role, user_id, max_exposure, weakest_risk_rating,"
                " can_approve_exceptions, effective_from, effective_to, spec_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    row["delegation_id"],
                    row["role"],
                    row["user_id"],
                    format(money(row["max_exposure"]), "f"),
                    int(row["weakest_risk_rating"]),
                    1 if row["can_approve_exceptions"].strip().lower() == "true" else 0,
                    row["effective_from"],
                    row["effective_to"],
                    row["spec_id"],
                ),
            )


# -- the inputs -----------------------------------------------------------------------------------


def _roles_of(rt: Runtime, user_id: str) -> list[str]:
    row = rt.conn.execute("SELECT roles FROM app_user WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        raise ControlError(f"The user '{user_id}' is not a known user.", spec_ids=("IC-1",))
    return list(json.loads(row["roles"]))


def _request_ids(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,))
    return [row["id"] for row in rows.fetchall()]


def _fact_value(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    fact = rt.store.get(entity, entity_id, attribute)
    return None if fact is None else fact.value


def _loan_amount(rt: Runtime, credit_request_id: str) -> Decimal:
    """The amount of the latest stage that has a fact (the same order as the AR-15 rule)."""
    for attribute in _AMOUNT_FACTS:
        value = _fact_value(rt, "credit_request", credit_request_id, attribute)
        if value is not None:
            return Decimal(value)
    return Decimal(0)


def _term_defaults(rt: Runtime, credit_request_id: str) -> dict[str, Any]:
    """The term fields that the facts give. A field with no fact is absent."""
    terms: dict[str, Any] = {}
    amount = _fact_value(rt, "credit_request", credit_request_id, "approved_amount")
    if amount is None:
        amount = _fact_value(rt, "credit_request", credit_request_id, "requested_amount")
    if amount is not None:
        terms["amount"] = amount
    for name in ("maturity_date", "first_payment_date", "payment_frequency"):
        value = _fact_value(rt, "credit_request", credit_request_id, name)
        if value is not None:
            terms[name] = value
    row = rt.conn.execute(
        "SELECT id FROM pricing_terms WHERE credit_request_id = ? ORDER BY rowid LIMIT 1", (credit_request_id,)
    ).fetchone()
    if row is not None:
        note_rate = _fact_value(rt, "pricing_terms", row["id"], "note_rate")
        basis = _fact_value(rt, "pricing_terms", row["id"], "accrual_basis")
        if note_rate is not None:
            terms["rate"] = note_rate
        if basis is not None:
            terms["accrual_basis"] = basis
    return terms


def _overrides(source: Mapping[str, Mapping[str, Any]] | None, request_ids: list[str], name: str) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for credit_request_id, terms in (source or {}).items():
        if credit_request_id not in request_ids:
            raise FactError(f"{name}: the credit request '{credit_request_id}' is not in the application.")
        unknown = sorted(set(terms) - set(FIELDS))
        if unknown:
            raise FactError(f"{name}: unknown term fields: {', '.join(unknown)}.")
        result[credit_request_id] = dict(terms)
    return result


def _exposure(rt: Runtime, application_id: str, amounts: Mapping[str, Decimal]) -> Decimal:
    """The sum of the loan amounts of the application, or `borrower_total` of the AR-15 determination if larger."""
    total = Decimal(0)
    for credit_request_id in _request_ids(rt, application_id):
        total += amounts.get(credit_request_id, _loan_amount(rt, credit_request_id))
    found = determinations.current(rt.conn, "AR-15", application_id)
    if found is not None:
        with contextlib.suppress(KeyError, InvalidOperation):
            total = max(total, Decimal(str(found.details["borrower_total"])))
    return total


# -- the gate -------------------------------------------------------------------------------------


class _GateControlError(ControlError):
    """Retain the exact gate result that caused a decision refusal."""

    def __init__(self, result: Any) -> None:
        texts = [str(getattr(b, "text", b)) for b in getattr(result, "blockers", ())]
        super().__init__(f"The decision gate {DECISION_GATE} blocks: {'; '.join(texts)}", spec_ids=("G-03",))
        self.gate_result = result


def _gate_result(rt: Runtime, application_id: str, decision: str, proposed_terms=None) -> Any:
    try:
        module = importlib.import_module("los.workflow.gates")
    except ModuleNotFoundError as error:
        if (error.name or "").startswith("los.workflow.gates"):
            return None
        raise
    registry = getattr(module, "GATES", None)
    entry = registry.get(DECISION_GATE) if isinstance(registry, dict) else None
    function = entry if callable(entry) else getattr(entry, "function", None)
    if function is None:
        return None
    return function(rt, application_id, decision=decision, proposed_terms=proposed_terms)


def _gate_blockers(rt: Runtime, application_id: str, decision: str, proposed_terms=None) -> list[str]:
    """Compatibility view of the decision gate's blocker text."""
    result = _gate_result(rt, application_id, decision, proposed_terms)
    if result is None or getattr(result, "passed", True):
        return []
    return [str(getattr(b, "text", b)) for b in getattr(result, "blockers", ())] or ["The gate G-03 blocks."]


# -- the controls ---------------------------------------------------------------------------------


@implements("CD-1")
def _check_standards(
    rt: Runtime,
    standards: list[dict[str, Any]],
    exceptions: list[dict[str, Any]],
    exposure: Decimal,
    rating: int,
    *,
    offers_credit: bool,
) -> None:
    """An offer of credit needs an exception for each standard that is not met (CD-1).

    An exception needs compensating factors and an approver. A denial needs no exception (specification 7.3,
    "G-03 for a denial"). For each decision, the form of the results is checked, and the approver of each
    exception that the call gives must have the authority.
    """
    for item in standards:
        if "standard" not in item or not isinstance(item.get("met"), bool):
            raise FactError("A standard result needs 'standard' and 'met' (true or false).")
    for item in standards:
        if item["met"] or not offers_credit:
            continue
        name = item["standard"]
        matching = [e for e in exceptions if e.get("standard") == name]
        if not any(str(e.get("compensating_factors", "")).strip() and e.get("approved_by") for e in matching):
            raise ControlError(
                f"The standard '{name}' is not met. An exception with compensating factors and an approver is needed.",
                spec_ids=("CD-1",),
            )
    for item in exceptions:
        approver = item.get("approved_by")
        if approver and _find_delegation(rt, approver, exposure, rating, exceptions=True) is None:
            raise ControlError(
                f"The user {approver} has no delegated authority to approve an exception at this exposure.",
                spec_ids=("CD-1", "IC-1"),
            )


def _application_users(rt: Runtime, application_id: str) -> tuple[set[str], set[str]]:
    """The users that entered the financial facts, and the users that entered the valuation facts."""
    statements = [
        row[0]
        for row in rt.conn.execute(
            "SELECT id FROM financial_statement WHERE party_id IN "
            "(SELECT party_id FROM application_party WHERE application_id = ?)",
            (application_id,),
        ).fetchall()
    ]
    income_lines: list[str] = []
    for statement_id in statements:
        rows = rt.conn.execute("SELECT id FROM income_line WHERE financial_statement_id = ?", (statement_id,))
        income_lines.extend(row[0] for row in rows.fetchall())
    valuations = [
        row[0]
        for row in rt.conn.execute(
            "SELECT id FROM valuation WHERE collateral_id IN (SELECT collateral_id FROM collateral_link WHERE "
            "credit_request_id IN (SELECT id FROM credit_request WHERE application_id = ?))",
            (application_id,),
        ).fetchall()
    ]
    financial = who_entered(rt, "financial_statement", statements) | who_entered(rt, "income_line", income_lines)
    return financial, who_entered(rt, "valuation", valuations)


@implements("IC-2", "CD-2", "200")
def _check_separation(rt: Runtime, application_id: str, decider: str) -> None:
    financial, valuation = _application_users(rt, application_id)
    check_duty_pair(rt, application_id, ENTER_FACTS_VS_APPROVE, financial, decider)
    check_duty_pair(rt, application_id, ORDER_VALUATION_VS_DECIDE, valuation, decider)


def _checked_role_wide(rt: Runtime, row, on: date):
    """Restrict role-wide authority with the selected institutional table."""
    if row["user_id"]:
        return dict(row)
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource

    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), on)
    if ctx.binding_status() == "legacy":
        return dict(row)
    if ctx.binding_status() != "matched":
        return None
    selected = ctx.setting(
        "policy.native.role_wide_delegations", unit="none", selector="recorded_date", value_type="table"
    )
    try:
        entries = [item for item in selected.value if item["delegation_id"] == row["delegation_id"]]
        if len(entries) != 1:
            return None
        item = entries[0]
        if item["actor_scope"] != "role_wide" or item["role"] != row["role"]:
            return None
        if item["can_approve_exceptions"] not in ("true", "false"):
            return None
        maximum = Decimal(item["max_exposure"])
        grade = int(item["weakest_risk_rating"])
        if not maximum.is_finite() or maximum < 0 or not 1 <= grade <= 14:
            return None
        start, end = item["native_effective_from"], item["native_effective_to"]
        if (start and date.fromisoformat(start) > on) or (end and date.fromisoformat(end) < on):
            return None
        result = dict(row)
        result["max_exposure"] = str(min(maximum, Decimal(row["max_exposure"])))
        result["weakest_risk_rating"] = min(grade, row["weakest_risk_rating"])
        result["can_approve_exceptions"] = (
            bool(row["can_approve_exceptions"]) and item["can_approve_exceptions"] == "true"
        )
        return result
    except (AttributeError, KeyError, TypeError, ValueError, InvalidOperation):
        return None


def _eligible_delegations(rt: Runtime, user_id: str, rating: int, *, exceptions: bool) -> list[dict[str, Any]]:
    """Delegations matching the actor and all conditions other than exposure."""
    roles = _roles_of(rt, user_id)
    today = rt.clock.now().date().isoformat()
    approved_grades = {c.code for c in rt.catalog.codes("credit_decision.risk_rating")}
    rows = rt.conn.execute("SELECT * FROM delegation").fetchall()
    rows = [checked for row in rows if (checked := _checked_role_wide(rt, row, rt.clock.today())) is not None]
    return [
        dict(row)
        for row in rows
        if row["role"] in roles
        and row["user_id"] in ("", user_id)
        and (not row["effective_from"] or row["effective_from"] <= today)
        and (not row["effective_to"] or today <= row["effective_to"])
        and str(row["weakest_risk_rating"]) in approved_grades
        and row["weakest_risk_rating"] >= rating
        and (row["can_approve_exceptions"] == 1 or not exceptions)
    ]


def _find_delegation(
    rt: Runtime, user_id: str, exposure: Decimal, rating: int, *, exceptions: bool
) -> dict[str, Any] | None:
    """The smallest matching delegation that also covers the exposure."""
    fitting = [
        row
        for row in _eligible_delegations(rt, user_id, rating, exceptions=exceptions)
        if Decimal(row["max_exposure"]) >= exposure
    ]
    if not fitting:
        return None
    return min(fitting, key=lambda r: (Decimal(r["max_exposure"]), r["delegation_id"]))


@implements("IC-1", "199")
def _authority(rt: Runtime, decider: str, exposure: Decimal, rating: int, has_exceptions: bool) -> dict[str, Any]:
    row = _find_delegation(rt, decider, exposure, rating, exceptions=has_exceptions)
    if row is None:
        message = (
            f"The user {decider} has no delegated authority for the exposure {exposure:,.2f} USD, "
            f"the risk rating {rating} and {'with' if has_exceptions else 'no'} exceptions."
        )
        eligible = _eligible_delegations(rt, decider, rating, exceptions=has_exceptions)
        if eligible:
            limit = max(Decimal(item["max_exposure"]) for item in eligible)
            message += f" The highest applicable exposure limit is {limit:,.2f} USD."
            users = rt.conn.execute("SELECT user_id FROM app_user WHERE user_id != ?", (decider,)).fetchall()
            for user in users:
                other = _find_delegation(rt, user["user_id"], exposure, rating, exceptions=has_exceptions)
                if other is not None and other["role"] == "approver":
                    message += " Ask an approver with suitable delegated authority to decide."
                    break
            else:
                message += " Ask a person with suitable delegated authority to review the decision."
        raise ControlError(message, spec_ids=("IC-1", "199"))
    return row


# -- the decision ---------------------------------------------------------------------------------


def _reasons(rt: Runtime, reasons: Iterable[str]) -> list[dict[str, Any]]:
    ranked = list(reasons)
    for code in ranked:
        if not rt.catalog.has_code(DENIAL_REASON_SET, code):
            raise FactError(f"'{code}' is not a code of the code set {DENIAL_REASON_SET}.")
    if len(set(ranked)) != len(ranked):
        raise FactError("A reason can be named only once.")
    return [{"rank": rank, "code": code} for rank, code in enumerate(ranked, start=1)]


@implements("173", "AR-17")
def _reports_used(
    rt: Runtime, application_id: str, report_ids: Iterable[str], score_use: Mapping[str, Any] | None
) -> list[dict[str, Any]]:
    """Validate report use and separate complete declarations of score use."""
    named = list(report_ids)
    if not all(isinstance(report_id, str) for report_id in named):
        raise FactError("Give each credit report by its ID.", field="credit_report_ids")
    if len(set(named)) != len(named):
        raise FactError("A credit report can be named only once.", field="credit_report_ids")
    used: list[dict[str, Any]] = []
    if score_use is not None and not isinstance(score_use, Mapping):
        raise FactError("Give score use by report ID.", field="credit_score_ids_by_report")
    declarations = score_use or {}
    if any(not isinstance(report_id, str) for report_id in declarations):
        raise FactError("Give each report by its ID.", field="credit_score_ids_by_report")
    for report_id in dict.fromkeys([*named, *declarations]):
        found = rt.conn.execute(
            "SELECT 1 FROM credit_report WHERE id = ? AND party_id IN "
            "(SELECT party_id FROM application_party WHERE application_id = ?)",
            (report_id, application_id),
        ).fetchone()
        if found is None:
            raise FactError(
                f"The credit report '{report_id}' is not a report of a party of the application.",
                field="credit_report_ids",
            )
        item: dict[str, Any] = {
            "credit_report_id": report_id,
            "credit_score_ids": [],
            "report_use_named": report_id in named,
        }
        if report_id in declarations:
            scores = declarations[report_id]
            if (
                not isinstance(scores, list)
                or any(not isinstance(score, str) for score in scores)
                or len(set(scores)) != len(scores)
            ):
                raise FactError("Give distinct score IDs in a list.", field="credit_score_ids_by_report")
            for score in scores:
                if (
                    rt.conn.execute(
                        "SELECT 1 FROM credit_score WHERE id = ? AND credit_report_id = ?", (score, report_id)
                    ).fetchone()
                    is None
                ):
                    raise FactError("The score does not belong to the report.", field="credit_score_ids_by_report")
            item.update(credit_score_ids=scores, score_use_complete=True)
        used.append(item)
    return used


def _has_named_reports(rt: Runtime, application_id: str) -> bool:
    rows = rt.conn.execute("SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)).fetchall()
    return any(_fact_value(rt, "credit_decision", row["id"], "credit_reports_used") for row in rows)


def _approved_terms(
    rt: Runtime, request_ids: list[str], overrides: Mapping[str, Mapping[str, Any]]
) -> dict[str, dict[str, Any]]:
    """The term set of each credit request: the facts, then the overrides. A missing field is an error."""
    result: dict[str, dict[str, Any]] = {}
    for credit_request_id in request_ids:
        terms = {**_term_defaults(rt, credit_request_id), **overrides.get(credit_request_id, {})}
        missing = [f for f in FIELDS if terms.get(f) in (None, "")]
        if missing:
            raise FactError(f"The approved terms of {credit_request_id} miss: {', '.join(missing)}.")
        result[credit_request_id] = terms
    return result


def normalize_proposed_terms(terms):
    """Canonicalize the complete economic fields; missing or invalid evidence remains unknown."""
    if not isinstance(terms, Mapping) or not terms:
        return None
    try:
        return (
            {
                request: {field: _text(field, values[field]) for field in FIELDS}
                for request, values in terms.items()
                if isinstance(request, str) and isinstance(values, Mapping)
            }
            if all(
                isinstance(v, Mapping) and all(k in v and v[k] not in (None, "") for k in FIELDS)
                for v in terms.values()
            )
            else None
        )
    except (FactError, ValueError, TypeError, ArithmeticError):
        return None


def proposed_decision_terms(
    rt, application_id, decision, approved_terms=None, counteroffer_terms=None, applicant_requested_lower_amount=False
):
    """Build the same terms destined for recording; absence is not a complete proposal."""
    state = state_for_decision(decision, applicant_requested_lower_amount, rt=rt)
    if state not in ("approved", "counter_offered"):
        return None
    ids = _request_ids(rt, application_id)
    try:
        approved = _overrides(approved_terms, ids, "approved_terms")
        counter = _overrides(counteroffer_terms, ids, "counteroffer_terms")
        overrides = {**approved, **counter} if state == "approved" else counter
        if state == "counter_offered" and not counter:
            return None
        return normalize_proposed_terms(_approved_terms(rt, ids, overrides))
    except (FactError, TypeError, ValueError):
        return None


def _atomic_decision(function):
    @wraps(function)
    def wrapped(rt, *args, **kwargs):
        with transaction(rt.conn):
            return function(rt, *args, **kwargs)

    return wrapped


def _dti_used(rt, application_id, requests, declaration, proposal):
    """Capture the ratio attached to this decision and its evidence version."""
    if declaration is None:
        return {}
    if not isinstance(declaration, Mapping) or not declaration.keys() <= set(requests):
        raise FactError("Identify the application's credit requests for debt-to-income reliance.", field="dti_reliance")
    from los.services.dti import preview

    used = {}
    for request, calculation_id in declaration.items():
        if calculation_id is None:
            used[request] = {"used": False}
            continue
        calculation = preview(rt, application_id, request)
        if (
            type(calculation_id) is not int
            or calculation.get("status") != "complete"
            or calculation.get("calculation_id") != calculation_id
        ):
            raise FactError("Select a current completed debt-to-income calculation.", field="dti_reliance")
        terms = (proposal or {}).get(request)
        if terms is not None:
            basis = calculation["payment_basis"]
            try:
                first = date.fromisoformat(terms["first_payment_date"])
                maturity = date.fromisoformat(terms["maturity_date"])
                months = (maturity.year - first.year) * 12 + maturity.month - first.month + 1
                matches = (
                    Decimal(basis["principal"]) == Decimal(terms["amount"])
                    and Decimal(basis["introductory_rate"]) * 100 == Decimal(terms["rate"])
                    and int(basis["term_months"]) == months
                    and terms["payment_frequency"] == "monthly"
                )
            except (InvalidOperation, KeyError, TypeError, ValueError):
                matches = False
            if not matches:
                raise FactError("Recalculate debt-to-income for the proposed loan terms.", field="dti_reliance")
        used[request] = {
            "used": True,
            "calculation_id": calculation_id,
            "percent": str(calculation["dti_percent"]),
        }
    return used


def decision_dti_reliance(rt, application_id, decision_id):
    """Read only the reliance captured with this immutable decision event."""
    matches = [
        event
        for event in events_of(rt, application_id, DECISION_EVENT)
        if event.payload.get("decision_id") == decision_id
    ]
    value = matches[0].payload.get("dti_reliance") if len(matches) == 1 else None
    return value if isinstance(value, dict) else {}


@implements("CD-1", "IC-1", "199")
@_atomic_decision
def record_decision(
    rt: Runtime,
    application_id: str,
    decision: str,
    *,
    by: str,
    risk_rating: int,
    adverse_reasons: Iterable[str] = (),
    standards: Iterable[Mapping[str, Any]] = (),
    exceptions: Iterable[Mapping[str, Any]] = (),
    counteroffer_terms: Mapping[str, Mapping[str, Any]] | None = None,
    counteroffer_expires_at: date | None = None,
    applicant_requested_lower_amount: bool = False,
    approved_terms: Mapping[str, Mapping[str, Any]] | None = None,
    credit_report_ids: Iterable[str] = (),
    credit_score_ids_by_report: Mapping[str, Any] | None = None,
    decision_basis: str = "judgmental",
    credit_narrative: str | None = None,
    narrative_author: str | None = None,
    dti_reliance: Mapping[str, int | None] | None = None,
) -> str:
    """Record a credit decision. Return the `decision_id`. Every check runs before the first write.

    Order: the gate G-03 (when registered), CD-1 (offers of credit only), IC-2, IC-1, the reasons, then the writes: the
    `credit_decision` facts, the approved terms, the event EV-10 and the transition.
    `approved_terms` adds term fields that the facts do not give (for example `payment_amount`).
    `credit_report_ids` are reports that the decision used. `credit_score_ids_by_report` declares the complete
    list of scores used from each report; an empty list declares that no score was used. A score declaration
    alone does not say that the report was used. Named reports get `used_in_decision` and the rules run again.
    `decision_basis` and `credit_narrative` are stored. The check of a `scored` decision is in the service
    `los.services.decision.decide`. A narrative is not a condition of the decision.
    """
    if rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise WorkflowError(f"The application '{application_id}' does not exist.")
    if not by:
        raise ControlError("Say who decided (by).", spec_ids=("IC-1",))
    if type(risk_rating) is not int or str(risk_rating) not in {
        code.code for code in rt.catalog.codes("credit_decision.risk_rating")
    }:
        raise FactError("The risk rating must be an integer in the decision grade catalog.")
    state = state_for_decision(decision, applicant_requested_lower_amount, rt=rt)
    status = status_of(rt, application_id)
    if state not in allowed_next(status):
        raise WorkflowError(f"The state '{status}' does not go to '{state}'.")
    request_ids = _request_ids(rt, application_id)
    standard_list = [dict(s) for s in standards]
    exception_list = [dict(e) for e in exceptions]
    counter = _overrides(counteroffer_terms, request_ids, "counteroffer_terms")
    approved = _overrides(approved_terms, request_ids, "approved_terms")
    reports_used = _reports_used(rt, application_id, credit_report_ids, credit_score_ids_by_report)

    # (1) the decision gate
    proposal = proposed_decision_terms(
        rt, application_id, decision, approved_terms, counteroffer_terms, applicant_requested_lower_amount
    )
    gate_result = _gate_result(rt, application_id, decision, proposal)
    if gate_result is not None and not getattr(gate_result, "passed", True):
        raise _GateControlError(gate_result)
    joint_exception_id = None
    if decision != "deny":
        from los.workflow.gates.g01_g04 import joint_offer_exception

        _, joint_exception_id = joint_offer_exception(rt, application_id)

    # the amounts that this decision sets
    overrides = {**approved, **counter} if state == "approved" else counter if state == "counter_offered" else {}
    overrides = {k: v for k, v in overrides.items() if "amount" in v}
    amounts = {k: money(v["amount"]) for k, v in overrides.items()}
    exposure = _exposure(rt, application_id, amounts)

    # (2) CD-1, (3) IC-2, (4) IC-1
    _check_standards(rt, standard_list, exception_list, exposure, risk_rating, offers_credit=state != "denied")
    _check_separation(rt, application_id, by)
    basis = _authority(rt, by, exposure, risk_rating, bool(exception_list))

    # (5) the reasons and the counteroffer
    reasons: list[dict[str, Any]] = []
    if state in ADVERSE_STATES:
        reasons = _reasons(rt, adverse_reasons)
        if not reasons:
            raise ControlError("A denial or a counteroffer needs one or more reasons.", spec_ids=("022",))
    if state == "counter_offered" and (not counter or counteroffer_expires_at is None):
        raise FactError("A counteroffer needs terms and an expiry date.")
    terms_by_request: dict[str, dict[str, Any]] = {}
    if state == "approved":
        terms_by_request = _approved_terms(rt, request_ids, {**approved, **counter})

    dti_used = _dti_used(rt, application_id, request_ids, dti_reliance, proposal)
    from los.services.atr import act_evidence

    atr_evidence = act_evidence(rt, request_ids) if state != "denied" else {}

    # (6) the credit_decision entity and its facts
    decision_id = new_id()
    now = rt.clock.now()
    rt.conn.execute(
        "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        (decision_id, application_id, now.isoformat(), by),
    )

    def put(attribute: str, value: Any) -> None:
        rt.store.set("credit_decision", decision_id, attribute, value, source=DECISION_SOURCE, collected_by=by)

    put("decision", decision)
    put("decided_at", now)
    put("decided_by", [by])
    put("authority_basis", basis["delegation_id"])
    put("decision_basis", decision_basis)
    if credit_narrative:
        rt.store.set(
            "credit_decision",
            decision_id,
            "credit_narrative",
            credit_narrative,
            source=DECISION_SOURCE,
            collected_by=narrative_author or by,
        )
    put("risk_rating", str(risk_rating))
    if standard_list:
        put("underwriting_standard_results", standard_list)
    if exception_list:
        put("exceptions", exception_list)
    if reasons:
        put("adverse_reasons", reasons)
    if state == "counter_offered":
        put("counteroffer_terms", counter)
        put("counteroffer_expires_at", counteroffer_expires_at)

    # The reports that the decision used. A later decision that names none also changes what AR-17 reads,
    # when an earlier decision named reports.
    run_again = bool(reports_used) or _has_named_reports(rt, application_id)
    if reports_used:
        put("credit_reports_used", reports_used)
        for item in reports_used:
            if not item["report_use_named"]:
                continue
            report_id = item["credit_report_id"]
            if _fact_value(rt, "credit_report", report_id, "used_in_decision") is not True:
                rt.store.set(
                    "credit_report",
                    report_id,
                    "used_in_decision",
                    True,
                    source=DECISION_SOURCE,
                    collected_by=by,
                    change_reason=f"used in the credit decision {decision_id}",
                )
    if run_again:
        run_rules(rt, application_id, by=by)

    # approved terms
    for credit_request_id, terms in terms_by_request.items():
        record_terms(rt, credit_request_id, "approved", terms, by=by)
        rt.store.set(
            "credit_request",
            credit_request_id,
            "approved_amount",
            terms["amount"],
            source=DECISION_SOURCE,
            collected_by=by,
            change_reason=f"approved by the credit decision {decision_id}",
        )

    # (7) EV-10 and (8) the transition
    from los.deadlines.fca_notice_evidence import required_notice_recipients

    record_event(
        rt,
        application_id,
        DECISION_EVENT,
        by=by,
        occurred_at=now,
        payload={
            "decision_id": decision_id,
            "decision": decision,
            "state": state,
            "risk_rating": risk_rating,
            "exposure": format(exposure, "f"),
            "authority_basis": basis["delegation_id"],
            "exceptions": bool(exception_list),
            "approved_request_ids": sorted(terms_by_request),
            "affected_request_ids": sorted(request_ids),
            "primary_applicant_ids": required_notice_recipients(rt, application_id),
            **({"dti_reliance": dti_used} if dti_used else {}),
            **({"atr_evidence": atr_evidence} if atr_evidence else {}),
            **({"joint_intent_demo_override_id": joint_exception_id} if joint_exception_id is not None else {}),
        },
    )
    transition(rt, application_id, state, by=by, reason=f"credit decision {decision_id}: {decision}")
    return decision_id


@implements("IC-1", "199")
def decisions_without_delegation(rt: Runtime) -> list[str]:
    """The IDs of the decisions with no valid delegation row. The IC-1 test query: zero rows is the goal.

    A decision is listed when it has no `authority_basis`, the row does not exist, the row is not a row of
    a role of the decider, or the exposure or the risk rating of the event EV-10 is outside the row.
    """
    problems: list[str] = []
    rows = rt.conn.execute("SELECT id, application_id FROM credit_decision ORDER BY rowid").fetchall()
    for row in rows:
        decision_id = row["id"]
        basis = _fact_value(rt, "credit_decision", decision_id, "authority_basis")
        deciders = _fact_value(rt, "credit_decision", decision_id, "decided_by") or []
        delegation = (
            rt.conn.execute("SELECT * FROM delegation WHERE delegation_id = ?", (basis,)).fetchone() if basis else None
        )
        try:
            matching = [
                e
                for e in events_of(rt, row["application_id"], DECISION_EVENT)
                if isinstance(e.payload, dict) and e.payload.get("decision_id") == decision_id
            ]
            if delegation is None or len(matching) != 1 or not isinstance(deciders, list) or len(deciders) != 1:
                raise ValueError("missing or ambiguous evidence")
            event = matching[0]
            user = deciders[0]
            payload = event.payload
            decided_at = _fact_value(rt, "credit_decision", decision_id, "decided_at")
            decision = _fact_value(rt, "credit_decision", decision_id, "decision")
            rating = _fact_value(rt, "credit_decision", decision_id, "risk_rating")
            amount = Decimal(str(payload["exposure"]))
            event_rating = payload["risk_rating"]
            exception_flag = payload["exceptions"]
            exceptions = _fact_value(rt, "credit_decision", decision_id, "exceptions")
            if (
                not isinstance(user, str)
                or not user
                or event.recorded_by != user
                or not isinstance(decided_at, datetime)
                or decided_at != event.occurred_at
                or payload.get("authority_basis") != basis
                or payload.get("decision") != decision
                or type(event_rating) is not int
                or str(event_rating) != str(rating)
                or not 1 <= event_rating <= 14
                or type(exception_flag) is not bool
                or (exceptions is not None and not isinstance(exceptions, list))
                or exception_flag != bool(exceptions)
                or not amount.is_finite()
                or amount < 0
            ):
                raise ValueError("inconsistent decision evidence")
            decision_day = event.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
            delegation = _checked_role_wide(rt, delegation, date.fromisoformat(decision_day))
            if delegation is None:
                raise ValueError("unverified role-wide delegation")
            user_row = rt.conn.execute("SELECT roles FROM app_user WHERE user_id = ?", (user,)).fetchone()
            roles = json.loads(user_row["roles"]) if user_row else []
            within = (
                delegation["role"] in roles
                and delegation["user_id"] in ("", user)
                and (not delegation["effective_from"] or delegation["effective_from"] <= decision_day)
                and (not delegation["effective_to"] or decision_day <= delegation["effective_to"])
                and Decimal(delegation["max_exposure"]) >= amount
                and delegation["weakest_risk_rating"] >= event_rating
                and (delegation["can_approve_exceptions"] == 1 or not exception_flag)
            )
        except (KeyError, TypeError, ValueError, InvalidOperation, OverflowError):
            within = False
        if not within:
            problems.append(decision_id)
    return problems
