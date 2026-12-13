"""Narrow documented same-asset purchase, with request-scoped version lineage."""

from datetime import date
from decimal import Decimal, InvalidOperation


def snapshot(ctx, request):
    ctx.fact("credit_request", request, "requested_amount", default=None)
    links = {}
    for link in sorted(ctx.children("credit_request", request, "collateral_link")):
        collateral = ctx.parent("collateral_link", link, "collateral")
        ctx.fact("collateral_link", link, "lien_position", default=None)
        ctx.fact("collateral", collateral, "collateral_type", default=None)
        links[link] = collateral
    allocations = sorted(ctx.children("credit_request", request, "purpose_allocation"))
    for allocation in allocations:
        for field in ("amount", "use_of_proceeds", "property_improved_or_acquired"):
            ctx.fact("purpose_allocation", allocation, field, default=None)
    return {"links": links, "allocations": allocations, "facts": dict(ctx.facts_read)}


def proves(ctx, request, payload):
    if not isinstance(payload, dict) or payload.get("credit_request_id") != request:
        return False
    if payload.get("cash_out") is not False or payload.get("purpose") not in (
        "vehicle_purchase",
        "personal_property_purchase",
    ):
        return False
    # Independent context avoids incorporating unrelated reads from AR-21.
    fresh = type(ctx)(ctx._source, ctx.as_of)
    current = snapshot(fresh, request)
    for key, value in fresh.facts_read.items():
        ctx.facts_read[key] = value
    if payload.get("scope_snapshot") != current:
        return False
    link = payload.get("collateral_link_id")
    asset = payload.get("collateral_id")
    if not isinstance(link, str) or current["links"].get(link) != asset:
        return False
    position = ctx.fact("collateral_link", link, "lien_position", default=None)
    kind = ctx.fact("collateral", asset, "collateral_type", default=None)
    amount = ctx.fact("credit_request", request, "requested_amount", default=None)
    if (
        type(position) is not int
        or position < 1
        or (payload["purpose"] == "vehicle_purchase" and kind != "motor_vehicle")
        or (payload["purpose"] == "personal_property_purchase" and kind not in ("equipment", "other"))
        or not isinstance(amount, Decimal)
        or amount <= 0
    ):
        return False
    allocations = current["allocations"]
    if not allocations:
        return False
    total = Decimal(0)
    for allocation in allocations:
        item = ctx.fact("purpose_allocation", allocation, "amount", default=None)
        use = ctx.fact("purpose_allocation", allocation, "use_of_proceeds", default=None)
        target = ctx.fact("purpose_allocation", allocation, "property_improved_or_acquired", default=None)
        expected_use = "purchase_motor_vehicle" if payload["purpose"] == "vehicle_purchase" else "machinery_equipment"
        if not isinstance(item, Decimal) or item <= 0 or use != expected_use or target != asset:
            return False
        total += item
    try:
        price = Decimal(payload.get("purchase_price", ""))
        signed = date.fromisoformat(payload.get("purchase_date", ""))
    except (ValueError, InvalidOperation, TypeError):
        return False
    return (
        price.is_finite()
        and price >= amount
        and total == amount
        and signed.isoformat() == payload.get("purchase_date")
        and signed <= ctx.as_of
        and isinstance(payload.get("source_reference"), str)
        and bool(payload["source_reference"].strip())
    )


def financed_nonpurchase_review(ctx, request, evidence):
    """An identified financed nonpurchase cost makes a purchase-only exclusion uncertain.

    The rate evidence is a staff-reviewed inventory, not a finding that the
    borrower or transaction is covered. Even stale or mismatched amounts must
    not silently validate an earlier exclusion.
    """
    if not isinstance(evidence, dict) or evidence.get("credit_request_id") != request:
        return False
    fees = evidence.get("fees")
    if not isinstance(fees, list):
        return False
    for fee in fees:
        if (
            not isinstance(fee, dict)
            or fee.get("kind") not in ("credit_insurance", "debt_cancellation", "debt_suspension")
            or fee.get("timing") != "prepaid_from_proceeds"
        ):
            continue
        try:
            amount = Decimal(fee.get("amount", ""))
        except (InvalidOperation, TypeError, ValueError):
            return True
        if not amount.is_finite() or amount < 0:
            return True
        fee_id = fee.get("fee_id")
        if not isinstance(fee_id, str) or not fee_id:
            return True
        current = ctx.fact("fee", fee_id, "amount", default=None)
        if not isinstance(current, Decimal) or not current.is_finite() or current < 0:
            return True
        # Either recorded amount can contradict the purchase-only account. A
        # current zero cannot clear an older positive without a new review.
        if amount > 0 or current > 0:
            return True
    return False
