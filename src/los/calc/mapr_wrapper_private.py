"""Documented prepaid closed-end MLA charges with exact threshold comparison."""

from dataclasses import dataclass
from decimal import Decimal, DecimalException

from los.calc.apr import apr
from los.calc.mapr_draft import Charge, assess_mapr

KINDS = frozenset(
    {
        "finance_charge",
        "credit_insurance",
        "debt_cancellation",
        "debt_suspension",
        "ancillary",
        "application_fee",
        "participation_fee",
    }
)


@dataclass(frozen=True)
class Fee:
    fee_id: str
    request_id: str
    kind: str
    amount: Decimal
    source_id: str
    borrower_charged: bool | None
    credit_connected: bool | None
    timing: str


@dataclass(frozen=True)
class Quote:
    status: str
    display_percent: Decimal | None = None
    fee_ids: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    reason: str = ""


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def quote(
    request_id,
    principal,
    payments,
    fees,
    *,
    schedule_verified,
    fees_complete,
    credit_form="closed_end",
    periods_per_year=12,
    lender_is_federal_credit_union_or_insured_depository=None,
    lender_source_id=None,
    maximum_percent=Decimal("36"),
):
    """Classify known staff-evidenced fees, then compare exact cap and separately present APR.

    Does not establish coverage, verify source documents, or compute unsupported fee timing.
    """
    review = Quote("review", reason="The schedule or charge evidence needs review.")
    if (
        not _text(request_id)
        or credit_form != "closed_end"
        or not isinstance(fees, (list, tuple))
        or fees_complete is not True
        or schedule_verified is not True
    ):
        return review
    seen = set()
    converted = []
    for item in fees:
        if (
            not isinstance(item, Fee)
            or not _text(item.fee_id)
            or item.fee_id in seen
            or item.request_id != request_id
            or item.kind not in KINDS
            or not _text(item.source_id)
            or item.borrower_charged is not True
            or item.credit_connected is not True
            or item.timing != "prepaid_from_proceeds"
            or not isinstance(item.amount, Decimal)
            or not item.amount.is_finite()
            or item.amount < 0
        ):
            return review
        if item.kind == "application_fee" and (
            lender_is_federal_credit_union_or_insured_depository is not False or not _text(lender_source_id)
        ):
            return review
        seen.add(item.fee_id)
        converted.append(Charge(item.amount, "included_prepaid", item.source_id))
    result = assess_mapr(
        amount_advanced=principal,
        payments=payments,
        charges=converted,
        schedule_verified=schedule_verified,
        periods_per_year=periods_per_year,
        charges_complete=fees_complete,
        maximum_percent=maximum_percent,
    )
    if result.status == "review":
        return Quote("review", reason=result.reason)
    try:
        net = principal - sum((item.amount for item in fees), Decimal(0))
        displayed = apr(net, payments, periods_per_year)
    except (DecimalException, ValueError, ArithmeticError, TypeError, OverflowError):
        return review
    if not displayed.is_finite():
        return review
    return Quote(result.status, displayed, tuple(item.fee_id for item in fees), tuple(item.source_id for item in fees))
