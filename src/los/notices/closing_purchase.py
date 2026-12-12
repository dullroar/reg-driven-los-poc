"""Build the documented fixed-rate purchase Closing Disclosure."""

from decimal import Decimal, InvalidOperation

from los.calc.loan_estimate import cost_subtotal, percent, projected_total
from los.errors import FactError
from los.spec import implements

_CONTRACT_FLAGS = ("assumable", "demand_feature", "appraisal_applies", "foreclosure_protection", "signature_line")
_UNSUPPORTED_FEATURES = (
    "principal_may_increase",
    "rate_may_increase",
    "payment_may_increase",
    "balloon_payment",
    "negative_amortization",
)
_PROPERTY_COSTS = ("property_tax_monthly", "insurance_monthly", "assessments_monthly")
_SELLER_COSTS = ("seller_loan_payoffs", "seller_adjustments_due", "seller_adjustments_credit")
_CONTACT_FIELDS = ("name", "address", "contact", "email", "phone")
_CONTACT_ROLES = {
    "lender",
    "mortgage_broker",
    "buyer_real_estate_broker",
    "seller_real_estate_broker",
    "settlement_agent",
}


def _text_fields(values, fields):
    return all(
        isinstance(values.get(key), str) and values[key].strip() and len(values[key].splitlines()) == 1
        for key in fields
    )


def _dollars(value):
    if not isinstance(value, str):
        raise ValueError("Document settlement money in exact strings.")
    amount = Decimal(value)
    if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Document nonnegative settlement amounts in exact cents.")
    return amount.quantize(Decimal("0.01"))


def fixed_purchase_profile(settlement):
    """Check the evidence for a conventional purchase without payment changes."""
    facts = settlement["purchase_profile"]
    required = {
        *_CONTRACT_FLAGS,
        *_UNSUPPORTED_FEATURES,
        *_PROPERTY_COSTS,
        *_SELLER_COSTS,
        "seller",
        "loan_type",
        "late_days",
        "late_charge",
        "late_charge_unit",
        "partial_payments",
        "contacts",
    }
    escrow_fields = (
        {"escrow_account"}
        if isinstance(facts, dict) and "escrow_account" in facts
        else {"escrow_reason", "escrow_waiver_fee"}
    )
    if not isinstance(facts, dict) or set(facts) != required | escrow_fields:
        raise ValueError("Provide the complete documented purchase profile.")
    if (
        settlement["table"] != "purchase"
        or settlement["product"] != "Fixed Rate"
        or any(facts[key] is not False for key in _UNSUPPORTED_FEATURES)
        or facts["loan_type"] != "Conventional"
        or Decimal(settlement["assumed_loans"]) != 0
        or Decimal(settlement["third_party_payments"]) != Decimal(settlement["sale_price"])
    ):
        raise ValueError("The purchase profile requires a conventional fixed-rate purchase without assumed debt.")
    seller = facts["seller"]
    if not isinstance(seller, dict) or set(seller) != {"name", "address"} or not _text_fields(seller, seller):
        raise ValueError("Document the seller name and mailing address.")
    if (
        any(type(facts[key]) is not bool for key in _CONTRACT_FLAGS)
        or facts["partial_payments"] not in ("accept", "hold", "reject")
        or ("escrow_reason" in facts and facts["escrow_reason"] not in ("waived", "lender_does_not_offer"))
        or type(facts["late_days"]) is not int
        or facts["late_days"] < 0
        or facts["late_charge_unit"] not in ("dollars", "percent")
    ):
        raise ValueError("Document the loan's contract terms and escrow policy.")
    contacts = facts["contacts"]
    if not isinstance(contacts, dict) or not {"lender", "settlement_agent"} <= contacts.keys() <= _CONTACT_ROLES:
        raise ValueError("Document the lender, settlement agent and any participating brokers.")
    for contact in contacts.values():
        identifiers = {"nmls_id", "license_id", "contact_nmls_id", "contact_license_id"}
        if (
            not isinstance(contact, dict)
            or not set(_CONTACT_FIELDS) <= contact.keys() <= set(_CONTACT_FIELDS) | identifiers
            or not _text_fields(contact, contact)
        ):
            raise ValueError("Each contact needs the party and contact information.")
    if contacts["settlement_agent"]["name"] != settlement["settlement_agent"]:
        raise ValueError("The settlement agent must match the settlement contact.")
    try:
        return {
            **facts,
            **{key: _dollars(facts[key]) for key in (*_PROPERTY_COSTS, *_SELLER_COSTS, "late_charge")},
            **({"escrow_waiver_fee": _dollars(facts["escrow_waiver_fee"])} if "escrow_waiver_fee" in facts else {}),
        }
    except InvalidOperation as exc:
        raise ValueError("Document settlement amounts in exact cents.") from exc


def _transactions(settlement, profile, allocation, final):
    sale = Decimal(settlement["sale_price"])
    costs = allocation["totals"]["closing_costs"]
    borrower_debit = {
        "Sale Price": sale,
        "Closing Costs Paid at Closing": costs["borrower_at"] - allocation["general_lender_credits"],
    }
    borrower_credit = {
        "Deposit": Decimal(settlement["deposit"]),
        "Loan Amount": Decimal(settlement["loan_amount"]),
        "Seller Credits": Decimal(settlement["seller_credits"]),
    }
    adjustment = Decimal(settlement["other_adjustments"])
    if adjustment > 0:
        borrower_debit["Adjustments"] = adjustment
    elif adjustment < 0:
        borrower_credit["Adjustments and Other Credits"] = -adjustment
    seller_debit = {
        "Closing Costs Paid at Closing": costs["seller_at"],
        "Payoff of Loans": profile["seller_loan_payoffs"],
        "Seller Credits": borrower_credit["Seller Credits"],
        "Adjustments Due from Seller": profile["seller_adjustments_due"],
    }
    seller_credit = {"Sale Price": sale, "Adjustments Due to Seller": profile["seller_adjustments_credit"]}
    borrower = {
        "debits": borrower_debit,
        "credits": borrower_credit,
        "debit_total": sum(borrower_debit.values()),
        "credit_total": sum(borrower_credit.values()),
    }
    borrower["cash"] = borrower["debit_total"] - borrower["credit_total"]
    if borrower["cash"] != final:
        raise FactError("Summaries of Transactions: the borrower cash must match the final cash-to-close amount.")
    seller = {
        "debits": seller_debit,
        "credits": seller_credit,
        "debit_total": sum(seller_debit.values()),
        "credit_total": sum(seller_credit.values()),
    }
    seller["cash"] = seller["credit_total"] - seller["debit_total"]
    return borrower, seller


def purchase_penalty_terms(settlement, loan_term):
    """Separate the actual term in months from the year shown on the disclosure."""
    penalty = settlement.get("prepayment_penalty")
    terms = settlement.get("penalty_terms")
    if penalty is False and terms is None:
        return {"prepayment_penalty_months": None, "prepayment_penalty": False}
    if (
        penalty is not True
        or not isinstance(terms, dict)
        or set(terms) != {"months", "maximum"}
        or type(terms["months"]) is not int
        or not 0 < terms["months"] <= loan_term
    ):
        raise ValueError("Prepayment Penalty: document the exact term and maximum amount.")
    maximum = _dollars(terms["maximum"])
    if not maximum:
        raise ValueError("Prepayment Penalty: document a positive maximum amount.")
    return {
        "prepayment_penalty": True,
        "prepayment_penalty_months": terms["months"],
        "prepayment_penalty_maximum": maximum,
        "prepayment_penalty_year_display": (terms["months"] + 11) // 12,
        "prepayment_penalty_maximum_display": cost_subtotal([maximum]),
    }


def purchase_discount_points(rt, settlement, lines):
    """Read explicit points classification and reconcile it with the priced fee."""
    origination = [line for line in lines if line["section"] == "f1" and line["amount"]]
    if origination and "discount_points_fee_id" not in settlement:
        raise ValueError("Origination Charges: identify which charge is discount points.")
    identifier = settlement.get("discount_points_fee_id")
    if identifier is None:
        return {"discount_points": Decimal("0.00")}
    if not isinstance(identifier, str) or not identifier:
        raise ValueError("Origination Charges: identify the single discount points charge.")
    line = next((item for item in origination if item["fee_id"] == identifier), None)
    if line is None:
        raise ValueError("Origination Charges: discount points must be an itemized origination charge.")
    decision = rt.store.get("fee", identifier, "finance_charge_result")
    payee = rt.store.get("fee", identifier, "paid_to_category")
    if (
        payee is None
        or payee.value != "creditor"
        or line["paid"]["borrower_at"] + line["paid"]["borrower_before"] != line["amount"]
        or decision is None
        or decision.value.get("status") != "supported"
        or decision.value.get("prepaid") is not True
        or Decimal(decision.value["included_amount"]) != line["amount"]
    ):
        raise ValueError("Origination Charges: reconcile the points to the documented creditor fee and payer.")
    principal = Decimal(settlement["loan_amount"])
    if principal <= 0:
        raise ValueError("Origination Charges: discount points require a positive loan amount.")
    percentage = percent(line["amount"] * 100 / principal)
    return {"discount_points": line["amount"], "discount_points_fee_id": identifier, "points_percentage": percentage}


@implements("N-08")
def fixed_purchase_content(rt, app, request, settlement, allocation, comparison, *, as_of):
    """Read the actual obligation and build the remaining applicable purchase sections."""
    from los.notices.closing_purchase_escrow import purchase_escrow
    from los.notices.content import _fact
    from los.notices.loan_estimate import general_information, terms_and_projection
    from los.operations.closing_disclosure_evidence import verified_settlement_prepaid

    profile = fixed_purchase_profile(settlement)
    people = general_information(rt, app, request)
    if profile["contacts"]["lender"]["name"] != people["creditor_name"]:
        raise FactError("Contact Information: the lender contact must match the creditor.")
    loan = terms_and_projection(rt, request)
    payments = loan["scheduled_payments"]
    ordinary = loan["principal_and_interest"]
    if (
        loan["loan_amount"] != Decimal(settlement["loan_amount"])
        or any(item["principal_and_interest"] != ordinary for item in payments[:-1])
        or payments[-1]["principal_and_interest"] > ordinary
        or any(item["mortgage_insurance"] for item in payments)
    ):
        raise FactError("Projected Payments: the fixed payment, mortgage insurance or escrow terms need review.")
    term_months = _fact(rt, "credit_request", request, "term_months")
    loan = {
        "amount": loan["loan_amount"],
        "interest_rate": percent(loan["interest_rate"]),
        "principal_and_interest": ordinary,
        "term_months": term_months,
        "loan_type": profile["loan_type"],
        "product": settlement["product"],
        "purpose": "Purchase",
        **purchase_penalty_terms(settlement, term_months),
    }
    property_costs = {
        "Property Taxes": profile["property_tax_monthly"],
        "Homeowner's Insurance": profile["insurance_monthly"],
        "Other Assessments": profile["assessments_monthly"],
    }
    monthly_costs = sum(property_costs.values())
    escrow = purchase_escrow(rt, app, request, profile, allocation, as_of=as_of)
    escrow_monthly = escrow["monthly"]
    escrowed = escrow["escrowed_by_label"]
    actual = {row["key"]: row["final"] for row in comparison}
    borrower, seller = _transactions(settlement, profile, allocation, actual["cash_to_close"])
    costs = {
        key: allocation["totals"][key]["borrower_at"] + allocation["totals"][key]["borrower_before"]
        for key in ("loan_costs", "other_costs")
    }
    return {
        "parties": people,
        "settlement": {key: value for key, value in settlement.items() if key != "purchase_profile"},
        "loan": loan,
        "projected_payments": {
            "principal_and_interest": ordinary,
            "mortgage_insurance": Decimal(0),
            "escrow": cost_subtotal([escrow_monthly]),
            "total_payment": projected_total(ordinary, Decimal(0), escrow_monthly),
            "property_costs": property_costs,
            "escrowed": escrowed,
            "monthly_property_costs": cost_subtotal([monthly_costs]),
        },
        "costs": {
            **costs,
            **purchase_discount_points(rt, settlement, allocation["lines"]),
            "general_lender_credits": -allocation["general_lender_credits"],
            "closing_costs": allocation["borrower_closing_costs"],
            "cash_to_close": borrower["cash"],
            "payer_subtotals": allocation["totals"],
        },
        "prepaid_interest": verified_settlement_prepaid(rt, request, settlement),
        "borrower_transaction": borrower,
        "seller_transaction": seller,
        "seller": profile["seller"],
        "contract": {
            key: profile[key]
            for key in (*_CONTRACT_FLAGS, "late_days", "late_charge", "late_charge_unit", "partial_payments")
        },
        "escrow": escrow,
        "contacts": profile["contacts"],
    }
