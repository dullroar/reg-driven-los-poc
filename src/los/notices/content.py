"""The data that the notices N-04 to N-11 print.

Specification Part II section 8. Each function reads facts, determinations and parameters, and returns the
dictionary that `render` needs. A value that the notice prints and that is not on file is an error
(`FactError`); no notice goes out with a blank. The first three notices are in `render.py`.

Every function has the form `<id>_data(rt, application_id, credit_request_id=None) -> dict`. When no credit
request is named, the application must have exactly one.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from los.errors import ControlError, FactError
from los.notices.render import ADVERSE_DECISIONS, _fact, _param, _ranked_reasons
from los.runtime import Runtime
from los.spec import implements

SUMMARY_LINE = "Summary for the demonstration. This is not the regulatory form."
_NOT_RECORDED = "not yet recorded"


# -- readers -----------------------------------------------------------------------------------------


def _children(rt: Runtime, table: str, column: str, parent_id: str) -> list[str]:
    rows = rt.conn.execute(f'SELECT id FROM "{table}" WHERE "{column}" = ? ORDER BY id', (parent_id,)).fetchall()
    return [row["id"] for row in rows]


def _label(rt: Runtime, code_set: str, code: Any) -> str:
    """Return the label of a code. A code set or a code that the catalog lacks gives the code as text."""
    try:
        for value in rt.catalog.codes(code_set):
            if value.code == code:
                return value.label
    except KeyError:
        pass
    return str(code)


def _optional(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    fact = rt.store.get(entity, entity_id, attribute)
    return None if fact is None or fact.value == "Unknown" else fact.value


def _credit_request(rt: Runtime, application_id: str, credit_request_id: str | None) -> str:
    requests = _children(rt, "credit_request", "application_id", application_id)
    if credit_request_id is not None:
        if credit_request_id not in requests:
            raise FactError(f"The credit request '{credit_request_id}' is not in the application '{application_id}'.")
        return credit_request_id
    if len(requests) != 1:
        raise FactError(
            f"The application '{application_id}' has {len(requests)} credit requests. Name the credit request."
        )
    return requests[0]


def _pricing_terms(rt: Runtime, credit_request_id: str) -> str:
    """Return the pricing terms with the latest rate set date (the same reading as AR-05)."""
    rows = _children(rt, "pricing_terms", "credit_request_id", credit_request_id)
    if not rows:
        raise FactError(f"The credit request '{credit_request_id}' has no pricing terms on file.")
    dated = [(_optional(rt, "pricing_terms", row, "rate_set_date"), row) for row in rows]
    return max(dated, key=lambda item: (item[0] is not None, str(item[0] or ""), item[1]))[1]


def _collaterals(rt: Runtime, credit_request_id: str) -> list[str]:
    links = _children(rt, "collateral_link", "credit_request_id", credit_request_id)
    found = []
    for link in links:
        row = rt.conn.execute("SELECT collateral_id FROM collateral_link WHERE id = ?", (link,)).fetchone()
        if row["collateral_id"] not in found:
            found.append(row["collateral_id"])
    return found


def _place(rt: Runtime, collateral_id: str) -> str:
    address = _optional(rt, "collateral", collateral_id, "address")
    state = _optional(rt, "collateral", collateral_id, "state")
    county = _optional(rt, "collateral", collateral_id, "county_fips")
    parts: list[str] = []
    if isinstance(address, dict):
        parts.extend(str(part) for part in address.values() if part)
    elif address:
        parts.append(str(address))
    if state:
        parts.append(str(state))
    if county:
        parts.append(f"county code {county}")
    if not parts:
        raise FactError(f"The notice needs the address or the location of the collateral '{collateral_id}'.")
    return ", ".join(parts)


def _money(value: Decimal) -> str:
    return f"{Decimal(value):,.2f}"


def _flood_determination(rt: Runtime, credit_request_id: str) -> tuple[str, str]:
    """Return `(collateral_id, flood_determination_id)` of the first collateral in a special flood hazard area."""
    for collateral_id in _collaterals(rt, credit_request_id):
        for found in _children(rt, "flood_determination", "collateral_id", collateral_id):
            if _optional(rt, "flood_determination", found, "in_sfha") == "Y":
                return collateral_id, found
    raise ControlError(
        "No collateral of the credit request is in a special flood hazard area. The flood notice does not apply.",
        spec_ids=("N-06", "N-07"),
    )


def _borrower_name(rt: Runtime, application_id: str) -> str:
    party_id = _optional(rt, "application", application_id, "notice_recipient_party_id")
    if party_id is None:
        rows = _children(rt, "application_party", "application_id", application_id)
        if not rows:
            raise FactError(f"The application '{application_id}' has no party.")
        party_id = rt.conn.execute("SELECT party_id FROM application_party WHERE id = ?", (rows[0],)).fetchone()[
            "party_id"
        ]
    return str(_fact(rt, "party", party_id, "legal_name"))


# -- N-04 --------------------------------------------------------------------------------------------

_OPTION_RIGHTS = (
    "You may ask us in writing to explain any term of this option before you accept it.",
    "You may decline this option and choose another option in this disclosure.",
)


def _adjustable_terms(rt: Runtime, terms_id: str) -> dict[str, Any]:
    """The content of 12 CFR 617.7130(b): when, how much, how often, the limits and the factors."""
    external = _fact(rt, "pricing_terms", terms_id, "externally_published_index")
    return {
        "index": _label(rt, "pricing_terms.index_name", _fact(rt, "pricing_terms", terms_id, "index_name")),
        "margin": _fact(rt, "pricing_terms", terms_id, "margin"),
        "first_adjust_date": _fact(rt, "pricing_terms", terms_id, "first_adjust_date").isoformat(),
        "frequency": _label(
            rt, "pricing_terms.adjust_frequency", _fact(rt, "pricing_terms", terms_id, "adjust_frequency")
        ),
        "periodic_cap": _fact(rt, "pricing_terms", terms_id, "periodic_cap"),
        "lifetime_cap": _fact(rt, "pricing_terms", terms_id, "lifetime_cap"),
        "floor": _optional(rt, "pricing_terms", terms_id, "floor"),
        "factors": _fact(rt, "pricing_terms", terms_id, "adjustment_factors"),
        "external_index": bool(external),
    }


@implements("N-04")
def n04_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-04, the FCA initial disclosure, for one credit request."""
    request_id = _credit_request(rt, application_id, credit_request_id)
    terms_id = _pricing_terms(rt, request_id)
    rate_type = _fact(rt, "pricing_terms", terms_id, "rate_type")
    stock = []
    for stock_id in _children(rt, "stock_purchase", "credit_request_id", request_id):
        stock.append(
            {
                "stock_class": _label(
                    rt, "stock_purchase.stock_class", _fact(rt, "stock_purchase", stock_id, "stock_class")
                ),
                "amount": _fact(rt, "stock_purchase", stock_id, "amount"),
                "included_in_eir": bool(_fact(rt, "stock_purchase", stock_id, "included_in_eir")),
            }
        )
    charges = []
    for fee_id in _children(rt, "fee", "credit_request_id", request_id):
        if _fact(rt, "fee", fee_id, "origination_charge_for_eir"):
            charges.append(
                {
                    "fee_type": _label(rt, "fee.fee_type", _fact(rt, "fee", fee_id, "fee_type")),
                    "amount": _fact(rt, "fee", fee_id, "amount"),
                }
            )
    options = []
    for option_id in _children(rt, "credit_request", "application_id", application_id):
        prepayment = _optional(rt, "credit_request", option_id, "prepayment_terms")
        options.append(
            {
                "name": _label(rt, "credit_request.product_id", _fact(rt, "credit_request", option_id, "product_id")),
                "amount": _fact(rt, "credit_request", option_id, "requested_amount"),
                "term_months": _fact(rt, "credit_request", option_id, "term_months"),
                "payment_frequency": _label(
                    rt, "credit_request.payment_frequency", _fact(rt, "credit_request", option_id, "payment_frequency")
                ),
                "prepayment": prepayment or "No prepayment penalty is on file for this option.",
                "rights": list(_OPTION_RIGHTS),
            }
        )
    return {
        "creditor_name": _param(rt, "institution_name"),
        "note_rate": _fact(rt, "pricing_terms", terms_id, "note_rate"),
        "eir": _fact(rt, "pricing_terms", terms_id, "eir"),
        "stock": stock,
        "stock_total": sum((item["amount"] for item in stock), Decimal("0")),
        "stock_in_eir_total": sum((item["amount"] for item in stock if item["included_in_eir"]), Decimal("0")),
        "charges": charges,
        "charges_total": sum((item["amount"] for item in charges), Decimal("0")),
        "options": options,
        "adjustable": None if rate_type == "fixed" else _adjustable_terms(rt, terms_id),
    }


# -- N-05, N-10 --------------------------------------------------------------------------------------


@implements("N-05")
def n05_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-05. The notice applies when the institution offers differential rates."""
    if _param(rt, "offers_differential_rates") is not True:
        raise ControlError(
            "The institution does not offer differential rates. N-05 does not apply.", spec_ids=("N-05",)
        )
    return {"creditor_name": _param(rt, "institution_name")}


@implements("N-10")
def n10_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-10. The notice holds no monitoring information (it is restricted data)."""
    return {"creditor_name": _param(rt, "institution_name")}


# -- N-06, N-07 --------------------------------------------------------------------------------------


@implements("N-06")
def n06_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-06 from the flood determination of the collateral in a flood hazard area."""
    request_id = _credit_request(rt, application_id, credit_request_id)
    collateral_id, determination_id = _flood_determination(rt, request_id)
    participates = _fact(rt, "flood_determination", determination_id, "community_participates")
    if participates not in ("Y", "N"):
        raise FactError("The flood notice needs to know if the community takes part in the NFIP.")
    return {
        "creditor_name": _param(rt, "institution_name"),
        "property": _place(rt, collateral_id),
        "flood_zone": _label(
            rt, "flood_determination.flood_zone", _fact(rt, "flood_determination", determination_id, "flood_zone")
        ),
        "community_participates": participates == "Y",
    }


@implements("N-07")
def n07_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-07. The notice goes out only when AR-16 sets `escrow_required`."""
    request_id = _credit_request(rt, application_id, credit_request_id)
    collateral_id, determination_id = _flood_determination(rt, request_id)
    if _fact(rt, "flood_determination", determination_id, "escrow_required") is not True:
        raise ControlError("AR-16 does not require a flood escrow. N-07 does not apply.", spec_ids=("N-07", "AR-16"))
    return {"creditor_name": _param(rt, "institution_name"), "property": _place(rt, collateral_id)}


# -- N-08 --------------------------------------------------------------------------------------------


def _summary(rt: Runtime, application_id: str, credit_request_id: str | None) -> dict[str, Any]:
    request_id = _credit_request(rt, application_id, credit_request_id)
    terms_id = _pricing_terms(rt, request_id)
    fees = []
    for fee_id in _children(rt, "fee", "credit_request_id", request_id):
        fees.append(
            {
                "fee_type": _label(rt, "fee.fee_type", _fact(rt, "fee", fee_id, "fee_type")),
                "amount": _fact(rt, "fee", fee_id, "amount"),
                "bucket": _label(rt, "fee.tolerance_bucket", _fact(rt, "fee", fee_id, "tolerance_bucket")),
            }
        )
    return {
        "summary_line": SUMMARY_LINE,
        "creditor_name": _param(rt, "institution_name"),
        "loan_amount": _fact(rt, "credit_request", request_id, "requested_amount"),
        "term_months": _fact(rt, "credit_request", request_id, "term_months"),
        "note_rate": _fact(rt, "pricing_terms", terms_id, "note_rate"),
        "apr": _optional(rt, "pricing_terms", terms_id, "apr") or _NOT_RECORDED,
        "payment_frequency": _label(
            rt, "credit_request.payment_frequency", _fact(rt, "credit_request", request_id, "payment_frequency")
        ),
        "fees": fees,
        "fees_total": sum((item["amount"] for item in fees), Decimal("0")),
        "first_payment_date": _fact(rt, "credit_request", request_id, "first_payment_date").isoformat(),
        "maturity_date": _fact(rt, "credit_request", request_id, "maturity_date").isoformat(),
        "request_id": request_id,
    }


@implements("N-08")
def n08_le_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of the Loan Estimate summary sheet: terms, fees with tolerance buckets and dates."""
    data = _summary(rt, application_id, credit_request_id)
    expiry = _optional(rt, "pricing_terms", _pricing_terms(rt, data.pop("request_id")), "rate_lock_expiry")
    data["rate_lock_expiry"] = expiry.isoformat() if expiry else "no rate lock"
    return data


@implements("N-08")
def n08_cd_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of the Closing Disclosure summary sheet: terms, fees with tolerance buckets and dates."""
    data = _summary(rt, application_id, credit_request_id)
    request_id = data.pop("request_id")
    consummated = _NOT_RECORDED
    for loan_id in _children(rt, "loan", "credit_request_id", request_id):
        found = _optional(rt, "loan", loan_id, "consummated_at")
        if found is not None:
            consummated = found.isoformat()
    data["consummation_date"] = consummated
    return data


# -- N-09, N-11 --------------------------------------------------------------------------------------


@implements("N-09")
def n09_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-09 from the latest credit decision of the application: the decision and the reasons."""
    rows = _children(rt, "credit_decision", "application_id", application_id)
    if not rows:
        raise FactError(f"The application '{application_id}' has no credit decision.")
    decision_id = max(rows, key=lambda row: (str(_optional(rt, "credit_decision", row, "decided_at") or ""), row))
    decision = _fact(rt, "credit_decision", decision_id, "decision")
    reasons: list[dict[str, Any]] = []
    if decision in ADVERSE_DECISIONS:
        reasons = _ranked_reasons(rt, _fact(rt, "credit_decision", decision_id, "adverse_reasons"))
        if not reasons:
            raise FactError("An adverse committee decision needs at least one reason (N-09).")
    decided_at = _optional(rt, "credit_decision", decision_id, "decided_at")
    return {
        "creditor_name": _param(rt, "institution_name"),
        "decision": _label(rt, "credit_decision.decision", decision),
        "decided_on": decided_at.date().isoformat() if decided_at else _NOT_RECORDED,
        "reasons": reasons,
    }


@implements("N-11")
def n11_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-11: the borrower, the operations location and the credit type."""
    request_id = _credit_request(rt, application_id, credit_request_id)
    places = [_place(rt, collateral_id) for collateral_id in _collaterals(rt, request_id)]
    if not places:
        raise FactError("The territory notice needs the location of the operation (collateral).")
    return {
        "creditor_name": _param(rt, "institution_name"),
        "borrower_name": _borrower_name(rt, application_id),
        "locations": places,
        "credit_type": _label(rt, "credit_request.credit_form", _fact(rt, "credit_request", request_id, "credit_form")),
        "product": _label(rt, "credit_request.product_id", _fact(rt, "credit_request", request_id, "product_id")),
    }
