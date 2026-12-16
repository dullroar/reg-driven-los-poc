"""Transaction exceptions and the assistance route under 12 CFR 1024.5."""

import re
from datetime import date
from decimal import Decimal, InvalidOperation

_CONSTRUCTION_OVERRIDES = (
    "used_as_same_lender_permanent",
    "convertible_same_lender",
    "first_user_title_transfer",
    "same_lender_permanent_commitment",
)
_PURPOSES = {"home_buyer_assistance", "rehabilitation", "energy_efficiency", "foreclosure_prevention"}
_DISCLOSURES = {"1026.18", "1026.19(e)(f)"}
SCOPE_INPUTS = frozenset(
    ("requested_amount", "term_months", "maturity_date", "initial_construction_of_dwelling", "bridge_loan")
)


def scope_versions(ctx, request, record):
    """Track the current loan facts material to the attested construction or assistance basis."""
    kind = record.get("kind")
    fields = []
    if kind in ("bridge", "construction"):
        fields.extend(("term_months", "maturity_date", "initial_construction_of_dwelling", "bridge_loan"))
    versions = {}
    for name in fields:
        ctx.fact("credit_request", request, name, default=None)
        key = f"credit_request:{request}:{name}"
        versions[key] = ctx.facts_read.get(key)
    return versions


def iso_date(value):
    if not isinstance(value, str):
        return None
    try:
        result = date.fromisoformat(value)
    except ValueError:
        return None
    return result if result.isoformat() == value else None


def two_year_limit(start, years=2):
    try:
        return start.replace(year=start.year + years) if start else None
    except ValueError:
        return None  # No inferred leap-day anniversary.


def _construction(record, years=2):
    if record.get("residential_1_4_construction") is True and any(
        record.get(k) is True for k in _CONSTRUCTION_OVERRIDES
    ):
        return "no_exception"
    if record.get("temporary_financing") is False:
        return "no_exception"
    if record.get("temporary_financing") is not True or any(
        record.get(k) is not False for k in _CONSTRUCTION_OVERRIDES
    ):
        return "unknown"
    rehab = record.get("new_or_rehab_1_4")
    if rehab is False:
        return "exempt"
    if rehab is not True:
        return "unknown"
    builder = record.get("bona_fide_builder")
    if builder is True:
        return "exempt"
    start = iso_date(record.get("term_start"))
    end = iso_date(record.get("term_end"))
    limit = two_year_limit(start, years)
    if not start or not end or not limit or end < start:
        return "unknown"
    if end < limit:
        return "exempt"
    return "no_exception" if builder is False else "unknown"


def _vacant(record, linked_modes, security_complete, years=2):
    link = record.get("collateral_link_id")
    mode = linked_modes.get(link) if isinstance(link, str) else None
    if mode not in ("vacant_land", "future_structure"):
        return "unknown"
    # Do not exempt a mixed-property loan based on one vacant parcel.
    other_residential = any(
        item != link and other in ("present", "future_structure") for item, other in linked_modes.items()
    )
    structure_loan = record.get("structure_loan_secured_by_property")
    using_proceeds = record.get("using_loan_proceeds")
    complete = record.get("placement_plan_complete") is True
    if structure_loan is True:
        return "no_exception" if mode == "future_structure" and using_proceeds is True else "unknown"
    if structure_loan is not False:
        return "unknown"
    if using_proceeds is False and mode == "vacant_land" and complete and not other_residential and security_complete:
        return "exempt"
    if mode != "future_structure" or using_proceeds is not True or record.get("settlement_date_kind") != "actual":
        return "unknown"
    settled = iso_date(record.get("settlement_date"))
    placement = iso_date(record.get("placement_on"))
    limit = two_year_limit(settled, years)
    if not settled or not placement or not limit or placement < settled:
        return "unknown"
    if placement <= limit:
        return "no_exception"
    return "exempt" if complete and not other_residential and security_complete else "unknown"


def assess_exception(record, linked_modes, *, security_complete=False, construction_years=2, vacant_years=2):
    """Return whether the documented transaction establishes a (b)(3)–(7) exception.

    No exception is not proof of a qualified loan. The caller independently
    verifies real-property or funded-contract evidence and a qualifying lender.
    """
    kind = record.get("kind")
    if kind in ("ordinary", "funded_land_contract"):
        return "no_exception"
    if kind == "bridge":
        if (
            record.get("bridge_or_swing") is True
            and record.get("temporary_financing") is True
            and record.get("construction_financing") is False
            and "present" in linked_modes.values()
            and not any(record.get(k) is True for k in _CONSTRUCTION_OVERRIDES)
        ):
            return "exempt"
        return "unknown"
    if kind == "construction":
        return _construction(record, construction_years)
    if kind == "vacant":
        return _vacant(record, linked_modes, security_complete, vacant_years)
    if kind == "assumption":
        if record.get("existing_federally_related_loan") is not True:
            return "unknown"
        right = record.get("approval_right")
        required = record.get("approval_required")
        obtained = record.get("approval_obtained")
        if right is False and required is not True and obtained is not True:
            return "exempt"
        if right is True and required is True and obtained is True:
            return "no_exception"
        return "unknown"
    if kind == "conversion":
        if record.get("existing_federally_related_loan") is not True:
            return "unknown"
        consistent = record.get("consistent_with_original")
        new_note = record.get("new_note")
        if consistent is True and new_note is False:
            return "exempt"
        if consistent is False or new_note is True:
            return "no_exception"
        return "unknown"
    if kind == "secondary_transfer":
        table_funded = record.get("table_funded")
        first_dealer_assignment = record.get("first_dealer_assignment")
        if table_funded is True or first_dealer_assignment is True:
            return "no_exception"
        if table_funded is False and first_dealer_assignment is False and record.get("bona_fide_secondary") is True:
            return "exempt"
    return "unknown"


def _money_cents(value):
    # Only documented, nonnegative conventional dollar amounts are accepted.
    if not isinstance(value, str) or re.fullmatch(r"[0-9]{1,15}(\.[0-9]{1,2})?", value) is None:
        return None
    whole, _, fraction = value.partition(".")
    return int(whole) * 100 + int(fraction.ljust(2, "0"))


def qualify_assistance(record, *, subordinate_lien, executed_terms=None):
    """Check documented 1026.3(h) predicates, independently of general coverage."""
    if record is False or subordinate_lien is False:
        return False
    if not isinstance(record, dict) or not isinstance(record.get("source"), str) or not record["source"].strip():
        return None
    marks = [
        subordinate_lien,
        *(
            record.get(k)
            for k in (
                "contract_no_interest",
                "costs_only_permitted",
                "fees_bona_fide_reasonable",
                "disclosure_complies",
            )
        ),
    ]
    if any(mark is False for mark in marks):
        return False
    if any(mark is not True for mark in marks):
        return None
    purpose = record.get("assistance_purpose")
    disclosure = record.get("disclosure_provided")
    if not isinstance(purpose, str) or purpose not in _PURPOSES:
        return None
    if not isinstance(disclosure, str) or disclosure not in _DISCLOSURES:
        return None
    condition = record.get("repayment_condition")
    if condition == "deferred_20_years":
        years = record.get("minimum_deferral_years")
        if type(years) is not int or years < 0:
            return None
        if years < 20:
            return False
    elif condition == "forgiven_with_permitted_conditions":
        if iso_date(record.get("forgiveness_date_certain")) is None:
            return None
        permitted = record.get("ownership_and_occupancy_conditions_only")
        if permitted is not True:
            return False if permitted is False else None
    elif condition not in ("deferred_until_sale", "deferred_until_not_principal"):
        return None
    amount = _money_cents(record.get("credit_extended"))
    application = _money_cents(record.get("application_fee"))
    counseling = _money_cents(record.get("counseling_fee"))
    if not amount or application is None or counseling is None:
        return None
    executed_amount = _money_cents(executed_terms.get("amount")) if isinstance(executed_terms, dict) else None
    try:
        executed_rate = Decimal(executed_terms.get("rate")) if isinstance(executed_terms, dict) else None
        if executed_rate is None or not executed_rate.is_finite() or executed_rate != 0:
            return None
    except (InvalidOperation, ValueError, TypeError):
        return None
    if not executed_amount or amount != executed_amount:
        return None
    return (application + counseling) * 100 < amount
