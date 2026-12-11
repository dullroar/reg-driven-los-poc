"""Arithmetic for documented closing-cost tolerance inputs.

The caller must establish the applicable baseline and the final, request-scoped
charges. This module does not decide whether a revision is legally effective.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from los.spec import implements

ZERO = Decimal("0")


@dataclass(frozen=True)
class Charge:
    id: str
    bucket: str
    baseline: Decimal
    final: Decimal
    obtained: bool | None = None


@dataclass(frozen=True)
class ToleranceResult:
    zero_excess: Decimal
    group_excess: Decimal
    credit_excess: Decimal
    refund: Decimal
    zero_charge_excesses: dict[str, Decimal] = field(default_factory=dict)

    @property
    def total_excess(self) -> Decimal:
        """Exact unrounded excess before any separately documented refund."""
        return self.zero_excess + self.group_excess + self.credit_excess


@implements("077")
def calculate_tolerance(
    charges: list[Charge],
    *,
    estimated_credits: Decimal,
    actual_credits: Decimal,
    prior_refund: Decimal = ZERO,
) -> ToleranceResult | None:
    """Calculate the remaining cure; return None when a service's status is unknown."""
    amounts = (estimated_credits, actual_credits, prior_refund)
    if any(not isinstance(amount, Decimal) or not amount.is_finite() or amount < 0 for amount in amounts):
        raise ValueError("Credit and refund amounts must be nonnegative finite Decimals")
    zero = group_baseline = group_final = ZERO
    seen = set()
    zero_charge_excesses = {}
    for charge in charges:
        if not charge.id or charge.id in seen:
            raise ValueError("Charge identities must be unique")
        seen.add(charge.id)
        if charge.bucket not in {"zero", "ten_percent_aggregate", "no_limit"}:
            raise ValueError("Unknown tolerance class")
        if any(not isinstance(n, Decimal) or not n.is_finite() or n < 0 for n in (charge.baseline, charge.final)):
            raise ValueError("Charge amounts must be nonnegative finite Decimals")
        if charge.bucket == "zero":
            excess = max(ZERO, charge.final - charge.baseline)
            zero_charge_excesses[charge.id] = excess
            zero += excess
        elif charge.bucket == "ten_percent_aggregate":
            if charge.obtained is None:
                return None
            if not charge.obtained and charge.final != ZERO:
                raise ValueError("An unobtained service cannot have a final charge")
            if charge.obtained:
                group_baseline += charge.baseline
                group_final += charge.final
    group = max(ZERO, group_final - Decimal("1.10") * group_baseline)
    credit = max(ZERO, estimated_credits - actual_credits)
    return ToleranceResult(zero, group, credit, max(ZERO, zero + group + credit - prior_refund), zero_charge_excesses)
