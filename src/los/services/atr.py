"""Record a documented underwriter conclusion and assess its continued applicability."""

from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from los.calc.dti import maximum_qm_rate
from los.db.connection import transaction
from los.errors import FactError
from los.rules import atr_evidence_scope
from los.rules.ar22_ability_to_repay import assess_coverage, balloon_payment_consistent
from los.rules.base import INDETERMINATE, Result, RuleContext, evaluate
from los.rules.engine import run_rules
from los.rules.sources import DatabaseSource
from los.services import dti
from los.workflow.decision import normalize_proposed_terms
from los.workflow.events import events_of, record_event, register_event_type

ATTRIBUTE = "atr_evidence"
SCOPE_ATTRIBUTE = "atr_scope_evidence"
REVIEW_EVENT = "atr_conclusion_recorded"
register_event_type(REVIEW_EVENT, "The Credit Analyst recorded a documented ability-to-repay conclusion.")
_INCOME_KINDS = {"wages", "self_employment", "assets", "benefits", "other_nonemployment"}
_DEBT_KINDS = {"current_debt", "simultaneous_loan", "mortgage_obligations"}
_EXCLUSIONS = (
    "timeshare",
    "housing_finance_agency",
    "nonprofit_or_community_program",
    "emergency_stabilization_program",
    "construction_permanent_phase",
    "none",
)


def _context(rt, as_of=None):
    return RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), as_of or rt.clock.today())


def _request(rt, request):
    row = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (request,)).fetchone()
    if row is None:
        raise FactError("Select a credit request that exists.")
    return row["application_id"]


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def _borrower_reviews(reviews, party_ids, check, label):
    if not isinstance(reviews, list) or any(not isinstance(item, dict) for item in reviews):
        raise FactError(f"Record the {label} review for every applicable borrower.")
    reviewed = [item.get("party_id") for item in reviews]
    if len(reviewed) != len(party_ids) or not all(isinstance(part, str) for part in reviewed):
        raise FactError(f"Record the {label} review for every applicable borrower.")
    if set(reviewed) != set(party_ids) or not all(check(item) for item in reviews):
        raise FactError(f"Record supported {label} evidence for the exact borrower group.")


def _linked_document_ids(rt, application, as_of):
    return {
        event.payload.get("document_id")
        for event in events_of(rt, application, "application_document_recorded")
        if event.occurred_at <= as_of
        and event.recorded_at <= as_of
        and isinstance(event.payload.get("document_id"), str)
    }


def _check_factors(ctx, request, review, calculation, docs):
    def documented(item):
        return isinstance(item, dict) and isinstance(item.get("document_id"), str) and item["document_id"] in docs

    borrowers = atr_evidence_scope.obligors(ctx, request)
    if not borrowers:
        raise FactError("Record the borrowers liable for this request.")
    income_review = review.get("income_review")
    if ctx.binding_status() == "matched":
        authority = ctx.setting(
            "atr.repayment.income_assets_evidence", unit="none", selector="event_date", value_type="object"
        )
        if authority is None or authority.value != {
            "consider": "current_or_reasonably_expected_income_or_assets",
            "excluded_asset": "value of the dwelling and attached real property securing the loan",
            "verification": "reasonably_reliable_third_party_records",
        }:
            raise FactError("The dated income and asset evidence rule is unavailable or unsupported.")
    if not documented(income_review) or income_review.get("future_changes_considered") is not True:
        raise FactError("Document the relied-on income or assets and review known future changes.")
    employment = set()
    for item in calculation["income_components"]:
        if item["exclusion_reason"]:
            continue
        dwelling_value = item.get("securing_dwelling_value", False)
        if type(dwelling_value) is not bool or dwelling_value:
            raise FactError("Do not rely on the value of the dwelling that secures the loan as an asset.")
        kind, party = item.get("kind"), item.get("party_id")
        if not isinstance(kind, str) or kind not in _INCOME_KINDS or party not in borrowers:
            raise FactError("Identify the source type and borrower for each relied-on income or asset.")
        if kind == "wages":
            employment.add(party)

    def checked_employment(item):
        if item.get("method") == "oral":
            return _nonempty(item.get("notes"))
        return item.get("method") == "third_party" and documented(item)

    _borrower_reviews(review.get("employment", []), employment, checked_employment, "employment")
    _borrower_reviews(review.get("credit_history"), borrowers, documented, "credit history")
    _borrower_reviews(review.get("current_debt"), borrowers, documented, "current debt and support obligations")
    debts = set()
    for item in calculation["debt_components"]:
        kind = item.get("kind")
        if not isinstance(kind, str) or kind not in _DEBT_KINDS:
            raise FactError("Identify which category each monthly obligation belongs to.")
        if kind == "current_debt" and item.get("party_id") not in borrowers:
            raise FactError("Associate each debt or support obligation with a liable borrower.")
        if kind != "current_debt" and item.get("verification") != "verified":
            raise FactError("The application-disclosed exception applies to a current debt absent from its report.")
        debts.add(kind)
    factors = {
        "income_or_assets": "verified",
        "employment": "verified" if employment else "not_applicable",
        "covered_payment": "verified",
        "current_debt": "verified",
        "dti_or_residual": "verified",
        "credit_history": "verified",
    }
    for kind in ("simultaneous_loan", "mortgage_obligations"):
        item = review.get(kind)
        if not documented(item) or item.get("included") is not (kind in debts):
            raise FactError(f"Document the review and its included obligations for {kind.replace('_', ' ')}.")
        factors[kind] = "verified" if kind in debts else "not_applicable"
    return factors


def _supplemental_reconciliation(ctx, review, calculation, docs, *, by=None):
    """Record independently documented comparison without changing the signed conclusion."""
    evidence = review.get("independent_reconciliation")
    if evidence is None:
        return {"status": "not_provided"}
    if (
        not isinstance(evidence, dict)
        or not _nonempty(evidence.get("document_id"))
        or evidence["document_id"] not in docs
    ):
        return {"status": "review_required", "reason": "Independent reconciliation document is unavailable."}
    if (
        evidence["document_id"] == review.get("document_id")
        or not _nonempty(evidence.get("reviewed_by"))
        or not _nonempty(by)
        or evidence["reviewed_by"] == by
    ):
        return {"status": "review_required", "reason": "Independent review is not established."}
    if ctx.binding_status() != "matched":
        return {"status": "review_required", "reason": "Dated reconciliation tolerances are unavailable."}
    dti = ctx.setting(
        "reference.atr.native_dti_agreement_tolerance_points",
        unit="percentage_point",
        selector="review_date",
        value_type="decimal",
    )
    residual = ctx.setting(
        "reference.atr.native_residual_agreement_tolerance_dollars",
        unit="USD",
        selector="review_date",
        value_type="decimal",
    )
    if dti is None or residual is None:
        return {"status": "review_required", "reason": "Dated reconciliation tolerances are unavailable."}
    try:
        delta_dti = abs(Decimal(str(evidence["dti_percent"])) - Decimal(str(calculation["dti_percent"])))
        delta_residual = abs(Decimal(str(evidence["residual_income"])) - Decimal(str(calculation["residual_income"])))
        if not delta_dti.is_finite() or not delta_residual.is_finite():
            raise ValueError
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return {"status": "review_required", "reason": "Independent totals are missing or invalid."}
    return {
        "status": "agrees" if delta_dti <= dti.value and delta_residual <= residual.value else "review_required",
        "dti_difference": str(delta_dti),
        "residual_difference": str(delta_residual),
        "document_id": evidence["document_id"],
        "dti_row": dti.row_id,
        "residual_row": residual.row_id,
    }


def _d17_review(ctx, request, calculation, reconciliation, docs):
    """Expose policy and evidence gaps without replacing the signed ATR decision."""
    if ctx.binding_status() == "legacy":
        return {"status": "legacy", "reviews": []}
    expected = {
        "general_atr": "general ATR with verified cash flow and obligations",
        "no_universal_cutoffs": "No universal hard DTI maximum or residual-income minimum for general ATR.",
        "positive_residual_insufficient": "A positive residual alone is insufficient.",
        "signed_ability_finding": "signed supported ability finding",
        "subject_dwelling_excluded": "exclude subject dwelling as repayment asset",
        "tradeline_reconciliation": "match each tradeline to inclusion payoff exclusion or review",
        "nonpositive_residual_review": "second review for nonpositive residual or conflict",
        "prepayment_penalty": "none in new examples",
    }
    rows = {}
    for suffix, value in expected.items():
        key = "lender.d17." + suffix
        adoption = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text")
        if adoption.status == "before_adoption":
            rows[key] = None
            continue
        if adoption.status != "active" or adoption.selected is None or adoption.selected.value != value:
            return {"status": "review_required", "reviews": ["d17_policy_unavailable"]}
        rows[key] = {"row_id": adoption.selected.row_id, "bundle_id": adoption.bundle_id}
    if all(row is None for row in rows.values()):
        return {"status": "before_adoption", "reviews": []}
    if any(row is None for row in rows.values()):
        return {"status": "review_required", "reviews": ["d17_policy_inconsistent"]}
    dti = ctx.setting(
        "reference.atr.native_dti_agreement_tolerance_points",
        unit="percentage_point",
        selector="review_date",
        value_type="decimal",
    )
    residual = ctx.setting(
        "reference.atr.native_residual_agreement_tolerance_dollars",
        unit="USD",
        selector="review_date",
        value_type="decimal",
    )
    reviews = []
    policy_dti = ctx.policy_adoption(
        "lender.d17.dti_tolerance", unit="percentage_point", selector="event_date", value_type="decimal"
    )
    policy_residual = ctx.policy_adoption(
        "lender.d17.residual_tolerance", unit="USD", selector="event_date", value_type="decimal"
    )
    if (
        dti is None
        or residual is None
        or policy_dti.status != "active"
        or policy_residual.status != "active"
        or policy_dti.selected is None
        or policy_residual.selected is None
        or dti.value != policy_dti.selected.value
        or residual.value != policy_residual.selected.value
    ):
        reviews.append("d17_reconciliation_tolerance_unavailable")
    debts = calculation.get("debt_components", [])
    if not debts or any(
        not isinstance(item, dict)
        or not _nonempty(item.get("tradeline_id"))
        or not _nonempty(item.get("credit_report_document_id"))
        or item["credit_report_document_id"] not in docs
        for item in debts
    ):
        reviews.append("d17_tradeline_reconciliation_review")
    try:
        residual_value = Decimal(str(calculation["residual_income"]))
        if not residual_value.is_finite():
            raise ValueError
        if residual_value <= 0 or reconciliation.get("status") == "review_required":
            reviews.append("d17_independent_second_review")
    except (KeyError, TypeError, ValueError, InvalidOperation):
        reviews.append("d17_residual_review")
    penalty = ctx.fact("credit_request", request, "prepayment_penalty_months", default=None)
    if type(penalty) is int and penalty > 0:
        reviews.append("d17_prepayment_penalty_review")
    return {
        "status": "review_required" if reviews else "documented",
        "reviews": reviews,
        "policy_rows": rows,
        "dti_tolerance_row": dti.row_id if dti else None,
        "residual_tolerance_row": residual.row_id if residual else None,
    }


def _check_loan_basis(ctx, request, terms, basis):
    try:
        rate = Decimal(terms["rate"]) / 100
        months = ctx.fact("credit_request", request, "term_months", default=None)
        valid = (
            Decimal(basis["principal"]) == Decimal(terms["amount"])
            and Decimal(basis["introductory_rate"]) == rate
            and type(months) is int
            and Decimal(basis["term_months"]) == months
        )
    except (TypeError, KeyError, InvalidOperation):
        valid = False
    if not valid:
        raise FactError("Recalculate the monthly covered payment for the amount, note rate and term under review.")
    if not balloon_payment_consistent(basis, terms):
        raise FactError("Record a balloon payment maximum at least equal to the first regular monthly payment.")


def _qm_evidence(ctx, application, request, review, normalized, calculation, docs):
    qm = review.get("qm")
    if qm is None:
        return {}
    document = qm.get("document_id") if isinstance(qm, dict) else None
    if not isinstance(document, str) or document not in docs:
        raise FactError("Link the portfolio QM assessment to a supporting document.")
    received = ctx.fact("application", application, "received_at", default=None)
    rate_sets = []
    for price in ctx.children("credit_request", request, "pricing_terms"):
        day = ctx.fact("pricing_terms", price, "rate_set_date", default=None)
        if isinstance(day, date) and day <= ctx.as_of:
            rate_sets.append((day, price))
    basis = calculation["payment_basis"]
    expected_closing = ctx.fact("credit_request", request, "expected_closing_date", default=None)
    derived = {
        "application_date": received.date().isoformat() if isinstance(received, datetime) else None,
        "consummation_date": expected_closing.isoformat() if isinstance(expected_closing, date) else None,
        "note_amount": normalized["amount"],
        "term_months": basis["term_months"],
        "five_year_max_rate": None,
    }
    if rate_sets:
        last_day = max(day for day, _ in rate_sets)
        current = [price for day, price in rate_sets if day == last_day]
        if len(current) == 1:
            price = current[0]
            for field in ("apr", "apor"):
                value = ctx.fact("pricing_terms", price, field, default=None)
                derived[field] = str(value) if isinstance(value, Decimal) else None
            rate_type = ctx.fact("pricing_terms", price, "rate_type", default=None)
            if rate_type == "fixed":
                derived["five_year_max_rate"] = format(Decimal(normalized["rate"]) / 100, "f")
            elif rate_type == "adjustable" and normalized["payment_frequency"] == "monthly":
                derived["five_year_max_rate"] = _adjustable_qm_rate(ctx, price)
    return {**qm, "apr": None, "apor": None, **derived}


def _adjustable_qm_rate(ctx, price):
    schedule = ctx.fact("pricing_terms", price, "calculation_evidence", default=None)
    result = ctx.fact("pricing_terms", price, "loan_calculation_result", default=None)
    version = ctx.facts_read.get(f"pricing_terms:{price}:calculation_evidence")
    if not isinstance(schedule, dict) or not isinstance(result, dict) or version is None:
        return None
    if int(version) not in result.get("input_fact_ids", []):
        return None
    try:
        return str(
            maximum_qm_rate(
                [period["start_month"] for period in schedule["rate_periods"]],
                schedule["contract_bounds"]["high_rates"],
            )
        )
    except (KeyError, ValueError, TypeError):
        return None


def _review_documents(review, calculation, qm):
    records = [
        review,
        review["income_review"],
        *review.get("employment", []),
        *review["current_debt"],
        *review["credit_history"],
        review["simultaneous_loan"],
        review["mortgage_obligations"],
        qm,
    ]
    documents = {record["document_id"] for record in records if record.get("document_id")}
    for key in ("income_components", "debt_components"):
        for item in calculation[key]:
            if not item["exclusion_reason"]:
                documents.update(
                    item[attribute]
                    for attribute in ("supporting_document_id", "credit_report_document_id")
                    if isinstance(item.get(attribute), str)
                )
    return sorted(documents)


def record(rt, request, review, *, by):
    """Save the signed assessment only after checking its terms and linked documents."""
    if not by:
        raise FactError("Identify the Credit Analyst who records the assessment.")
    with transaction(rt.conn):
        application = _request(rt, request)
        ctx = _context(rt)
        if assess_coverage(ctx, request).outcome != "covered":
            raise FactError("Establish that the request is covered before recording an ATR conclusion.")
        conclusion, rationale = review.get("conclusion"), review.get("rationale")
        if conclusion not in ("can_repay", "cannot_repay") or not _nonempty(rationale):
            raise FactError("Record the Credit Analyst’s conclusion and reasons after considering the evidence.")
        docs = _linked_document_ids(rt, application, rt.clock.now())
        document = review.get("document_id")
        if not isinstance(document, str) or document not in docs:
            raise FactError("Link the underwriting review to a document of this application.")
        calculation = dti.preview(rt, application, request)
        calculation_id = review.get("calculation_id")
        if type(calculation_id) is not int or (
            calculation.get("calculation_id") != calculation_id or calculation["status"] != "complete"
        ):
            raise FactError("Select a current calculation with verified income, the covered payment and debts.")
        normalized = normalize_proposed_terms({request: review.get("terms")})
        if normalized is None:
            raise FactError("Provide the complete terms that the Credit Analyst reviewed.")
        _check_loan_basis(ctx, request, normalized[request], calculation["payment_basis"])
        factors = _check_factors(ctx, request, review, calculation, docs)
        supplemental = _supplemental_reconciliation(ctx, review, calculation, docs, by=by)
        d17 = _d17_review(ctx, request, calculation, supplemental, docs)
        qm = _qm_evidence(ctx, application, request, review, normalized[request], calculation, docs)
        evidence_documents = _review_documents(review, calculation, qm)
        if supplemental.get("document_id") in docs:
            evidence_documents = sorted(set(evidence_documents) | {supplemental["document_id"]})
        if not set(evidence_documents).issubset(docs):
            raise FactError("Use supporting documents recorded for this application before the review.")
        evidence = {
            **review,
            "request_id": request,
            "application_id": application,
            "as_of_date": ctx.as_of.isoformat(),
            "attested_by": by,
            "terms": normalized[request],
            "dti": rt.store.get("credit_request", request, dti.ATTRIBUTE).value["evidence"],
            "factors": factors,
            "supplemental_reconciliation": supplemental,
            "d17_review": d17,
            "qm": qm,
            "source_snapshot": atr_evidence_scope.snapshot(ctx, request),
        }
        fact = rt.store.set(
            "credit_request",
            request,
            ATTRIBUTE,
            evidence,
            source="document",
            collected_by=by,
            as_of_date=ctx.as_of,
            supporting_document_id=document,
            change_reason="Ability-to-repay review",
        )
        record_event(
            rt,
            application,
            REVIEW_EVENT,
            by=by,
            evidence=evidence_documents,
            payload={
                "credit_request_id": request,
                "evidence_fact_id": fact.fact_id,
                "calculation_id": calculation_id,
                "conclusion": conclusion,
            },
        )
        run_rules(rt, application, by=by)
    return preview(rt, request)


def record_scope(rt, request, exclusion, document, rationale, *, by):
    """Record the documentary basis for the scope of the existing transaction."""
    if exclusion not in _EXCLUSIONS or not _nonempty(rationale):
        raise FactError("Select a supported scope basis and state the document findings.")
    with transaction(rt.conn):
        application = _request(rt, request)
        if document not in _linked_document_ids(rt, application, rt.clock.now()):
            raise FactError("Link the scope review to a document of this application.")
        ctx = _context(rt)
        value = {
            "application_id": application,
            "request_id": request,
            "document_id": document,
            "as_of_date": ctx.as_of.isoformat(),
            "attested_by": by,
            "exclusion": exclusion,
            "rationale": rationale,
            "source_snapshot": atr_evidence_scope.snapshot(ctx, request, scope_only=True),
        }
        rt.store.set(
            "credit_request",
            request,
            SCOPE_ATTRIBUTE,
            value,
            source="document",
            collected_by=by,
            as_of_date=ctx.as_of,
            supporting_document_id=document,
            change_reason="Ability-to-repay scope review",
        )
        run_rules(rt, application, by=by)
    return preview(rt, request)


def assessment(rt, request, *, at=None):
    """Read the raw rule and its supporting conclusion as of the relevant day."""
    ctx = _context(rt, at.date() if at is not None else None)
    result = evaluate("AR-22", ctx, request)
    fact = rt.store.get("credit_request", request, ATTRIBUTE)
    scope = rt.store.get("credit_request", request, SCOPE_ATTRIBUTE) if at is not None else None
    if scope is not None and datetime.fromisoformat(scope.collected_at) > at:
        result = Result(INDETERMINATE, details={"scope": "unresolved"}, rationale="Scope evidence postdates closing.")
    current = (
        fact is not None
        and (at is None or datetime.fromisoformat(fact.collected_at) <= at)
        and result.details.get("general_atr_complete") is True
    )
    if current and at is not None and result.details["qm_status"] == "qualified":
        expected = date.fromisoformat(fact.value["qm"]["consummation_date"])
        if expected.year != at.year:
            result = replace(
                result,
                outcome=INDETERMINATE,
                details={**result.details, "qm_status": "unresolved", "presumption": None},
            )
    return result, fact if current else None


def preview(rt, request):
    result, fact = assessment(rt, request)
    return {
        "outcome": result.outcome,
        "details": result.details,
        "rationale": result.rationale,
        "evidence_id": fact.fact_id if fact else None,
        "conclusion": fact.value["conclusion"] if fact else None,
        "conclusion_rationale": fact.value["rationale"] if fact else None,
        "reviewed_by": fact.collected_by if fact else None,
        "d17_review": fact.value.get("d17_review") if fact else None,
    }


def act_evidence(rt, requests, *, at=None):
    """Capture the evidence versions that support an offer or the actual obligation."""
    reviewed = {}
    for request in requests:
        if rt.store.get("credit_request", request, ATTRIBUTE) is None:
            continue
        result, fact = assessment(rt, request, at=at)
        if fact is not None:
            reviewed[request] = {
                "evidence_fact_id": fact.fact_id,
                "calculation_id": fact.value["calculation_id"],
                "qm_status": result.details["qm_status"],
                "presumption": result.details["presumption"],
            }
    return reviewed


def supports_qm_appraisal_exemption(rt, request, closing):
    """Recheck a claimed exemption with current inputs and the planned regulatory year."""
    result, fact = assessment(rt, request)
    if fact is None or result.details.get("qm_status") != "qualified":
        return False
    expected = date.fromisoformat(fact.value["qm"]["consummation_date"])
    return expected.year == closing.year
