"""Aggregate analysis of a dated initial escrow account computation year."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, Inexact, localcontext

from los.spec import implements


@dataclass(frozen=True)
class Charge:
    kind: str
    amount: Decimal
    disbursement_date: date
    source: str


@dataclass(frozen=True)
class TrialMonth:
    month: date
    disbursement: Decimal
    balance: Decimal


@dataclass(frozen=True)
class EscrowEstimate:
    charges: tuple[Charge, ...]
    monthly: Decimal
    base_deposit: Decimal
    cushion: Decimal
    initial_deposit: Decimal
    trial_balance: tuple[TrialMonth, ...]


def _month(first: date, offset: int) -> date:
    year, month = divmod(first.year * 12 + first.month - 1 + offset, 12)
    month += 1
    return date(year, month, min(first.day, monthrange(year, month)[1]))


@implements("132", "231")
def estimate_escrow(
    first_payment: date,
    charges: list[Charge],
    *,
    state_limit: Decimal | None = None,
    document_limit: Decimal | None = None,
    elected_cushion: Decimal | None = None,
) -> EscrowEstimate:
    """Calculate balances without applying an unverified cents rounding policy."""
    start = first_payment
    end = _month(first_payment, 12)
    if not charges:
        raise ValueError("At least one sourced charge is required")
    for charge in charges:
        if (
            charge.kind not in {"tax", "insurance", "assessment"}
            or not charge.source.strip()
            or not charge.amount.is_finite()
            or charge.amount <= 0
            or not first_payment <= charge.disbursement_date < end
        ):
            raise ValueError("Each charge needs a source, positive amount and date in the computation year")
    total = sum((c.amount for c in charges), Decimal(0))
    try:
        with localcontext() as ctx:
            ctx.traps[Inexact] = True
            monthly = total / Decimal(12)
            maximum = total / Decimal(6)
    except Inexact as exc:
        raise ValueError("Monthly payment needs a reviewed rounding policy") from exc
    limits = [maximum]
    for limit in (state_limit, document_limit, elected_cushion):
        if limit is not None:
            if not limit.is_finite() or limit < 0:
                raise ValueError("Cushion limits must be nonnegative")
            limits.append(limit)
    cushion = min(limits)
    balance = Decimal(0)
    raw = []
    for offset in range(12):
        month = _month(start, offset)
        disbursement = sum(
            (c.amount for c in charges if month <= c.disbursement_date < _month(start, offset + 1)), Decimal(0)
        )
        balance += monthly - disbursement
        raw.append((month, disbursement, balance))
    base = max(Decimal(0), -min(row[2] for row in raw))
    return EscrowEstimate(
        tuple(charges),
        monthly,
        base,
        cushion,
        base + cushion,
        tuple(TrialMonth(m, d, b + base + cushion) for m, d, b in raw),
    )


def sourced_charge(item: dict) -> Charge:
    """Read a charge and its reviewed discount and penalty deadlines."""
    if isinstance(item.get("amount"), float):
        raise ValueError("Enter the charge amount as exact decimal text")
    if item.get("deadlines_reviewed") is not True:
        raise ValueError("Review the applicable discount and penalty deadlines")
    disbursement = date.fromisoformat(item["disbursement_date"])
    for key in ("discount_deadline", "penalty_deadline"):
        if item.get(key) and disbursement > date.fromisoformat(item[key]):
            raise ValueError("The disbursement date is after an applicable deadline")
    return Charge(item["kind"], Decimal(str(item["amount"])), disbursement, item["source"])
