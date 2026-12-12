"""Validate dated account evidence for each applicable request."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from los.calc.escrow import estimate_escrow, sourced_charge
from los.clock import INSTITUTION_ZONE
from los.rules.determinations import current, effective_outcome
from los.runtime import Runtime
from los.workflow.events import Event


def valid_account(rt: Runtime, event: Event, *, current_terms: bool = True) -> bool:
    """Recompute the analysis and check the recorded sources and scope."""
    p = event.payload
    try:
        request = p["credit_request_id"]
        row = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
        if row is None or row[0] != event.application_id or type(p["loan_condition"]) is not bool:
            return False
        first = date.fromisoformat(p["first_payment_date"])
        if first <= event.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date():
            return False
        analysis = datetime.fromisoformat(p["analysis_at"])
        if analysis.tzinfo is None or analysis.utcoffset() is None or analysis >= event.occurred_at:
            return False
        documents = [p["account_document_id"], p["analysis_document_id"]] + [
            item["document_id"] for item in p["charges"]
        ]
        if p.get("payment_basis") is not None:
            if p.get("payment_basis") not in ("mortgage_total", "principal_interest") or not p.get(
                "payment_document_id"
            ):
                return False
            documents.append(p["payment_document_id"])
        if tuple(documents) != event.evidence_document_ids or any(
            rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone() is None for doc in documents
        ):
            return False
        mortgage = Decimal(p["mortgage_payment"])
        if not mortgage.is_finite() or mortgage <= 0:
            return False
        charges = [sourced_charge(item) for item in p["charges"]]
        limits = {key: Decimal(value) for key, value in p["limits"].items()}
        if set(limits) - {"state_limit", "document_limit", "elected_cushion"}:
            return False
        estimate = estimate_escrow(first, charges, **limits)
        other = Decimal(p["other_monthly"])
        if not other.is_finite() or other < 0:
            return False
        return (
            not current_terms
            or payment_conflict(
                rt,
                request,
                first,
                mortgage,
                loan_condition=p["loan_condition"],
                monthly=estimate.monthly,
                payment_basis=p.get("payment_basis"),
                other_monthly=other,
            )
            is None
        )
    except (KeyError, ValueError, TypeError, InvalidOperation):
        return False


def complete_accounts(
    rt: Runtime, application_id: str, events: list[Event], *, as_of: datetime | None = None
) -> list[Event]:
    """Return one completion event only when every applicable request has proof."""
    requests = [
        row[0] for row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application_id,))
    ]
    required = []
    for request in requests:
        determination = current(rt.conn, "AR-05", request)
        outcome = effective_outcome(rt.conn, "AR-05", request)
        if (
            determination is None
            or outcome is None
            or outcome == "indeterminate"
            or determination.details.get("escrow_required") is True
        ):
            required.append(request)
    cutoff = as_of or rt.clock.now()
    valid = [
        event
        for event in events
        if (event.occurred_at < cutoff if as_of is not None else event.occurred_at <= cutoff)
        and event.recorded_at <= rt.clock.now()
        and valid_account(rt, event)
    ]
    matched = [
        next((e for e in reversed(valid) if e.payload["credit_request_id"] == request), None) for request in required
    ]
    if not required or any(event is None for event in matched):
        return []
    return [max(matched, key=lambda event: (event.occurred_at, event.event_id))]


def payment_conflict(
    rt: Runtime,
    request: str,
    first: date,
    mortgage: Decimal,
    *,
    loan_condition: bool,
    monthly: Decimal,
    payment_basis: str | None,
    other_monthly: Decimal,
) -> str | None:
    """Require review when current request facts or terms disagree with the account."""
    from los.workflow.terms import current_terms

    fact = rt.store.get("credit_request", request, "first_payment_date")
    if loan_condition and fact and fact.value != first:
        return "The first payment date conflicts with the request fact."
    terms = next(
        (
            current_terms(rt, request, stage)
            for stage in ("booked", "executed", "approved")
            if current_terms(rt, request, stage) is not None
        ),
        None,
    )
    if loan_condition and terms and terms["first_payment_date"] != first:
        return "The first payment date conflicts with recorded terms."
    if terms:
        if payment_basis == "mortgage_total":
            expected = terms["payment_amount"]
        elif payment_basis == "principal_interest":
            expected = terms["payment_amount"] + monthly + other_monthly
        else:
            return "The payment basis for recorded terms needs review."
        if expected != mortgage:
            return "The mortgage payment conflicts with recorded terms and needs review."
    return None
