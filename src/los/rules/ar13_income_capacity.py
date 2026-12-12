"""Applicability of the separate FCA property income-capacity duty."""

from los.rules.base import RuleContext


def income_capacity_duty(
    ctx: RuleContext, link_id: str, *, applicable: bool
) -> tuple[bool | None, str, tuple[str, ...]]:
    """Assess section 614.4265(c) for one real-property collateral link.

    A result of True decides applicability, not whether documentation was completed.
    """
    if not applicable:
        return False, "The property income-capacity test does not apply to this transaction.", ()
    reference = f"collateral_link:{link_id}:income_capacity_basis"
    basis = ctx.fact("collateral_link", link_id, "income_capacity_basis", default=None)
    if not isinstance(basis, dict) or not isinstance(basis.get("reference"), str) or not basis["reference"].strip():
        return None, "Document the property income-capacity basis for this collateral.", (reference,)

    def member(name: str) -> bool | None:
        value = basis.get(name)
        return value if type(value) is bool else None

    integral = member("integral_to_primary_repayment")
    supports = member("supports_primary_repayment")
    rental = member("rental_market_appeal")
    agriculture = member("integral_to_agricultural_or_aquatic_operation")
    lien = ctx.fact("collateral_link", link_id, "statutorily_required_lien", default=None)
    lien = lien if type(lien) is bool else None

    def conjunction(*values: bool | None) -> bool | None:
        if False in values:
            return False
        return True if all(value is True for value in values) else None

    first = conjunction(integral, supports)
    second = conjunction(
        None if integral is None else not integral,
        None if supports is None else not supports,
        rental,
        lien,
        agriculture,
    )
    if first is True or second is True:
        return True, "The property income and debt-servicing capacity must be documented.", ()
    if first is False and second is False:
        return False, "The recorded property facts do not meet either income-capacity condition.", ()
    missing = []
    if (first is None and (integral is None or supports is None)) or (
        second is None and any(value is None for value in (integral, supports, rental, agriculture))
    ):
        missing.append(reference)
    if second is None and lien is None:
        missing.append(f"collateral_link:{link_id}:statutorily_required_lien")
    return None, "The property income-capacity applicability is not established.", tuple(missing)
