"""Positive-only federal lender connection for Regulation X."""

import re
from decimal import Decimal, InvalidOperation

from los.rules.respa_transaction import iso_date


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _direct(item, as_of, maker_id=None, *, volume_limit=Decimal("1000000")):
    if not isinstance(item, dict) or not _text(item.get("source")):
        return False
    kind = item.get("kind")
    if maker_id is not None and item.get("maker_id") != maker_id:
        return False
    if kind == "regulated_or_insured":
        return (
            _text(item.get("maker_id"))
            and item.get("funds_this_loan") is True
            and _text(item.get("federal_agency"))
            and (item.get("regulated_by_federal_agency") is True or item.get("federally_insured_accounts") is True)
        )
    if kind == "federal_assistance":
        return (
            _text(item.get("federal_party_id"))
            and item.get("applies_to_this_loan") is True
            and item.get("activity")
            in ("made", "insured", "guaranteed", "supplemented", "assisted", "federal_housing_program")
        )
    if kind == "agency_sale_intent":
        return (
            _text(item.get("originating_lender_id"))
            and item.get("intended_sale") is True
            and (
                item.get("buyer") in ("fannie_mae", "ginnie_mae", "freddie_mac", "freddie_mac_successor")
                or (item.get("buyer") == "freddie_mac_intermediary" and item.get("freddie_mac_will_purchase") is True)
            )
        )
    if kind == "creditor_volume":
        start = iso_date(item.get("period_start"))
        end = iso_date(item.get("period_end"))
        amount = item.get("annual_residential_real_estate_loans")
        if (
            not _text(item.get("maker_id"))
            or item.get("funds_this_loan") is not True
            or item.get("is_creditor") is not True
            or item.get("state_agency_or_instrumentality") is not False
            or not start
            or not end
            or not as_of
            or not start <= end <= as_of
            or (end - start).days not in (364, 365)
            or item.get("annual_period_applies_to_this_loan") is not True
            or not isinstance(amount, str)
            or re.fullmatch(r"[0-9]{1,15}(\.[0-9]{1,2})?", amount) is None
        ):
            return False
        try:
            number = Decimal(amount)
            return volume_limit is not None and number.is_finite() and number > volume_limit
        except (InvalidOperation, ValueError):
            return False
    return False


def _maker(value, as_of, *, volume_limit=Decimal("1000000")):
    if not isinstance(value, dict) or not _text(value.get("maker_id")):
        return False
    basis = value.get("basis")
    return (
        isinstance(basis, dict)
        and basis.get("funds_this_loan") is True
        and (basis.get("kind") != "agency_sale_intent" or basis.get("originating_lender_id") == value["maker_id"])
        and _direct(basis, as_of, value["maker_id"], volume_limit=volume_limit)
    )


def _limb(item, as_of, *, volume_limit=Decimal("1000000")):
    if _direct(item, as_of, volume_limit=volume_limit):
        return True
    if not isinstance(item, dict) or not _text(item.get("source")):
        return False
    if item.get("kind") == "dealer_origination":
        return _text(item.get("dealer_id")) and item.get("originated_this_loan") is True
    if item.get("kind") == "broker_origination":
        return (
            _text(item.get("broker_id"))
            and item.get("originated_this_loan") is True
            and item.get("assignment_to_maker") is True
            and _maker(item.get("maker"), as_of, volume_limit=volume_limit)
        )
    if item.get("kind") == "reverse_mortgage":
        return (
            item.get("reverse_mortgage") is True
            and item.get("issued_by_maker") is True
            and _maker(item.get("maker"), as_of, volume_limit=volume_limit)
        )
    return False


def qualifies(record, request_id, *, contract=False, volume_limit=Decimal("1000000")):
    """Return True for a proved path; otherwise None. No all-negative inference."""
    if not isinstance(record, dict) or record.get("request_id") != request_id:
        return None
    as_of = iso_date(record.get("as_of_date"))
    if contract:
        funding = record.get("contract_funding")
        if (
            isinstance(funding, dict)
            and _text(funding.get("source"))
            and funding.get("funded_this_contract") is True
            and _maker(funding.get("maker"), as_of, volume_limit=volume_limit)
        ):
            return True
        return None
    limbs = record.get("limbs")
    return (
        True
        if isinstance(limbs, list) and any(_limb(item, as_of, volume_limit=volume_limit) for item in limbs)
        else None
    )
