"""Versioned evidence and calculation for a request's ATR debt-to-income ratio."""

from los.calc.dti import calculate
from los.db.connection import transaction
from los.errors import FactError
from los.runtime import Runtime
from los.workflow.events import events_of

ATTRIBUTE = "dti_evidence"
_REQUEST_TERMS = (
    "product_id",
    "credit_form",
    "reverse_mortgage",
    "requested_amount",
    "approved_amount",
    "commitment_amount",
    "note_amount",
    "term_months",
    "amortization_months",
    "first_payment_date",
    "maturity_date",
    "payment_frequency",
)
_PRICING_TERMS = (
    "note_rate",
    "rate_type",
    "index_name",
    "margin",
    "floor",
    "periodic_cap",
    "lifetime_cap",
    "adjust_frequency",
    "accrual_basis",
    "calculation_evidence",
    "apr_schedule",
)


def _scope(rt, application_id, credit_request_id):
    row = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone()
    if row is None or row["application_id"] != application_id:
        raise FactError("The credit request does not belong to the application.")


def _versions(rt, request_id):
    request_terms = ", ".join("?" for _ in _REQUEST_TERMS)
    pricing_terms = ", ".join("?" for _ in _PRICING_TERMS)
    rows = rt.conn.execute(
        "SELECT fact_id, entity, entity_id, attribute FROM fact WHERE superseded_at IS NULL AND "
        f"((entity = 'credit_request' AND entity_id = ? AND attribute IN ({request_terms})) OR "
        f"(entity = 'pricing_terms' AND attribute IN ({pricing_terms}) "
        "AND entity_id IN (SELECT id FROM pricing_terms WHERE credit_request_id = ?))) "
        "ORDER BY entity, entity_id, attribute",
        (request_id, *_REQUEST_TERMS, *_PRICING_TERMS, request_id),
    )
    return [dict(row) for row in rows]


def _check_documents(rt, application_id, evidence):
    linked = {
        event.payload.get("document_id")
        for event in events_of(rt, application_id, "application_document_recorded")
        if isinstance(event.payload.get("document_id"), str) and event.payload["document_id"]
    }
    for group in ("income", "debts"):
        for item in evidence[group]:
            verification = item.get("verification")
            if not isinstance(verification, str) or verification not in {"verified", "application_disclosed"}:
                continue
            if group == "income" and verification != "verified":
                continue
            if item.get("supporting_document_id") not in linked:
                raise FactError(f"A {group} source needs a document linked to this application.")
            if (
                group == "debts"
                and verification == "application_disclosed"
                and (
                    item.get("credit_report_document_id") not in linked
                    or item.get("absent_from_credit_report") is not True
                )
            ):
                raise FactError(
                    "Application-disclosed debt needs the reviewed credit report and its documented absence."
                )


def record(rt: Runtime, application_id: str, credit_request_id: str, evidence: dict, *, by: str):
    """Record an evidence version, including the request and pricing fact versions on file."""
    _scope(rt, application_id, credit_request_id)
    if not isinstance(evidence, dict) or not by:
        raise FactError("The calculation needs an evidence object and a named recorder.")
    if not isinstance(evidence.get("loan"), dict) or any(
        not isinstance(evidence.get(k), list) for k in ("income", "debts")
    ):
        raise FactError("Provide loan, income and debts evidence.")
    if any(not isinstance(item, dict) for k in ("income", "debts") for item in evidence[k]):
        raise FactError("Each income and debt item must be an object.")
    _check_documents(rt, application_id, evidence)
    try:
        calculate(evidence)
    except (TypeError, ValueError, ArithmeticError) as exc:
        raise FactError(f"Invalid DTI evidence: {exc}") from None
    with transaction(rt.conn):
        rt.store.set(
            "credit_request",
            credit_request_id,
            ATTRIBUTE,
            {"evidence": evidence, "source_versions": _versions(rt, credit_request_id)},
            source="staff_observed",
            collected_by=by,
            change_reason="DTI evidence updated",
        )
    return preview(rt, application_id, credit_request_id)


def preview(rt: Runtime, application_id: str, credit_request_id: str):
    """Return the current input version, calculation and source freshness."""
    _scope(rt, application_id, credit_request_id)
    fact = rt.store.get("credit_request", credit_request_id, ATTRIBUTE)
    if fact is None:
        return {"calculation_id": None, "input_version": None, "status": "missing"}
    value = fact.value
    versions = _versions(rt, credit_request_id)
    stale = versions != value["source_versions"]
    result = calculate(value["evidence"])
    if stale:
        result["status"] = "stale"
        result["exclusions"].append("Request or pricing facts changed after the evidence was recorded.")
    return {
        "calculation_id": fact.fact_id,
        "input_version": fact.fact_id,
        **result,
        "payment_basis": value["evidence"]["loan"],
        "source_versions": value["source_versions"],
        "stale": stale,
    }
