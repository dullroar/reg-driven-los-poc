"""Evidence-based pieces of structured Loan Estimate content.

This assembler is not yet wired to preview or send. Further required sections
must be established before it can replace the existing summary.
"""

from los.errors import FactError
from los.notices.content import _children, _collaterals, _optional
from los.notices.render import _fact, _param
from los.notices.send import recipients_of
from los.spec import implements


@implements("N-08")
def general_information(rt, application_id: str, request_id: str) -> dict:
    """Read creditor, recipient mailing addresses and all securing properties."""
    if request_id not in _children(rt, "credit_request", "application_id", application_id):
        raise FactError("Loan ID: the credit request does not belong to this application.")
    people = []
    for party in recipients_of(rt, application_id):
        addresses = [
            address
            for address in _children(rt, "address", "party_id", party)
            if _optional(rt, "address", address, "address_type") == "mailing"
        ]
        if len(addresses) != 1:
            raise FactError(f"Applicants: one mailing address is required for {party}.")
        address = addresses[0]
        values = {name: _optional(rt, "address", address, name) for name in ("line1", "city", "state", "postal_code")}
        if any(not isinstance(value, str) or not value.strip() for value in values.values()):
            raise FactError(f"Applicants: the mailing address of {party} needs line, city, state and postal code.")
        line2 = _optional(rt, "address", address, "line2")
        if line2:
            values["line2"] = line2
        people.append({"party_id": party, "name": _fact(rt, "party", party, "legal_name"), "mailing_address": values})
    collateral = _collaterals(rt, request_id)
    if not collateral:
        raise FactError("Property: identify each property that secures the loan.")
    properties = []
    for identifier in collateral:
        address = _optional(rt, "collateral", identifier, "address")
        if not isinstance(address, dict) or not str(address.get("postal_code") or "").strip():
            raise FactError(f"Property: the address or location of {identifier} needs a postal code.")
        if not str(address.get("line") or address.get("location") or "").strip():
            raise FactError(f"Property: the address or location of {identifier} is required.")
        properties.append({"collateral_id": identifier, **address})
    return {
        "creditor_name": _param(rt, "institution_name"),
        "creditor_address": _param(rt, "institution_address"),
        "applicants": people,
        "properties": properties,
        "loan_id": request_id,
    }


@implements("N-08")
def terms_and_projection(rt, request_id: str) -> dict:
    """Read current T06 exact monthly evidence; escrow and conditional terms remain separate."""
    from decimal import Decimal, InvalidOperation

    from los.notices.content import _pricing_terms
    from los.services.pricing import _principal

    terms = _pricing_terms(rt, request_id)
    calculation = rt.store.get("pricing_terms", terms, "loan_calculation_result")
    evidence = rt.store.get("pricing_terms", terms, "calculation_evidence")
    if calculation is None or evidence is None:
        raise FactError("Projected Payments: T06 loan calculation evidence is required.")
    try:
        result = calculation.value
        inputs = result["input_fact_ids"]
        if not isinstance(inputs, list) or not inputs or evidence.fact_id not in inputs:
            raise ValueError("input fact versions are missing")
        for identifier in inputs:
            row = rt.conn.execute(
                "SELECT entity, attribute, superseded_at FROM fact WHERE fact_id = ?", (identifier,)
            ).fetchone()
            if (
                row is not None
                and row["entity"] == "pricing_terms"
                and row["attribute"] not in {"note_rate", "rate_type", "calculation_evidence", "apr_schedule"}
            ):
                continue
            if row is None or row["superseded_at"] is not None:
                raise ValueError("a calculation input changed")
        fee_ids = set(_children(rt, "fee", "credit_request_id", request_id))
        current_inputs = {fact.fact_id for fact in rt.store.current("credit_request", request_id).values()}
        for fee_id in fee_ids:
            current_inputs.update(fact.fact_id for fact in rt.store.current("fee", fee_id).values())
        if not current_inputs.issubset(set(inputs)):
            raise ValueError("a request or fee fact changed")
        allocations = evidence.value["fee_allocations"]
        if {item["fee_id"] for item in allocations} != fee_ids or len(allocations) != len(fee_ids):
            raise ValueError("the fee inventory changed")
        periods = result["projected_periods"]
        term_months = _fact(rt, "credit_request", request_id, "term_months")
        if len(periods) != term_months or not periods:
            raise ValueError("the monthly payment schedule is incomplete")
        payments = []
        for month, row in enumerate(periods, 1):
            principal_interest = Decimal(row["principal_and_interest"])
            insurance = Decimal(row["mortgage_insurance"])
            if row["month"] != month or any(not x.is_finite() or x < 0 for x in (principal_interest, insurance)):
                raise ValueError("a monthly payment is invalid")
            payments.append(
                {"month": month, "principal_and_interest": principal_interest, "mortgage_insurance": insurance}
            )
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        raise FactError(f"Projected Payments: the T06 calculation evidence needs review: {exc}.") from exc
    return {
        "loan_amount": _principal(rt.store.current("credit_request", request_id)),
        "interest_rate": _fact(rt, "pricing_terms", terms, "note_rate"),
        "principal_and_interest": payments[0]["principal_and_interest"],
        "scheduled_payments": payments,
        "calculation_input_fact_ids": inputs,
    }


@implements("N-08")
def cost_rows(rt, request_id: str) -> dict:
    """Read classified borrower-paid fees, keeping exact values and displayed subtotals.

    This does not establish that the inventory is complete. The caller must
    validate the T06 allocation evidence and supply other applicable cost facts.
    """
    from decimal import Decimal

    from los.calc.loan_estimate import cost_subtotal
    from los.notices.content import _label
    from los.workflow.fees import classify_fee, validate_fee_evidence

    sections = {key: [] for key in ("f1", "f2", "f3", "g1", "g2", "g3", "g4")}
    for fee in _children(rt, "fee", "credit_request_id", request_id):
        section = _optional(rt, "fee", fee, "disclosure_section")
        if section not in sections:
            raise FactError(f"Closing Costs: fee {fee} needs a T03 disclosure section.")
        evidence = _optional(rt, "fee", fee, "tolerance_evidence")
        bucket = _optional(rt, "fee", fee, "tolerance_bucket")
        if not isinstance(evidence, dict):
            raise FactError(f"Closing Costs: fee {fee} needs T03 classification evidence.")
        try:
            validate_fee_evidence(
                {
                    key: value
                    for key, value in evidence.items()
                    if key not in {"list_delivered", "selected_off_list", "provider_list_event_id"}
                }
            )
            if classify_fee(evidence) != (section, bucket):
                raise ValueError("the classification changed")
        except (FactError, ValueError) as exc:
            raise FactError(f"Closing Costs: fee {fee} needs current T03 classification evidence.") from exc
        payer = _optional(rt, "fee", fee, "paid_by")
        if payer != "applicant":
            raise FactError(f"Closing Costs: fee {fee} needs supported borrower-paid allocation.")
        amount = _fact(rt, "fee", fee, "amount")
        if not isinstance(amount, Decimal) or not amount.is_finite() or amount < 0:
            raise FactError(f"Closing Costs: fee {fee} needs a nonnegative exact amount.")
        name = _label(rt, "fee.fee_type", _fact(rt, "fee", fee, "fee_type"))
        sections[section].append({"fee_id": fee, "name": name, "amount": amount, "tolerance_bucket": bucket})
    return {
        section: {
            "lines": lines,
            "exact_total": sum((line["amount"] for line in lines), Decimal(0)),
            "display_total": cost_subtotal([line["amount"] for line in lines]),
        }
        for section, lines in sections.items()
    }


@implements("N-08")
def escrow_values(evidence: dict) -> dict:
    """Calculate sourced T07 escrow inputs; line allocation still needs review."""
    from datetime import date
    from decimal import Decimal, InvalidOperation

    from los.calc.escrow import estimate_escrow, sourced_charge

    try:
        first_payment = date.fromisoformat(evidence["first_payment_date"])
        charges = [sourced_charge(item) for item in evidence["charges"]]
        limits = {}
        for key in ("state_limit", "document_limit", "elected_cushion"):
            if key in evidence:
                if isinstance(evidence[key], float):
                    raise ValueError("Enter exact cushion amounts")
                limits[key] = Decimal(str(evidence[key]))
        estimate = estimate_escrow(first_payment, charges, **limits)
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        raise FactError(f"Projected Payments: the sourced escrow estimate needs review: {exc}.") from exc
    return {
        "monthly": estimate.monthly,
        "initial_deposit": estimate.initial_deposit,
        "charges": estimate.charges,
        "first_payment_date": first_payment,
    }


@implements("N-08")
def transaction_information(rt, request_id: str, evidence: dict) -> dict:
    """Read supported general transaction facts; complex product features need review."""
    from decimal import Decimal, InvalidOperation

    from los.notices.content import _pricing_terms

    allowed = {
        "purchases_property",
        "has_seller",
        "refinances_same_property",
        "new_construction",
        "sale_price",
        "property_value",
        "loan_type",
        "product_features",
        "future_rates_known",
        "first_rate_change_month",
        "adjustment_frequency_months",
    }
    if not isinstance(evidence, dict) or set(evidence) - allowed:
        raise FactError("Transaction: unrecognized evidence field.")
    for field in ("purchases_property", "has_seller", "refinances_same_property", "new_construction"):
        if type(evidence.get(field)) is not bool:
            raise FactError(f"Purpose: establish {field}.")
    purchase, seller = evidence["purchases_property"], evidence["has_seller"]
    if purchase and not seller:
        raise FactError("Purpose: purchase without a seller needs review.")
    purpose = (
        "Purchase"
        if purchase
        else "Refinance"
        if evidence["refinances_same_property"]
        else "Construction"
        if evidence["new_construction"]
        else "Home Equity Loan"
    )
    value_field = "sale_price" if seller else "property_value"
    try:
        raw = evidence[value_field]
        if isinstance(raw, (float, bool)):
            raise ValueError("use exact decimal text")
        value = Decimal(str(raw))
        if not value.is_finite() or value <= 0:
            raise ValueError("use a positive amount")
    except (KeyError, ValueError, InvalidOperation) as exc:
        raise FactError(f"{'Sale Price' if seller else 'Property Value'}: establish {value_field}.") from exc
    loan_type = evidence.get("loan_type")
    if loan_type not in {"Conventional", "FHA", "VA"}:
        raise FactError("Loan Type: establish a supported insurance or guarantee type.")
    features = evidence.get("product_features")
    if features != []:
        raise FactError("Product: establish product features; nonstandard features need review.")
    terms = _pricing_terms(rt, request_id)
    rate_type = _fact(rt, "pricing_terms", terms, "rate_type")
    if rate_type == "fixed":
        product = "Fixed Rate"
    elif rate_type == "adjustable":
        if type(evidence.get("future_rates_known")) is not bool:
            raise FactError("Product: establish future_rates_known.")
        if evidence["future_rates_known"]:
            raise FactError("Product: known future rates need step-rate review.")
        first = evidence.get("first_rate_change_month")
        frequency = evidence.get("adjustment_frequency_months")
        if type(first) is not int or first < 0 or type(frequency) is not int or frequency <= 0:
            raise FactError("Product: establish the first rate change and adjustment frequency in months.")
        if first % 12 or frequency % 12:
            raise FactError("Product: fractional-year adjustment periods need review.")
        product = f"{first // 12}/{frequency // 12} Adjustable Rate"
    else:
        raise FactError("Product: the rate type needs review.")
    months = _fact(rt, "credit_request", request_id, "term_months")
    if not isinstance(months, int) or months <= 0:
        raise FactError("Loan Term: establish a positive term in months.")
    years, remainder = divmod(months, 12)
    if remainder == 0:
        term = f"{years} {'year' if years == 1 else 'years'}"
    elif months < 24:
        term = f"{months} mo."
    else:
        term = f"{years} yr. {remainder} mo."
    return {"purpose": purpose, value_field: value, "loan_type": loan_type, "product": product, "loan_term": term}


@implements("N-08")
def rate_lock_information(evidence: dict, *, prior_sent_at=None, intent_at=None, issued_at=None) -> dict:
    """Separate lock and offer facts; omit the offer on a timely-intent revision.

    The caller must establish the prior notice and actual EV-06 event and pass
    their times. This function does not find or validate those records.
    """
    from datetime import datetime

    def timestamp(name):
        try:
            value = datetime.fromisoformat(evidence[name])
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("time zone is missing")
            return value
        except (KeyError, TypeError, ValueError) as exc:
            label = "closing cost offer expiry" if name == "cost_offer_expires_at" else "rate lock expiry"
            raise FactError(f"Rate Lock: establish the {label} with time zone.") from exc

    locked = evidence.get("rate_locked")
    if type(locked) is not bool:
        raise FactError("Rate Lock: establish whether the rate is locked.")
    result = {"rate_locked": locked}
    if locked:
        result["rate_lock_expires_at"] = timestamp("rate_lock_expires_at").isoformat()
    elif evidence.get("rate_lock_expires_at") is not None:
        raise FactError("Rate Lock: an unlocked rate cannot have a rate lock expiry.")
    offer = timestamp("cost_offer_expires_at")
    if prior_sent_at is not None and intent_at is not None:
        times = (prior_sent_at, intent_at, issued_at)
        if any(not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None for value in times):
            raise FactError("Rate Lock: prior issue, actual intent and revision times need time zones.")
        if prior_sent_at <= intent_at <= offer and intent_at <= issued_at:
            return result
    result["cost_offer_expires_at"] = offer.isoformat()
    return result


@implements("N-08")
def supplemental_inputs(rt, application_id: str, request_id: str, *, as_of=None) -> dict:
    """Read the latest documented request-scoped facts, without completing a notice."""
    from los.operations.loan_estimate import EVIDENCE
    from los.workflow.events import events_of

    when = as_of or rt.clock.now()
    if when.tzinfo is None or when.utcoffset() is None:
        raise FactError("Loan Estimate evidence needs an as-of time with a time zone.")
    events = [
        event
        for event in events_of(rt, application_id, EVIDENCE)
        if event.payload.get("credit_request_id") == request_id
        and event.occurred_at <= when
        and event.evidence_document_ids
        and all(
            rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (doc,)).fetchone()
            for doc in event.evidence_document_ids
        )
    ]

    def latest(field, label):
        found = [event for event in events if field in event.payload]
        if not found:
            raise FactError(label)
        return max(found, key=lambda event: (event.occurred_at, event.event_id))

    transaction = latest("transaction", "Purpose: documented transaction evidence is required.")
    contract = latest("contract", "Loan Terms: documented contract evidence is required.")
    lock = latest("rate_locked", "Rate Lock: documented lock status is required.")
    account = latest("escrow_required", "Projected Payments: documented escrow account status is required.")
    result = {
        "transaction": transaction_information(rt, request_id, transaction.payload["transaction"]),
        "contract": contract_information(contract.payload["contract"]),
        "lock_evidence": lock.payload,
        "escrow_required": account.payload["escrow_required"],
        "evidence_event_ids": [transaction.event_id, contract.event_id, lock.event_id, account.event_id],
    }
    if result["escrow_required"] is True:
        if "escrow_analysis" not in account.payload:
            raise FactError("Projected Payments: sourced escrow analysis is required.")
        result["escrow_analysis"] = escrow_values(account.payload["escrow_analysis"])
    return result


@implements("N-08")
def contract_information(facts: dict) -> dict:
    """Validate simple contract facts; increasing terms need detailed evidence."""
    from decimal import Decimal, InvalidOperation

    from los.calc.loan_estimate import adjustable_tables

    boolean_fields = (
        "principal_may_increase",
        "rate_may_increase",
        "payment_may_increase",
        "prepayment_penalty",
        "balloon_payment",
        "payment_changes_other_than_rate",
        "seasonal",
        "assumable",
    )
    allowed = {*boolean_fields, "late_days", "late_charge", "late_charge_unit", "servicing"}
    if not isinstance(facts, dict) or set(facts) - allowed:
        raise FactError("Loan Terms: unrecognized contract evidence.")
    for field in boolean_fields:
        if type(facts.get(field)) is not bool:
            raise FactError(f"Loan Terms: establish {field}.")
    if any(
        facts[field]
        for field in (
            "principal_may_increase",
            "rate_may_increase",
            "payment_may_increase",
            "prepayment_penalty",
            "balloon_payment",
            "payment_changes_other_than_rate",
            "seasonal",
        )
    ):
        raise FactError("Loan Terms: increasing terms, penalties and nonstandard payments need details.")
    if type(facts.get("late_days")) is not int or facts["late_days"] <= 0:
        raise FactError("Late Payment: establish the number of days.")
    try:
        raw = facts["late_charge"]
        if isinstance(raw, (float, bool)):
            raise ValueError("exact amount required")
        charge = Decimal(str(raw))
        if not charge.is_finite() or charge < 0:
            raise ValueError("nonnegative amount required")
    except (KeyError, ValueError, InvalidOperation) as exc:
        raise FactError("Late Payment: establish the late charge.") from exc
    if facts.get("late_charge_unit") not in {"percent", "dollars"}:
        raise FactError("Late Payment: establish the unit of the late charge.")
    if facts.get("servicing") not in {"retain", "transfer"}:
        raise FactError("Servicing: establish the creditor's intent.")
    ap, air = adjustable_tables(
        payment_changes_other_than_rate=facts["payment_changes_other_than_rate"],
        seasonal=facts["seasonal"],
        rate_may_increase=facts["rate_may_increase"],
    )
    return {**facts, "late_charge": charge, "adjustable_payment_table": ap, "adjustable_rate_table": air}
