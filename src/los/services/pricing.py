"""Pricing: store the pricing terms, record the rate-set event and derive the APR, the APOR, the spread and the EIR.

Specification Part II section 3.7, requirements 049 to 052 and 093. The derived values come from `los.calc`
and have the source `system_derived`. The finance charge rules are simplified: see the issue
`docs/spec/issues/c16-services-intake-finance-charge-simplified.md`.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from types import SimpleNamespace
from typing import Any

from los.calc.apor import lookup_apor, rate_spread
from los.calc.apr import amount_financed, apr, dated_apr
from los.calc.cashflow import payment_schedule
from los.calc.eir import effective_interest_rate
from los.calc.loan_calculations import (
    FeeEvidence,
    RatePeriod,
    amortize_rate_path,
    classify_finance_charge,
    loan_calculations,
    payment_path,
    projected_payment,
)
from los.db.connection import transaction
from los.errors import FactError
from los.facts import Fact
from los.rules import determinations
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.services.facts import application_of, create_row, record_facts
from los.spec import implements
from los.workflow.events import record_event

OBSERVED = "staff_observed"
DERIVED = "system_derived"
DERIVED_STATUS = "derived"

PAYMENTS_PER_YEAR = {"monthly": 12, "quarterly": 4, "semiannual": 2, "annual": 1}

# {paid_to_category: (finance_charge, origination_charge_for_eir)}. A fee paid to the creditor for making the
# loan is both. A fee paid to an affiliate is a finance charge but not an origination charge. A fee paid to a third
# party is neither (an appraisal, a credit report, a title or a recording fee). A fee that the seller or the
# lender pays is not a finance charge of the borrower.
FEE_FLAGS: dict[str, tuple[bool, bool]] = {
    "creditor": (True, True),
    "affiliate": (True, False),
    "third_party": (False, False),
}
BORROWER_PAYER = "applicant"


def _principal(facts: Mapping[str, Fact]) -> Decimal | None:
    for name in ("note_amount", "approved_amount", "requested_amount"):
        if name in facts:
            return Decimal(facts[name].value)
    return None


def _request_facts(rt: Runtime, credit_request_id: str) -> dict[str, Fact]:
    return rt.store.current("credit_request", credit_request_id)


def _terms_id(rt: Runtime, credit_request_id: str) -> str | None:
    rows = _rows(rt, "pricing_terms", credit_request_id)
    if not rows:
        return None

    def key(row: str) -> tuple[bool, str, str]:
        fact = rt.store.get("pricing_terms", row, "rate_set_date")
        return (fact is not None, str(fact.value) if fact else "", row)

    return max(rows, key=key)


def _rows(rt: Runtime, entity: str, credit_request_id: str) -> list[str]:
    sql = f"SELECT id FROM {entity} WHERE credit_request_id = ? ORDER BY rowid"
    return [row[0] for row in rt.conn.execute(sql, (credit_request_id,)).fetchall()]


def _applications(rt: Runtime, credit_request_id: str) -> list[str]:
    found = application_of(rt, "credit_request", credit_request_id)
    if not found:
        raise FactError(f"The credit request '{credit_request_id}' does not exist.")
    return found


def has_dated_apr_schedule(rt: Runtime, credit_request_id: str) -> bool:
    """Whether the current pricing terms use dated APR evidence."""
    terms_id = _terms_id(rt, credit_request_id)
    return terms_id is not None and rt.store.get("pricing_terms", terms_id, "apr_schedule") is not None


def check_dated_fee_inventory(rt: Runtime, credit_request_id: str) -> None:
    """Reject unresolved or changed charge totals while dated evidence is on file."""
    terms_id = _terms_id(rt, credit_request_id)
    calculation = rt.store.get("pricing_terms", terms_id, "loan_calculation_result") if terms_id else None
    if calculation is not None:
        recorded_ids = set(calculation.value["input_fact_ids"])
        current_ids = {
            fact.fact_id
            for fee_id in _rows(rt, "fee", credit_request_id)
            for fact in rt.store.current("fee", fee_id).values()
        }
        if not current_ids.issubset(recorded_ids):
            raise FactError("Fee changes need an atomic loan calculation repricing workflow.")
    evidence = rt.store.get("pricing_terms", terms_id, "apr_schedule") if terms_id else None
    if evidence is None:
        return
    for fee_id in _rows(rt, "fee", credit_request_id):
        facts = rt.store.current("fee", fee_id)
        if "finance_charge" not in facts or "amount" not in facts:
            raise FactError("Dated APR requires a classified fee inventory.")
    try:
        expected = _schedule_decimal(evidence.value["prepaid_finance_charges"])
    except (KeyError, TypeError, ValueError, InvalidOperation):
        raise FactError("The dated APR prepaid charge evidence is invalid.") from None
    total = _fee_total(rt, credit_request_id, "finance_charge", prepaid_only=True)
    calc = rt.store.get("pricing_terms", terms_id, "calculation_evidence")
    if calc:
        total += _schedule_decimal(calc.value["prepaid_interest"])
    if total != expected:
        raise FactError("Finance charge changes need an atomic dated APR repricing workflow.")


def add_fee(rt: Runtime, credit_request_id: str, facts: Mapping[str, Any], *, by: str, source: str = OBSERVED) -> str:
    """Make a fee row and derive its two Bool flags. Return the fee ID."""
    applications = _applications(rt, credit_request_id)
    with transaction(rt.conn):
        fee_id = create_row(rt, "fee", by=by, parents={"credit_request_id": credit_request_id})
        record_facts(rt, "fee", fee_id, facts, by=by, source=source)
        derive_fee_flags(rt, fee_id, by=by)
        check_dated_fee_inventory(rt, credit_request_id)
        for application_id in applications:
            run_rules(rt, application_id, by=by)
    return fee_id


def add_stock_purchase(
    rt: Runtime, credit_request_id: str, facts: Mapping[str, Any], *, by: str, source: str = OBSERVED
) -> str:
    """Make a `stock_purchase` row (the borrower stock that the credit request requires). Return its ID."""
    applications = _applications(rt, credit_request_id)
    with transaction(rt.conn):
        stock_id = create_row(rt, "stock_purchase", by=by, parents={"credit_request_id": credit_request_id})
        record_facts(rt, "stock_purchase", stock_id, facts, by=by, source=source)
        for application_id in applications:
            run_rules(rt, application_id, by=by)
    return stock_id


@implements("049")
def derive_fee_flags(rt: Runtime, fee_id: str, *, by: str = "system") -> list[Fact]:
    """Derive `finance_charge` and `origination_charge_for_eir` of one fee from `FEE_FLAGS`.

    A fee with no `paid_to_category` gets no flags. Return the facts that were stored.
    """
    facts = rt.store.current("fee", fee_id)
    category = facts.get("paid_to_category")
    payer = facts.get("paid_by")
    values = {}
    if category is not None and category.value in FEE_FLAGS:
        finance, origination = FEE_FLAGS[category.value]
        if payer is not None and payer.value != BORROWER_PAYER:
            finance = origination = False
        values = {"finance_charge": finance, "origination_charge_for_eir": origination}
    if "finance_charge_evidence" not in facts:
        values["finance_charge_result"] = {
            "status": "legacy_unverified",
            "reason": "Legacy payee-based result; finance charge evidence is missing.",
        }
    if "finance_charge_evidence" in facts:
        raw = facts["finance_charge_evidence"].value
        try:
            if not isinstance(raw, dict) or "amount" not in facts or payer is None:
                raise ValueError("Fee amount, payer and evidence are required.")
            bool_fields = {
                "required_for_credit",
                "real_estate_service",
                "real_estate_transaction",
                "before_closing",
                "bona_fide",
                "reasonable",
                "retained_exclusion_supported",
                "prepaid",
            }
            for name in bool_fields:
                if name in raw and type(raw[name]) is not bool:
                    raise ValueError(f"{name} must be Boolean.")
            allowed = bool_fields | {"cash_comparable_amount", "creditor_retained", "real_estate_category"}
            if set(raw) - allowed:
                raise ValueError("Unknown finance charge evidence.")
            data = dict(raw)
            prepaid = data.pop("prepaid", None)
            for name in ("cash_comparable_amount", "creditor_retained"):
                if name in data:
                    data[name] = _schedule_decimal(data[name])
            decision = classify_finance_charge(
                FeeEvidence(amount=Decimal(facts["amount"].value), borrower_paid=payer.value == BORROWER_PAYER, **data)
            )
        except (ValueError, TypeError, InvalidOperation) as error:
            raise FactError(f"Invalid finance charge evidence: {error}") from None
        values["finance_charge_result"] = {
            "status": "supported" if decision.included_amount is not None else "incomplete",
            "prepaid": prepaid,
            "included_amount": str(decision.included_amount) if decision.included_amount is not None else None,
            "reason": decision.reason,
        }
        if decision.included_amount is None:
            if "finance_charge" in facts:
                raise FactError("Complete finance charge evidence is required to replace an existing flag.")
            values.pop("finance_charge", None)
        else:
            values["finance_charge"] = decision.included_amount > 0
    return _store_derived(rt, "fee", fee_id, values, by=by)


def _store_derived(rt: Runtime, entity: str, entity_id: str, values: Mapping[str, Any], *, by: str) -> list[Fact]:
    return record_facts(
        rt,
        entity,
        entity_id,
        values,
        by=by,
        source=DERIVED,
        verification_status=DERIVED_STATUS,
        change_reason="Derived again from changed inputs.",
    )


@implements("049")
def price(
    rt: Runtime, credit_request_id: str, terms: Mapping[str, Any], *, by: str, change_reason: str | None = None
) -> str:
    """Store the pricing terms of a credit request, record EV-09 and derive the pricing values.

    EV-09 is recorded when `rate_set_date` is set or changed. Return the ID of the `pricing_terms` row.
    `used_credit_report_id` in `terms` is the credit report that the pricing used, and `used_credit_score_id` is
    its score. The report gets `used_in_pricing`.
    """
    applications = _applications(rt, credit_request_id)
    terms = _with_report_use(rt, applications, credit_request_id, terms)
    current_id = _terms_id(rt, credit_request_id)
    current = rt.store.current("pricing_terms", current_id) if current_id else {}
    pending = {**current, **{key: SimpleNamespace(value=value) for key, value in terms.items()}}
    if "apr_schedule" in pending:
        for fee_id in _rows(rt, "fee", credit_request_id):
            fee = rt.store.current("fee", fee_id)
            if "finance_charge" not in fee or "amount" not in fee:
                raise FactError("Dated APR requires a classified fee inventory.")
        request = _request_facts(rt, credit_request_id)
        principal = _principal(request)
        if principal is None or "note_rate" not in pending or "term_months" not in request:
            raise FactError("pricing_terms.apr_schedule: current amount, rate and term are required")
        try:
            prepaid = _fee_total(rt, credit_request_id, "finance_charge", prepaid_only=True)
            combined = "calculation_evidence" in pending
            if combined:
                calc = pending["calculation_evidence"].value
                prepaid += _schedule_decimal(calc["prepaid_interest"])
                _reconcile_dated_calculation(pending["apr_schedule"].value, calc)
            _dated_schedule_apr(
                pending["apr_schedule"].value,
                principal,
                prepaid,
                pending,
                request,
                allow_signed_prepaid=combined and prepaid < 0,
            )
        except (KeyError, TypeError, ValueError, InvalidOperation) as error:
            raise FactError(f"pricing_terms.apr_schedule: {error}") from None
    with transaction(rt.conn):
        terms_id = _terms_id(rt, credit_request_id) or create_row(
            rt, "pricing_terms", by=by, parents={"credit_request_id": credit_request_id}
        )
        before = rt.store.get("pricing_terms", terms_id, "rate_set_date")
        record_facts(
            rt,
            "pricing_terms",
            terms_id,
            terms,
            by=by,
            source=OBSERVED,
            change_reason=change_reason or "Pricing changed.",
        )
        if "used_credit_report_id" in terms:
            _mark_used_in_pricing(rt, terms["used_credit_report_id"], terms_id, by)
        after = rt.store.get("pricing_terms", terms_id, "rate_set_date")
        if after is not None and (before is None or before.value != after.value):
            for application_id in applications:
                record_event(rt, application_id, "EV-09", by=by, payload={"rate_set_date": after.value.isoformat()})
        for application_id in applications:
            run_rules(rt, application_id, by=by)
        derive_pricing(rt, credit_request_id, by=by)
    return terms_id


@implements("174", "AR-18")
def _with_report_use(
    rt: Runtime, applications: list[str], credit_request_id: str, terms: Mapping[str, Any]
) -> dict[str, Any]:
    """Check the credit report and the score that the terms name, before any write. Return the terms to store.

    The report must be a report of a party of the application. The score must be a score of that report. A
    report with one score needs no score in the call. A report with more scores needs one.
    """
    result = dict(terms)
    report_id = result.get("used_credit_report_id")
    score_id = result.get("used_credit_score_id")
    if report_id is None and score_id is None:
        return result
    if report_id is None:
        terms_id = _terms_id(rt, credit_request_id)
        on_file = rt.store.get("pricing_terms", terms_id, "used_credit_report_id") if terms_id else None
        if on_file is None:
            raise _refused("used_credit_score_id", "Give the credit report of the credit score too.")
        report_id = on_file.value
    marks = ", ".join("?" for _ in applications)
    found = rt.conn.execute(
        "SELECT 1 FROM credit_report WHERE id = ? AND party_id IN "
        f"(SELECT party_id FROM application_party WHERE application_id IN ({marks}))",
        (report_id, *applications),
    ).fetchone()
    if found is None:
        raise _refused("used_credit_report_id", "The credit report is not a report of a party of the application.")
    rows = rt.conn.execute("SELECT id FROM credit_score WHERE credit_report_id = ? ORDER BY rowid", (report_id,))
    scores = [row[0] for row in rows.fetchall()]
    if score_id is None:
        if len(scores) > 1:
            raise _refused("used_credit_score_id", "The credit report has more than one score. Name the score used.")
        if scores:
            result["used_credit_score_id"] = scores[0]
    elif score_id not in scores:
        raise _refused("used_credit_score_id", "The credit score is not a score of the credit report.")
    return result


def _refused(attribute: str, message: str) -> FactError:
    return FactError(message, field=f"pricing_terms.{attribute}", spec_ids=("174",))


def _mark_used_in_pricing(rt: Runtime, report_id: str, terms_id: str, by: str) -> None:
    current = rt.store.get("credit_report", report_id, "used_in_pricing")
    if current is not None and current.value is True:
        return
    record_facts(
        rt,
        "credit_report",
        report_id,
        {"used_in_pricing": True},
        by=by,
        source=OBSERVED,
        change_reason=f"used in the pricing terms {terms_id}",
    )


def _outcome(rt: Runtime, rule_id: str, credit_request_id: str) -> str | None:
    return determinations.effective_outcome(rt.conn, rule_id, credit_request_id)


@implements("049", "050", "051", "052", "093")
def derive_pricing(rt: Runtime, credit_request_id: str, *, by: str = "system") -> list[Fact]:
    """Derive the pricing values that the rules ask for. Return the facts that were stored.

    AR-03 `covered`: `apr`, and with a rate-set date and an APOR table: `apor`, `apor_table_date`,
    `apor_term_used` and `rate_spread`. AR-09 `required`: `eir`. An input that is absent means that the value
    is not derived yet; the function stores nothing for it. A schedule that the calculation cannot handle
    raises `FactError`.
    """
    terms_id = _terms_id(rt, credit_request_id)
    if terms_id is None:
        return []
    request = _request_facts(rt, credit_request_id)
    terms = rt.store.current("pricing_terms", terms_id)
    principal = _principal(request)
    if principal is None or "note_rate" not in terms or "term_months" not in request:
        return []
    for fee_id in _rows(rt, "fee", credit_request_id):
        derive_fee_flags(rt, fee_id, by=by)
    per_year = (
        PAYMENTS_PER_YEAR.get(str(request["payment_frequency"].value), 12) if "payment_frequency" in request else 12
    )
    amortization = request["amortization_months"].value if "amortization_months" in request else None
    try:
        payments = payment_schedule(
            principal, Decimal(terms["note_rate"].value), int(request["term_months"].value), amortization, per_year
        )
    except ValueError as error:
        raise FactError(f"credit_request.term_months: {error}") from None
    stored: list[Fact] = []
    if "calculation_evidence" in terms:
        stored += _derive_loan_calculation(rt, credit_request_id, terms_id, request, terms, principal, by)
    if _outcome(rt, "AR-03", credit_request_id) == "covered":
        stored += _derive_apr(rt, credit_request_id, terms_id, principal, payments, per_year, by)
        stored += _derive_apor(rt, credit_request_id, terms_id, terms, request, by)
    if _outcome(rt, "AR-09", credit_request_id) == "required":
        stored += _derive_eir(rt, credit_request_id, terms_id, principal, payments, per_year, by)
    return stored


def _derive_loan_calculation(rt, request_id, terms_id, request, terms, principal, by):
    """Build a bounded calculation from a sourced schedule and complete fee allocations."""
    evidence_fact = terms["calculation_evidence"]
    evidence = evidence_fact.value
    try:
        if (
            not isinstance(evidence, dict)
            or not isinstance(evidence.get("source"), str)
            or not evidence["source"].strip()
        ):
            raise ValueError("A schedule source is required.")
        if "apr_schedule" not in terms and evidence.get("regular_monthly_timing") is not True:
            raise ValueError("Regular monthly timing must be established.")
        if "rate_type" not in terms or terms["rate_type"].value not in {"fixed", "adjustable"}:
            raise ValueError("Only fixed and adjustable schedules are supported.")
        rate_periods = [RatePeriod(1, Decimal(terms["note_rate"].value))]
        projected_bounds = None
        if terms["rate_type"].value == "adjustable":
            raw_periods = evidence["rate_periods"]
            rate_periods = []
            for item in raw_periods:
                rate_periods.append(
                    RatePeriod(
                        item["start_month"],
                        _schedule_decimal(item["annual_rate"]),
                        _schedule_decimal(item["index"]) if "index" in item else None,
                        _schedule_decimal(item["margin"]) if "margin" in item else None,
                        _schedule_decimal(item["periodic_cap"]) if "periodic_cap" in item else None,
                        item.get("index_source"),
                        item.get("index_verified", False),
                    )
                )
            if not rate_periods or rate_periods[0].annual_rate != Decimal(terms["note_rate"].value):
                raise ValueError("The initial rate must match the note rate.")
            payment_path(principal, int(request["term_months"].value), rate_periods)
            bounds = evidence["contract_bounds"]
            if not isinstance(bounds.get("source"), str) or not bounds["source"].strip():
                raise ValueError("Contract bounds need a source.")
            floor = _schedule_decimal(bounds["floor"])
            lifetime = _schedule_decimal(bounds["lifetime_cap"])
            cap = _schedule_decimal(bounds["periodic_cap"])
            if min(floor, lifetime, cap) < 0 or floor > rate_periods[0].annual_rate:
                raise ValueError("Invalid contract bounds.")
            if (
                not isinstance(bounds.get("low_rates"), list)
                or not isinstance(bounds.get("high_rates"), list)
                or len(bounds["low_rates"]) != len(rate_periods)
                or len(bounds["high_rates"]) != len(rate_periods)
            ):
                raise ValueError("A bound is required for each rate period.")
            maximum = rate_periods[0].annual_rate + lifetime
            low = high = rate_periods[0].annual_rate
            low_path, high_path = [], []
            for idx, period in enumerate(rate_periods):
                if idx:
                    if period.periodic_cap != cap:
                        raise ValueError("Rate cap does not match the contract.")
                    low, high = max(floor, low - cap), min(maximum, high + cap)
                if period.annual_rate < low or period.annual_rate > high:
                    raise ValueError("The assumed rate is outside contract bounds.")
                if (
                    _schedule_decimal(bounds["low_rates"][idx]) != low
                    or _schedule_decimal(bounds["high_rates"][idx]) != high
                ):
                    raise ValueError("Contractual extremes do not match the caps.")
                low_path.append(RatePeriod(period.start_month, low))
                high_path.append(RatePeriod(period.start_month, high))
            if len(bounds["low_rates"]) != len(rate_periods) or len(bounds["high_rates"]) != len(rate_periods):
                raise ValueError("A bound is required for each rate period.")
            lows = amortize_rate_path(principal, int(request["term_months"].value), low_path)
            highs = amortize_rate_path(principal, int(request["term_months"].value), high_path)
            projected_bounds = [
                {
                    "start_month": period.start_month,
                    "low_exact": str(lows[period.start_month - 1].payment),
                    "high_exact": str(highs[period.start_month - 1].payment),
                    "low": str(projected_payment(lows[period.start_month - 1].payment, Decimal(0)).display_total),
                    "high": str(projected_payment(highs[period.start_month - 1].payment, Decimal(0)).display_total),
                }
                for period in rate_periods
            ]
        schedule = evidence["schedule"]
        if not isinstance(schedule, list) or len(schedule) != int(request["term_months"].value):
            raise ValueError("A complete monthly schedule is required.")
        if "payment_frequency" in request and request["payment_frequency"].value != "monthly":
            raise ValueError("Only monthly schedules are supported.")
        sums = {name: Decimal(0) for name in ("principal", "interest", "mortgage_insurance")}
        balance = principal
        period_map = {period.start_month: period for period in rate_periods}
        current_rate = rate_periods[0].annual_rate
        for month, row in enumerate(schedule, 1):
            if month in period_map:
                current_rate = period_map[month].annual_rate
            monthly_rate = current_rate / Decimal(1200)
            if not isinstance(row, dict) or set(row) != set(sums):
                raise ValueError("Each payment needs principal, interest and mortgage insurance.")
            for name in sums:
                value = _schedule_decimal(row[name])
                if value < 0:
                    raise ValueError("Scheduled amounts must be nonnegative.")
                sums[name] += value
            if abs(_schedule_decimal(row["interest"]) - balance * monthly_rate) > Decimal("0.01"):
                raise ValueError("Scheduled interest does not match the fixed rate and balance.")
            balance -= _schedule_decimal(row["principal"])
            if balance < 0:
                raise ValueError("Principal payments exceed the balance.")
        if projected_bounds is not None and sums["mortgage_insurance"]:
            raise ValueError("Adjustable projections with mortgage insurance need review.")
        mi_included = evidence.get("mortgage_insurance_finance_charge")
        if sums["mortgage_insurance"] and type(mi_included) is not bool:
            raise ValueError("Mortgage insurance finance charge evidence is required.")
        if sums["principal"] != principal:
            raise ValueError("Scheduled principal must match the note amount.")
        fees = _rows(rt, "fee", request_id)
        allocations = evidence["fee_allocations"]
        if (
            not isinstance(allocations, list)
            or {row["fee_id"] for row in allocations} != set(fees)
            or len(allocations) != len(fees)
        ):
            raise ValueError("The fee inventory must be complete and unique.")
        input_ids = [
            evidence_fact.fact_id,
            *(fact.fact_id for fact in request.values()),
            *(fact.fact_id for name, fact in terms.items() if name not in {"loan_calculation_result"}),
        ]
        fee_total = prepaid_fees = financed_non_finance = cash_cost = Decimal(0)
        fee_details = {}
        for row in allocations:
            facts = rt.store.current("fee", row["fee_id"])
            decision = facts.get("finance_charge_result")
            if decision is None or decision.value.get("status") != "supported":
                raise ValueError("Each fee needs a supported finance charge decision.")
            if type(row.get("financed")) is not bool or type(row.get("prepaid")) is not bool:
                raise ValueError("Each fee needs financing and timing evidence.")
            if row["prepaid"] != decision.value.get("prepaid"):
                raise ValueError("Fee timing does not match its classification.")
            amount = _schedule_decimal(row["borrower_amount"])
            if amount != Decimal(facts["amount"].value) or facts["paid_by"].value != BORROWER_PAYER:
                raise ValueError("Only complete borrower-paid fee allocations are supported.")
            included = Decimal(decision.value["included_amount"])
            if row["financed"] and evidence.get("note_includes_financed_fees") is not True:
                raise ValueError("Evidence must establish financed fees are included in the note face.")
            if included and not row["prepaid"]:
                raise ValueError("Nonprepaid fee timing needs a dated payment allocation.")
            fee_total += included
            if row["prepaid"]:
                prepaid_fees += included
            if not row["financed"]:
                cash_cost += amount
            fee_details[row["fee_id"]] = (amount, included, row["financed"])
            input_ids.extend(fact.fact_id for fact in facts.values())
        credits = evidence["specific_credits"]
        if not isinstance(credits, list):
            raise ValueError("Specific credits must be a list.")
        credit_total = Decimal(0)
        credited_by_fee = {}
        credit_ids = set()
        for credit in credits:
            credit_id = credit["id"]
            fee_id = credit["target_fee_id"]
            amount = _schedule_decimal(credit["amount"])
            if (
                not isinstance(credit_id, str)
                or not credit_id.strip()
                or credit_id in credit_ids
                or fee_id not in fee_details
                or amount < 0
            ):
                raise ValueError("Each specific credit needs a unique ID and fee target.")
            credit_ids.add(credit_id)
            fee_amount, included, financed = fee_details[fee_id]
            credited_by_fee[fee_id] = credited_by_fee.get(fee_id, Decimal(0)) + amount
            if credited_by_fee[fee_id] > fee_amount or included or (financed and amount):
                raise ValueError("Credits against finance charges or financed fees need review.")
            credit_total += amount
        prepaid_interest = _schedule_decimal(evidence["prepaid_interest"])
        if prepaid_interest and "apr_schedule" not in terms:
            raise ValueError("Signed prepaid interest needs dated APR reconciliation.")
        values = loan_calculations(
            principal=principal,
            financed_non_finance=financed_non_finance,
            prepaid_finance=prepaid_fees + prepaid_interest,
            scheduled_principal=sums["principal"],
            scheduled_interest=sums["interest"],
            mortgage_insurance=sums["mortgage_insurance"],
            borrower_loan_costs=cash_cost,
            specific_credits=credit_total,
            prepaid_interest=prepaid_interest,
            additional_finance_charges={
                "nonprepaid_fees": fee_total - prepaid_fees,
                "mortgage_insurance": sums["mortgage_insurance"] if mi_included else Decimal(0),
            },
        )
        result = {
            name: str(getattr(values, name))
            for name in ("amount_financed", "finance_charge", "total_of_payments", "total_interest_percentage")
        }
        result["input_fact_ids"] = sorted(set(input_ids))
        result["projected_periods"] = [
            {
                "month": month,
                "principal_and_interest": str(_schedule_decimal(row["principal"]) + _schedule_decimal(row["interest"])),
                "mortgage_insurance": row["mortgage_insurance"],
                "display_total": str(
                    projected_payment(
                        _schedule_decimal(row["principal"]) + _schedule_decimal(row["interest"]),
                        _schedule_decimal(row["mortgage_insurance"]),
                    ).display_total
                ),
            }
            for month, row in enumerate(schedule, 1)
        ]
        if projected_bounds is not None:
            result["projected_bounds"] = projected_bounds
        return _store_derived(rt, "pricing_terms", terms_id, {"loan_calculation_result": result}, by=by)
    except (KeyError, TypeError, ValueError, InvalidOperation) as error:
        raise FactError(f"Invalid loan calculation evidence: {error}") from None


def _fee_total(rt: Runtime, credit_request_id: str, flag: str, *, prepaid_only: bool = False) -> Decimal:
    total = Decimal(0)
    for fee_id in _rows(rt, "fee", credit_request_id):
        facts = rt.store.current("fee", fee_id)
        if (
            flag == "finance_charge"
            and "finance_charge_result" in facts
            and facts["finance_charge_result"].value.get("status") != "legacy_unverified"
        ):
            amount = facts["finance_charge_result"].value["included_amount"]
            if amount is None:
                raise FactError("Finance charge evidence is incomplete.")
            if prepaid_only and Decimal(amount) and facts["finance_charge_result"].value.get("prepaid") is None:
                raise FactError("Finance charge timing evidence is incomplete.")
            if not prepaid_only or facts["finance_charge_result"].value.get("prepaid"):
                total += Decimal(amount)
        elif flag in facts and facts[flag].value is True and "amount" in facts:
            total += Decimal(facts["amount"].value)
    return total


def _derive_apr(
    rt: Runtime,
    credit_request_id: str,
    terms_id: str,
    principal: Decimal,
    payments: list[Decimal],
    per_year: int,
    by: str,
) -> list[Fact]:
    prepaid = _fee_total(rt, credit_request_id, "finance_charge", prepaid_only=True)
    try:
        terms = rt.store.current("pricing_terms", terms_id)
        if "apr_schedule" in terms:
            combined = "calculation_evidence" in terms
            if combined:
                calc = terms["calculation_evidence"].value
                prepaid += _schedule_decimal(calc["prepaid_interest"])
                _reconcile_dated_calculation(terms["apr_schedule"].value, calc)
            value = _dated_schedule_apr(
                terms["apr_schedule"].value,
                principal,
                prepaid,
                terms,
                _request_facts(rt, credit_request_id),
                allow_signed_prepaid=combined and prepaid < 0,
            )
        else:
            if "calculation_evidence" in terms:
                calculation = terms["calculation_evidence"].value
                prepaid += _schedule_decimal(calculation["prepaid_interest"])
                payments = [
                    _schedule_decimal(row["principal"])
                    + _schedule_decimal(row["interest"])
                    + (
                        _schedule_decimal(row["mortgage_insurance"])
                        if calculation.get("mortgage_insurance_finance_charge")
                        else Decimal(0)
                    )
                    for row in calculation["schedule"]
                ]
            value = apr(amount_financed(principal, prepaid), payments, per_year)
    except ValueError as error:
        raise FactError(f"pricing_terms.apr: {error}") from None
    return _store_derived(rt, "pricing_terms", terms_id, {"apr": value}, by=by)


def _schedule_decimal(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("schedule amounts and rates must use decimal text")
    result = Decimal(value)
    if not result.is_finite():
        raise ValueError("schedule amount or rate is not finite")
    return result


def _reconcile_dated_calculation(dated, calc):
    """Require matching scheduled cash flows for the bounded combined path."""
    if len(dated["advances"]) != 1 or len(dated["payments"]) != len(calc["schedule"]):
        raise ValueError("Combined evidence requires one advance and matching payment counts.")
    for payment, row in zip(dated["payments"], calc["schedule"], strict=True):
        mi = _schedule_decimal(row["mortgage_insurance"])
        if mi:
            raise ValueError("Combined dated evidence with mortgage insurance needs review.")
        if _schedule_decimal(payment["amount"]) != _schedule_decimal(row["principal"]) + _schedule_decimal(
            row["interest"]
        ):
            raise ValueError("Dated and calculation payments do not match.")


def _dated_schedule_apr(evidence, principal, prepaid, terms, request, *, allow_signed_prepaid=False):
    """Validate the schedule against the current pricing facts before calculation."""
    try:
        if (
            not isinstance(evidence, dict)
            or not isinstance(evidence.get("source"), str)
            or not evidence["source"].strip()
        ):
            raise ValueError("schedule source is required")
        if _schedule_decimal(evidence["note_rate"]) != Decimal(terms["note_rate"].value):
            raise ValueError("schedule note rate does not match current terms")
        if evidence["term_months"] != request["term_months"].value:
            raise ValueError("schedule term does not match current terms")
        frequency = request["payment_frequency"].value if "payment_frequency" in request else "monthly"
        if evidence["payment_frequency"] != frequency:
            raise ValueError("schedule frequency does not match current terms")
        if evidence.get("all_finance_charges_prepaid") is not True:
            raise ValueError("the prepaid charge inventory needs explicit evidence")
        if _schedule_decimal(evidence["prepaid_finance_charges"]) != prepaid:
            raise ValueError("schedule prepaid charges do not match current fees")
        start = date.fromisoformat(evidence["finance_start"])
        gross, net, advances = Decimal(0), Decimal(0), []
        for row in evidence["advances"]:
            g, n = _schedule_decimal(row["gross"]), _schedule_decimal(row["net"])
            if not g.is_finite() or not n.is_finite() or n <= 0 or g <= 0 or (n > g and not allow_signed_prepaid):
                raise ValueError("invalid gross or net advance")
            gross, net = gross + g, net + n
            advances.append((date.fromisoformat(row["date"]), n))
        if gross != principal or gross - net != prepaid:
            raise ValueError("schedule gross and net advances do not match principal and prepaid charges")
        payment_flows = [
            (date.fromisoformat(row["date"]), _schedule_decimal(row["amount"])) for row in evidence["payments"]
        ]
        if any(not amount.is_finite() for _, amount in payment_flows):
            raise ValueError("invalid payment")
        return dated_apr(start, advances, payment_flows).quantize(Decimal("0.001"), ROUND_HALF_UP)
    except (KeyError, TypeError, ValueError, InvalidOperation) as error:
        raise ValueError(f"invalid dated APR schedule: {error}") from None


def _derive_apor(
    rt: Runtime,
    credit_request_id: str,
    terms_id: str,
    terms: Mapping[str, Fact],
    request: Mapping[str, Fact],
    by: str,
) -> list[Fact]:
    if (
        "rate_set_date" not in terms
        or "rate_type" not in terms
        or "apr" not in rt.store.current("pricing_terms", terms_id)
    ):
        return []
    rate_set = terms["rate_set_date"].value
    from los.controls import checked_dated_policy

    if not checked_dated_policy(
        rt,
        "lender.d10.apor_product_date",
        rate_set,
        selector="event_date",
        expected="document comparable product and table date",
    ):
        raise FactError("The dated comparable APOR policy needs review.")
    rate_type = "fixed" if terms["rate_type"].value == "fixed" else "adjustable"
    years = _closest_term(rt, rate_type, rate_set, int(request["term_months"].value))
    if years is None:
        return []
    found = lookup_apor(rt.conn, rate_type, years, rate_set)
    if found is None:
        return []
    apor_value, table_date = found
    apr_value = Decimal(rt.store.current("pricing_terms", terms_id)["apr"].value)
    values = {
        "apor": apor_value,
        "apor_table_date": table_date,
        "apor_term_used": years,
        "apor_comparable_term_months": int(request["term_months"].value),
        "rate_spread": rate_spread(apr_value, apor_value),
    }
    return _store_derived(rt, "pricing_terms", terms_id, values, by=by)


def _closest_term(rt: Runtime, rate_type: str, rate_set: Any, term_months: int) -> int | None:
    """Return the nearest table term in years. Only an exact tie goes to the longer term."""
    rows = rt.conn.execute(
        "SELECT DISTINCT term_years FROM apor WHERE rate_type = ? AND table_date <= ?",
        (rate_type, rate_set.isoformat()),
    ).fetchall()
    terms = [row[0] for row in rows]
    if not terms:
        return None
    return min(terms, key=lambda t: (abs(12 * t - term_months), -t))


@dataclass(frozen=True)
class EirComponent:
    """One currently applicable local cost with its source row."""

    source_id: str
    amount: Decimal


@dataclass(frozen=True)
class EirAssessment:
    """A current rate and exactly the cost evidence used in it."""

    status: str
    eir: Decimal | None
    reason: str
    local_stock: tuple[EirComponent, ...]
    local_origination: tuple[EirComponent, ...]
    shared_stock: tuple[Any, ...]
    shared_origination: tuple[Any, ...]
    group: Any
    terms_id: str | None = None
    fingerprint: str | None = None


def assess_current_eir(rt: Runtime, credit_request_id: str) -> EirAssessment:
    """Read a coherent rate and its components without changing pricing facts."""
    from los.services.closing_groups import d22_policy, group_cost_shares

    group = group_cost_shares(rt, credit_request_id)
    if group.status == "review":
        return EirAssessment("review", None, group.reason, (), (), (), (), group, _terms_id(rt, credit_request_id))
    try:
        stock_rows = [
            (stock_id, rt.store.current("stock_purchase", stock_id))
            for stock_id in _rows(rt, "stock_purchase", credit_request_id)
        ]
        if any("amount" not in facts for _, facts in stock_rows):
            raise ValueError("stock amount is missing")
        local_stock = tuple(EirComponent(stock_id, Decimal(facts["amount"].value)) for stock_id, facts in stock_rows)
        if any(not item.amount.is_finite() or item.amount < 0 for item in local_stock):
            raise ValueError("stock amount is invalid")
        local_origination = tuple(
            EirComponent(fee_id, Decimal(facts["amount"].value))
            for fee_id in _rows(rt, "fee", credit_request_id)
            if "amount" in (facts := rt.store.current("fee", fee_id))
            and facts.get("origination_charge_for_eir") is not None
            and facts["origination_charge_for_eir"].value is True
        )
    except (ValueError, TypeError, ArithmeticError):
        return EirAssessment("review", None, "The effective interest rate inputs need review.", (), (), (), (), group)
    shared_stock = tuple(item for item in group.shares if item.kind == "stock")
    shared_origination = tuple(item for item in group.shares if item.kind == "origination")

    terms_id = _terms_id(rt, credit_request_id)

    def result(status: str, eir: Decimal | None, reason: str = "", fingerprint: str | None = None) -> EirAssessment:
        return EirAssessment(
            status,
            eir,
            reason,
            local_stock,
            local_origination,
            shared_stock,
            shared_origination,
            group,
            terms_id,
            fingerprint,
        )

    if terms_id is None:
        return result("not_available", None, "Pricing terms are not recorded.")
    terms = rt.store.current("pricing_terms", terms_id)
    try:
        dates = [date.fromisoformat(terms["eir"].collected_at[:10])] if "eir" in terms else [rt.clock.today()]
        for _, facts in stock_rows:
            if "amount" in facts:
                dates.append(date.fromisoformat(facts["amount"].collected_at[:10]))
        for fee_id in _rows(rt, "fee", credit_request_id):
            fee_facts = rt.store.current("fee", fee_id)
            if (
                fee_facts.get("origination_charge_for_eir") is not None
                and fee_facts["origination_charge_for_eir"].value is True
            ):
                dates.extend(
                    date.fromisoformat(fee_facts[key].collected_at[:10])
                    for key in ("amount", "origination_charge_for_eir")
                    if key in fee_facts
                )
        if group.group_id:
            row = rt.conn.execute(
                "SELECT recorded_at FROM eir_closing_group WHERE group_id=?", (group.group_id,)
            ).fetchone()
            dates.append(date.fromisoformat(row[0][:10]))
        decision_day = max(dates)
    except (ValueError, TypeError, AttributeError, KeyError):
        return result("review", None, "D22: The effective interest rate decision date needs review.")
    policy = d22_policy(rt, decision_day)
    if policy == "review":
        return result("review", None, "D22: The dated D22 cost policy needs review.")
    if policy == "active":
        if any(
            not item.amount.is_finite() or item.amount < 0 or item.amount.as_tuple().exponent < -2
            for item in (*local_stock, *local_origination)
        ):
            return result("review", None, "D22: Direct loan costs must reconcile to exact cents.")
        for fee_id in _rows(rt, "fee", credit_request_id):
            facts = rt.store.current("fee", fee_id)
            if (
                facts.get("origination_charge_for_eir") is not None
                and facts["origination_charge_for_eir"].value is True
                and "amount" not in facts
            ):
                return result("review", None, "D22: The direct loan cost amount needs review.")
        stock_related = bool(local_stock or shared_stock)
        if group.group_id:
            row = rt.conn.execute(
                "SELECT snapshot FROM eir_closing_group WHERE group_id=?", (group.group_id,)
            ).fetchone()
            try:
                stock_related = stock_related or any(cost["kind"] == "stock" for cost in json.loads(row[0])["costs"])
            except (TypeError, KeyError, ValueError):
                return result("review", None, "D22: The closing group stock scope needs review.")
        if stock_related:
            return result(
                "review",
                None,
                "D22: Prior stock holdings need documented review; a new purchase does not establish them.",
            )
    if group.status not in ("not_grouped", "resolved"):
        return result("review", None, "The shared closing costs need review.")
    if _outcome(rt, "AR-09", credit_request_id) != "required":
        return result("not_available", None, "An effective interest rate is not established for this credit request.")
    request = _request_facts(rt, credit_request_id)
    try:
        principal = _principal(request)
    except (ValueError, TypeError, ArithmeticError):
        return result("review", None, "The effective interest rate inputs need review.")
    if principal is None or "note_rate" not in terms or "term_months" not in request:
        return result("not_available", None, "Pricing inputs are incomplete.")
    per_year = (
        PAYMENTS_PER_YEAR.get(str(request["payment_frequency"].value), 12) if "payment_frequency" in request else 12
    )
    amortization = request["amortization_months"].value if "amortization_months" in request else None
    try:
        payments = payment_schedule(
            principal, Decimal(terms["note_rate"].value), int(request["term_months"].value), amortization, per_year
        )
        stock = sum((item.amount for item in (*local_stock, *shared_stock)), Decimal(0))
        origination = sum((item.amount for item in (*local_origination, *shared_origination)), Decimal(0))
        value = effective_interest_rate(principal, payments, stock, origination, payments_per_year=per_year)
    except (ValueError, TypeError, ArithmeticError):
        return result("review", None, "The effective interest rate inputs need review.")
    if group.status == "not_grouped":
        fact = terms.get("eir")
        if fact is None:
            return result("not_available", None, "The effective interest rate is not recorded.")
        if Decimal(fact.value) != value:
            return result("review", None, "Pricing inputs changed; reprice the effective interest rate.")
        return result("current", value)
    relevant = {
        "credit_request": (
            credit_request_id,
            (
                "note_amount",
                "approved_amount",
                "requested_amount",
                "term_months",
                "payment_frequency",
                "amortization_months",
            ),
        ),
        "pricing_terms": (terms_id, ("note_rate", "rate_type", "rate_set_date")),
    }
    source_facts = {
        entity: {name: facts[name].fact_id if name in facts else None for name in names}
        for entity, (entity_id, names) in relevant.items()
        for facts in [rt.store.current(entity, entity_id)]
    }
    costs = {}
    for entity in ("fee", "stock_purchase"):
        costs[entity] = {
            row: {
                name: fact.fact_id
                for name, fact in rt.store.current(entity, row).items()
                if name not in {"included_in_eir", "finance_charge"}
            }
            for row in _rows(rt, entity, credit_request_id)
        }
    basis = {
        "terms_id": terms_id,
        "facts": source_facts,
        "costs": costs,
        "group_id": group.group_id,
        "shares": [
            (item.cost_id, item.kind, str(item.amount), item.policy_version_id, item.source_reference)
            for item in group.shares
        ],
    }
    fingerprint = hashlib.sha256(json.dumps(basis, sort_keys=True).encode()).hexdigest()
    return result("current", value, fingerprint=fingerprint)


def _derive_eir(
    rt: Runtime,
    credit_request_id: str,
    terms_id: str,
    principal: Decimal,
    payments: list[Decimal],
    per_year: int,
    by: str,
) -> list[Fact]:
    amounts = []
    for stock_id in _rows(rt, "stock_purchase", credit_request_id):
        facts = rt.store.current("stock_purchase", stock_id)
        if "amount" not in facts:
            return []
        amount = Decimal(facts["amount"].value)
        if not amount.is_finite() or amount < 0:
            return []
        amounts.append((stock_id, amount))
    stock = sum((amount for _, amount in amounts), Decimal(0))
    for stock_id, _ in amounts:
        # The EIR counts this stock, so the notice N-04 must show it as included.
        _store_derived(rt, "stock_purchase", stock_id, {"included_in_eir": True}, by=by)
    origination = _fee_total(rt, credit_request_id, "origination_charge_for_eir")
    from los.services.closing_groups import group_cost_shares

    group = group_cost_shares(rt, credit_request_id)
    if group.status == "review":
        return []
    if group.status == "resolved":
        stock += sum((item.amount for item in group.shares if item.kind == "stock"), Decimal(0))
        origination += sum((item.amount for item in group.shares if item.kind == "origination"), Decimal(0))
    elif group.status != "not_grouped":
        return []
    try:
        value = effective_interest_rate(principal, payments, stock, origination, payments_per_year=per_year)
    except ValueError as error:
        raise FactError(f"pricing_terms.eir: {error}") from None
    return _store_derived(rt, "pricing_terms", terms_id, {"eir": value}, by=by)
