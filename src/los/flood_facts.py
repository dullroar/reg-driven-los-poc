"""Validate recorded flood facts at the shared fact-write boundary."""

from decimal import Decimal, InvalidOperation
from typing import Any

from los.errors import FactError
from los.types import UNKNOWN, money


def validate_flood_fact(conn: Any, entity: str, entity_id: str, attribute: str, value: Any) -> None:
    """Refuse malformed flood evidence before any version of a fact is changed."""
    field = f"{entity}.{attribute}"
    if (entity, attribute) == ("structure", "residential_units"):
        if value != UNKNOWN and (type(value) is not int or value < 0):
            raise FactError(f"{field}: give a nonnegative integer or Unknown.")
    elif (entity, attribute) == ("credit_request", "outstanding_principal_balance"):
        if value != UNKNOWN:
            try:
                amount = money(value)
            except InvalidOperation:
                raise FactError(f"{field}: the principal is outside the supported money range.") from None
            if amount < 0:
                raise FactError(f"{field}: the principal cannot be negative.")
    elif (entity, attribute) == ("credit_request", "flood_escrow_payment_status"):
        if value == UNKNOWN:
            return
        allowed = {"days_past_due", "prior_nonperforming", "permanently_modified", "fully_cured"}
        if not isinstance(value, dict) or set(value) - allowed:
            raise FactError(f"{field}: give an object with the documented payment status fields.")
        if "days_past_due" in value and (type(value["days_past_due"]) is not int or value["days_past_due"] < 0):
            raise FactError(f"{field}: days past due must be a nonnegative integer.")
        if any(type(value[key]) is not bool for key in allowed - {"days_past_due"} if key in value):
            raise FactError(f"{field}: the nonperforming and cure fields must be true or false.")
    elif (entity, attribute) == ("structure", "physical_building_id"):
        if not isinstance(value, str) or not value.strip() or value != value.strip() or value == UNKNOWN:
            raise FactError(f"{field}: give a nonempty stable building ID.")
    elif (entity, attribute) == ("flood_determination", "structure_id"):
        if (
            not isinstance(value, str)
            or not conn.execute(
                "SELECT 1 FROM flood_determination f JOIN structure s ON s.collateral_id = f.collateral_id"
                " WHERE f.id = ? AND s.id = ?",
                (entity_id, value),
            ).fetchone()
        ):
            raise FactError(f"{field}: select a structure of the same collateral.")
    elif (entity, attribute) == ("insurance_policy", "building_allocations"):
        if not isinstance(value, dict):
            raise FactError(f"{field}: give an object of building IDs and money text.")
        for building, amount in value.items():
            if (
                not isinstance(building, str)
                or not building.strip()
                or building != building.strip()
                or building == UNKNOWN
            ):
                raise FactError(f"{field}: each building ID must be nonempty.")
            if not isinstance(amount, str) or not amount.strip():
                raise FactError(f"{field}: each amount must be decimal money text.")
            try:
                parsed = Decimal(amount)
                if not parsed.is_finite() or parsed < 0 or parsed.as_tuple().exponent < -2:
                    raise ValueError
                money(amount)
            except (InvalidOperation, ValueError, FactError):
                raise FactError(f"{field}: give nonnegative finite amounts with at most two decimal places.") from None
