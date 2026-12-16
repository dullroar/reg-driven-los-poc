"""Evidence-based pieces of structured Loan Estimate content.

This assembler is not yet wired to preview or send. Further required sections
must be established before it can replace the existing summary.
"""

from los.errors import FactError
from los.notices.content import _children, _collaterals, _optional
from los.notices.render import _creditor_name, _fact, _param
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
        street = address.get("line1") or address.get("line")
        if not str(street or address.get("location") or "").strip():
            raise FactError(f"Property: the address or location of {identifier} is required.")
        state = address.get("state") or _optional(rt, "collateral", identifier, "state")
        if street and (not str(address.get("city") or "").strip() or not str(state or "").strip()):
            raise FactError(f"Property: the street address of {identifier} needs city and state.")
        properties.append({"collateral_id": identifier, **address, **({"state": state} if state else {})})
    return {
        "creditor_name": _creditor_name(rt),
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
        if name == "Other fee":
            if not isinstance(evidence.get("service"), str) or not evidence["service"].strip():
                raise FactError(f"Closing Costs: fee {fee} needs a specific service name.")
            name = evidence["service"].strip()
        if name.casefold().startswith("title"):
            name = "Title — " + name[5:].lstrip(" —-")
        sections[section].append(
            {
                "fee_id": fee,
                "name": name,
                "amount": amount,
                "display_amount": cost_subtotal([amount]),
                "tolerance_bucket": bucket,
            }
        )
    return {
        section: {
            "lines": sorted(lines, key=lambda item: item["name"].casefold()),
            "exact_total": sum((line["amount"] for line in lines), Decimal(0)),
            "display_total": cost_subtotal([line["amount"] for line in lines]),
        }
        for section, lines in sections.items()
    }


@implements("N-08")
def escrow_values(evidence: dict) -> dict:
    """Calculate sourced T07 escrow inputs and validate documented LE collections if supplied."""
    from datetime import date
    from decimal import Decimal, InvalidOperation

    from los.calc.escrow import estimate_escrow, sourced_charge
    from los.notices.loan_estimate_escrow import initial_escrow_disclosure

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
    result = {
        "monthly": estimate.monthly,
        "initial_deposit": estimate.initial_deposit,
        "charges": estimate.charges,
        "first_payment_date": first_payment,
    }
    if "line_items" in evidence:
        result["itemized"] = initial_escrow_disclosure(estimate.charges, estimate.monthly, evidence["line_items"])
    return result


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
        "initial_rate_known",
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
        if evidence.get("initial_rate_known") is not True:
            raise FactError(
                "Product: establish initial_rate_known; an unknown initial rate needs fully indexed review."
            )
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
    result = {"purpose": purpose, value_field: value, "loan_type": loan_type, "product": product, "loan_term": term}
    if rate_type == "adjustable":
        result["introductory_period_months"] = first
        result["adjustment_frequency_months"] = frequency
    return result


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
        and event.recorded_at <= when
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
    contact = latest("contact", "Contact Information: documented contact evidence is required.")
    lock = latest("rate_locked", "Rate Lock: documented lock status is required.")
    account = latest("escrow_required", "Projected Payments: documented escrow account status is required.")
    transaction_values = transaction_information(rt, request_id, transaction.payload["transaction"])
    if transaction_values["purpose"] == "Purchase":
        settlement_kind = "purchase"
        settlement = latest("purchase", "Cash to Close: documented purchase facts are required.")
        settlement_values = purchase_facts(settlement.payload["purchase"])
    elif transaction_values["purpose"] == "Refinance":
        settlement_kind = "refinance"
        settlement = latest("refinance", "Payoffs and Payments: documented refinance facts are required.")
        settlement_values = refinance_facts(settlement.payload["refinance"])
    else:
        raise FactError("Cash to Close: this transaction purpose needs review.")
    result = {
        "transaction": transaction_values,
        "contract": contract_information(contract.payload["contract"]),
        settlement_kind: settlement_values,
        "contact": contact_information(rt, request_id, contact.payload["contact"], as_of=when.date()),
        "lock_evidence": lock.payload,
        "escrow_required": account.payload["escrow_required"],
        "evidence_event_ids": [
            transaction.event_id,
            contract.event_id,
            contact.event_id,
            lock.event_id,
            account.event_id,
            settlement.event_id,
        ],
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
    allowed = {*boolean_fields, "late_days", "late_charge", "late_charge_unit", "servicing", "increase_details"}
    if not isinstance(facts, dict) or set(facts) - allowed:
        raise FactError("Loan Terms: unrecognized contract evidence.")
    for field in boolean_fields:
        if type(facts.get(field)) is not bool:
            raise FactError(f"Loan Terms: establish {field}.")
    if any(
        facts[field]
        for field in (
            "principal_may_increase",
            "prepayment_penalty",
            "balloon_payment",
            "payment_changes_other_than_rate",
            "seasonal",
        )
    ):
        raise FactError("Loan Terms: nonstandard features need review.")
    if facts["rate_may_increase"] != facts["payment_may_increase"]:
        raise FactError("Loan Terms: the relationship between rate and payment increases needs review.")
    if facts["rate_may_increase"]:
        details = facts.get("increase_details")
        fields = {
            "first_rate_change_month",
            "first_payment_change_month",
            "maximum_rate_first_month",
            "maximum_payment_first_month",
        }
        if (
            not isinstance(details, dict)
            or set(details) != fields
            or any(type(details[field]) is not int or details[field] < 1 for field in fields)
        ):
            raise FactError("Loan Terms: establish rate and payment increase timing.")
    elif "increase_details" in facts:
        raise FactError("Loan Terms: increase details conflict with a fixed payment and rate.")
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


@implements("N-08")
def contact_information(rt, request_id: str, evidence: dict, *, as_of=None) -> dict:
    """Read a request-scoped originator and explicitly evidenced creditor identifier status."""
    from datetime import date

    from los.originator_evidence import strict_date, valid_identifier

    fields = {
        "involvement_id",
        "officer_email",
        "officer_phone",
        "creditor_identifier_status",
        "creditor_identifier",
        "broker_present",
    }
    if not isinstance(evidence, dict) or set(evidence) - fields:
        raise FactError("Contact Information: unrecognized contact evidence.")
    if evidence.get("broker_present") is not False:
        raise FactError("Contact Information: establish no broker, or review broker details.")
    status = evidence.get("creditor_identifier_status")
    if status not in {"assigned", "not_assigned", "not_applicable"}:
        raise FactError("Contact Information: establish the creditor identifier status.")
    identifier = evidence.get("creditor_identifier")
    if status == "assigned" and (not isinstance(identifier, str) or not identifier.strip()):
        raise FactError("Contact Information: establish the creditor identifier.")
    if status != "assigned" and identifier is not None:
        raise FactError("Contact Information: creditor identifier conflicts with its status.")
    involvement = evidence.get("involvement_id")
    if not isinstance(involvement, str) or involvement not in _children(
        rt, "mortgage_originator_involvement", "credit_request_id", request_id
    ):
        raise FactError("Contact Information: establish the originator involvement for this request.")
    basis = _optional(rt, "mortgage_originator_involvement", involvement, "reporting_basis")
    officer = _optional(rt, "mortgage_originator_involvement", involvement, "originator_user_id")
    officer_id = _optional(rt, "mortgage_originator_involvement", involvement, "nmlsr_identifier")
    when = as_of or rt.clock.today()
    if not isinstance(when, date) or not isinstance(basis, dict):
        raise FactError("Contact Information: originator involvement needs dated evidence.")
    start, assessed = strict_date(basis.get("effective_from")), strict_date(basis.get("assessed_on"))
    end = strict_date(basis["effective_to"]) if basis.get("effective_to") else None
    if (
        basis.get("acted_as_mlo") is not True
        or basis.get("primary_responsibility") is not True
        or not basis.get("source")
        or not basis.get("identifier_source")
        or start is None
        or assessed is None
        or start > when
        or assessed > when
        or (basis.get("effective_to") and end is None)
        or (end is not None and end < when)
        or not valid_identifier(officer_id)
    ):
        raise FactError("Contact Information: originator involvement and identifier need current evidence.")
    user = rt.conn.execute("SELECT display_name FROM app_user WHERE user_id = ?", (officer,)).fetchone()
    if user is None or not user["display_name"].strip():
        raise FactError("Contact Information: the originator name is missing.")
    for key in ("officer_email", "officer_phone"):
        if not isinstance(evidence.get(key), str) or not evidence[key].strip():
            raise FactError(f"Contact Information: establish {key}.")
    result = {
        "officer_name": user["display_name"],
        "officer_identifier": officer_id,
        "officer_email": evidence["officer_email"],
        "officer_phone": evidence["officer_phone"],
        "creditor_identifier_status": status,
    }
    if identifier is not None:
        result["creditor_identifier"] = identifier
    return result


@implements("N-08")
def assemble_components(rt, application_id: str, request_id: str, *, as_of=None) -> dict:
    """Join supported source facts. This partial result is not a disclosure."""
    general = general_information(rt, application_id, request_id)
    terms = terms_and_projection(rt, request_id)
    supplemental = supplemental_inputs(rt, application_id, request_id, as_of=as_of)
    lock = rate_lock_information(supplemental["lock_evidence"])
    if supplemental["transaction"]["product"] == "Fixed Rate" and supplemental["contract"]["rate_may_increase"]:
        raise FactError("Loan Terms: the fixed product conflicts with the rate increase evidence.")
    return {
        "general": general,
        "terms": terms,
        "costs": cost_rows(rt, request_id),
        "supplemental": supplemental,
        "rate_lock": lock,
        "complete": False,
        "missing": ["complete projected payment columns", "cash to close", "comparison", "other disclosures"],
    }


@implements("N-08")
def purchase_facts(facts: dict) -> dict:
    """Validate raw facts for the narrow standard-purchase calculation."""
    from decimal import Decimal, InvalidOperation

    amounts = (
        "assumed_loans",
        "third_party_payments",
        "deposit",
        "seller_credits",
        "other_adjustments",
        "specific_lender_credits",
        "general_lender_credits",
        "property_tax_monthly",
        "insurance_monthly",
        "assessments_monthly",
    )
    flags = (
        "all_required_settlement_costs_identified",
        "appraisal_applies",
        "signature_line",
        "homeowners_insurance_statement",
    )
    allowed = {*amounts, *flags, "tax_basis", "insurance_basis"}
    if not isinstance(facts, dict) or set(facts) - allowed:
        raise FactError("Cash to Close: unrecognized purchase evidence.")
    result = {}
    for key in amounts:
        try:
            raw = facts[key]
            if isinstance(raw, (float, bool)):
                raise ValueError("exact amount required")
            value = Decimal(str(raw))
            if not value.is_finite() or (key != "other_adjustments" and value < 0):
                raise ValueError("invalid amount")
        except (KeyError, ValueError, InvalidOperation) as exc:
            section = "Taxes, Insurance & Assessments" if key.endswith("_monthly") else "Cash to Close"
            raise FactError(f"{section}: establish {key} as an exact amount.") from exc
        result[key] = value
    for key in flags:
        if type(facts.get(key)) is not bool:
            raise FactError(f"Other Considerations: establish {key}.")
        result[key] = facts[key]
    if facts["all_required_settlement_costs_identified"] is not True:
        raise FactError("Closing Costs: complete the settlement cost inventory.")
    for key in ("tax_basis", "insurance_basis"):
        if not isinstance(facts.get(key), str) or not facts[key].strip():
            raise FactError(f"Taxes, Insurance & Assessments: establish {key}.")
        result[key] = facts[key]
    return result


@implements("N-08")
def loan_estimate_document(rt, application_id: str, request_id: str, *, as_of=None) -> dict:
    """Assemble supported fixed purchase and adjustable refinance content.

    Other terms and costs stop for review. This is not the official form layout.
    """
    from datetime import date
    from decimal import Decimal, InvalidOperation, localcontext

    from los.calc.apr import apr
    from los.calc.loan_estimate import (
        alternative_cash_to_close,
        cost_subtotal,
        five_year_comparison,
        percent,
        prepaid_interest_line,
        projected_total,
        purchase_cash_to_close,
    )
    from los.notices.content import _pricing_terms
    from los.rules.determinations import current

    data = assemble_components(rt, application_id, request_id, as_of=as_of)
    if as_of is not None:
        from datetime import datetime

        entities = [("credit_request", request_id), ("pricing_terms", _pricing_terms(rt, request_id))]
        entities.extend(("fee", item) for item in _children(rt, "fee", "credit_request_id", request_id))
        entities.extend(("collateral", item) for item in _collaterals(rt, request_id))
        for party in recipients_of(rt, application_id):
            entities.append(("party", party))
            entities.extend(("address", item) for item in _children(rt, "address", "party_id", party))
        entities.extend(
            ("mortgage_originator_involvement", item)
            for item in _children(rt, "mortgage_originator_involvement", "credit_request_id", request_id)
        )
        for entity, identifier in entities:
            for fact in rt.store.current(entity, identifier).values():
                collected = datetime.fromisoformat(fact.collected_at)
                if collected.tzinfo is None or collected > as_of:
                    raise FactError(
                        f"Loan Estimate: {entity}.{fact.attribute} evidence was recorded after the send time."
                    )
    supp, terms = data["supplemental"], data["terms"]
    transaction, contract = supp["transaction"], supp["contract"]
    is_arm = transaction["purpose"] == "Refinance" and transaction["product"].endswith("Adjustable Rate")
    if not is_arm and (transaction["purpose"] != "Purchase" or transaction["product"] != "Fixed Rate"):
        raise FactError("Product: this disclosure builder supports plain fixed purchase or adjustable refinance only.")
    purchase = supp["refinance"] if is_arm else supp["purchase"]
    escrow = None
    escrow_monthly = Decimal(0)
    escrowed = {}
    if supp["escrow_required"] is True:
        analysis = supp["escrow_analysis"]
        if analysis["first_payment_date"] != _optional(rt, "credit_request", request_id, "first_payment_date"):
            raise FactError("Projected Payments: the escrow analysis needs the current first payment date.")
        if "itemized" not in analysis:
            raise FactError("Initial Escrow Payment: documented collection months and amounts are required.")
        escrow = analysis["itemized"]
        escrow_monthly = escrow["monthly_exact"]
        monthly_items = escrow["monthly_by_category"]
        escrowed = {
            "property_tax_monthly": monthly_items.get("property_tax", Decimal(0)),
            "insurance_monthly": monthly_items.get("homeowners_insurance", Decimal(0))
            + monthly_items.get("flood_insurance", Decimal(0)),
            "assessments_monthly": monthly_items.get("assessment", Decimal(0)),
        }
        if any(amount > purchase[field] for field, amount in escrowed.items()):
            raise FactError("Taxes, Insurance & Assessments: escrowed charges exceed the documented property costs.")
    if any(data["costs"][section]["lines"] for section in ("g1", "g2", "g3", "g4")):
        raise FactError("Closing Costs: this fee section needs itemization evidence.")
    point_line = None
    origination = data["costs"]["f1"]["lines"]
    if origination:
        from los.operations.loan_estimate import EVIDENCE
        from los.workflow.events import events_of

        when = as_of or rt.clock.now()
        candidates = [
            event
            for event in events_of(rt, application_id, EVIDENCE)
            if event.payload.get("credit_request_id") == request_id
            and "fee_details" in event.payload
            and event.occurred_at <= when
            and event.recorded_at <= when
            and event.evidence_document_ids
            and all(
                rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (doc,)).fetchone()
                for doc in event.evidence_document_ids
            )
        ]
        if not candidates:
            raise FactError("Origination Charges: documented points classification is required.")
        fee_event = max(candidates, key=lambda event: (event.occurred_at, event.event_id))
        details = fee_event.payload["fee_details"]
        if (
            not isinstance(details, list)
            or any(
                not isinstance(item, dict)
                or set(item) != {"fee_id", "is_points"}
                or not isinstance(item["fee_id"], str)
                or type(item["is_points"]) is not bool
                for item in details
            )
            or len({item["fee_id"] for item in details}) != len(details)
            or sum(item["is_points"] for item in details) > 1
        ):
            raise FactError("Origination Charges: points classification needs review.")
        if {item["fee_id"] for item in details} != {item["fee_id"] for item in origination}:
            raise FactError("Origination Charges: points classification is required for each origination fee.")
        flags = {item["fee_id"]: item["is_points"] for item in details}
        for line in origination:
            line["is_points"] = flags[line["fee_id"]]
            if line["is_points"]:
                decision = _optional(rt, "fee", line["fee_id"], "finance_charge_result")
                if (
                    not isinstance(decision, dict)
                    or decision.get("status") != "supported"
                    or decision.get("prepaid") is not True
                    or decision.get("included_amount") is None
                    or Decimal(str(decision.get("included_amount"))) != line["amount"]
                ):
                    raise FactError("Origination Charges: points need matching prepaid finance charge evidence.")
                point_line = {**line, "percentage": percent(line["amount"] * 100 / terms["loan_amount"])}
        supp["evidence_event_ids"].append(fee_event.event_id)
    if any(len(data["costs"][section]["lines"]) > limit for section, limit in (("f1", 13), ("f2", 13), ("f3", 14))):
        raise FactError("Closing Costs: fee lines exceed the supported limit.")
    loan_costs = sum((data["costs"][section]["exact_total"] for section in ("f1", "f2", "f3")), Decimal(0))
    loan_costs_display = sum((data["costs"][section]["display_total"] for section in ("f1", "f2", "f3")), Decimal(0))
    other_costs = escrow["exact_total"] if escrow is not None else Decimal(0)
    other_costs_display = escrow["display_total"] if escrow is not None else Decimal(0)
    closing_costs = loan_costs + other_costs
    closing_costs_display = loan_costs_display + other_costs_display
    if not is_arm and purchase["third_party_payments"] < transaction["sale_price"]:
        raise FactError("Cash to Close: payments to third parties must include the sale price.")
    payments = terms["scheduled_payments"]
    if any(item["mortgage_insurance"] != 0 for item in payments):
        raise FactError("Projected Payments: mortgage insurance periods need review.")
    terms_id = _pricing_terms(rt, request_id)
    calculation = _fact(rt, "pricing_terms", terms_id, "loan_calculation_result")
    source = _fact(rt, "pricing_terms", terms_id, "calculation_evidence")
    specific = purchase["specific_lender_credits"]
    general_credit = purchase["general_lender_credits"]
    try:
        if any(value != value.quantize(Decimal("0.01")) for value in (specific, general_credit)):
            raise ValueError("fractional cents")
    except (InvalidOperation, ValueError) as exc:
        raise FactError("Lender Credits: enter supported exact amounts in whole cents.") from exc
    try:
        allocations = source["specific_credits"]
        if not isinstance(allocations, list):
            raise ValueError("specific allocations are missing")
        allocated = [Decimal(str(item["amount"])) for item in allocations]
        if any(not value.is_finite() or value < 0 or value != value.quantize(Decimal("0.01")) for value in allocated):
            raise ValueError("specific allocations must be in whole cents")
        if sum(allocated, Decimal(0)) != specific:
            raise ValueError("specific allocations do not match the disclosed specific credits")
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        raise FactError(f"Lender Credits: documented T06 allocations need review: {exc}.") from exc
    credit_total = specific + general_credit
    if not is_arm:
        ordinary = payments[0]["principal_and_interest"]
        if any(item["principal_and_interest"] != ordinary for item in payments[:-1]):
            raise FactError("Projected Payments: payment changes need review.")
        if payments[-1]["principal_and_interest"] != ordinary:
            # For the bounded equal-month path, omit a final adjustment only
            # when the level payment and cent ledger prove its cause.
            from decimal import ROUND_HALF_UP

            with localcontext() as ctx:
                ctx.prec = 50
                cents = Decimal("0.01")
                balance = terms["loan_amount"]
                rate = terms["interest_rate"] / 1200
                expected = balance * rate / (1 - (1 + rate) ** -len(payments)) if rate else balance / len(payments)
                if ordinary != ordinary.quantize(cents) or abs(expected - ordinary) >= cents:
                    raise FactError("Projected Payments: the different final payment needs review.")
                for row in source["schedule"]:
                    interest = (balance * rate).quantize(cents, ROUND_HALF_UP)
                    if Decimal(str(row["interest"])) != interest:
                        raise FactError("Projected Payments: final payment rounding does not reconcile.")
                    balance -= Decimal(str(row["principal"]))
    prepaid = Decimal(str(source["prepaid_interest"]))
    prepaid_line = None
    dated = _optional(rt, "pricing_terms", terms_id, "apr_schedule")
    if prepaid:
        info = source.get("prepaid_interest_details")
        if (
            is_arm
            or dated is None
            or _optional(rt, "pricing_terms", terms_id, "accrual_basis") != "actual_365"
            or not isinstance(info, dict)
            or set(info) != {"source", "settlement_on", "scheduled_accrual_on"}
            or not isinstance(info["source"], str)
            or not info["source"].strip()
        ):
            raise FactError("Prepaid Interest: documented ACT/365 settlement and accrual dates are required.")
        try:
            settlement = date.fromisoformat(info["settlement_on"])
            first = _optional(rt, "credit_request", request_id, "first_payment_date")
            expected_settlement = _optional(rt, "credit_request", request_id, "expected_closing_date")
            if (
                settlement != expected_settlement
                or dated["finance_start"] != info["settlement_on"]
                or len(dated["advances"]) != 1
                or dated["advances"][0]["date"] != info["settlement_on"]
                or not isinstance(first, date)
                or date.fromisoformat(dated["payments"][0]["date"]) != first
            ):
                raise ValueError("The documented dates do not match the expected closing and dated APR.")
            prepaid_line = prepaid_interest_line(
                principal=terms["loan_amount"],
                rate=terms["interest_rate"],
                settlement=settlement,
                scheduled_accrual=date.fromisoformat(info["scheduled_accrual_on"]),
                first_payment=first,
                prepaid=prepaid,
            )
        except (KeyError, IndexError, TypeError, ValueError, InvalidOperation) as exc:
            raise FactError(f"Prepaid Interest: {exc}") from exc
        other_costs += prepaid_line["amount"]
        other_costs_display += prepaid_line["display_amount"]
        closing_costs += prepaid_line["amount"]
        closing_costs_display += prepaid_line["display_amount"]
    if credit_total:
        if credit_total > closing_costs:
            raise FactError("Lender Credits: credits greater than closing costs need review.")
        closing_costs -= credit_total
        closing_costs_display -= cost_subtotal([credit_total])
    disclosed_apr = _fact(rt, "pricing_terms", terms_id, "apr")
    if dated is None:
        actual_apr = apr(
            Decimal(str(calculation["amount_financed"])), [item["principal_and_interest"] for item in payments]
        )
    else:
        from los.services.pricing import _dated_schedule_apr, _fee_total, _reconcile_dated_calculation

        try:
            _reconcile_dated_calculation(dated, source)
            paid_at_closing = _fee_total(rt, request_id, "finance_charge", prepaid_only=True) + prepaid
            actual_apr = _dated_schedule_apr(
                dated,
                terms["loan_amount"],
                paid_at_closing,
                rt.store.current("pricing_terms", terms_id),
                rt.store.current("credit_request", request_id),
                allow_signed_prepaid=paid_at_closing < 0,
            )
        except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
            raise FactError(f"APR: the dated schedule needs review: {exc}") from exc
    if disclosed_apr != actual_apr:
        raise FactError("APR: the calculation evidence does not match the current APR.")
    reg_b = current(rt.conn, "AR-07", request_id)
    hpml = current(rt.conn, "AR-05", request_id)
    copies = reg_b.details.get("appraisal_copies_required") if reg_b else None
    appraisal = purchase["appraisal_applies"]
    if appraisal and copies is True and reg_b.outcome == "applies":
        rights_results = (reg_b,)
    elif (
        not appraisal
        and copies is False
        and reg_b.outcome in {"applies", "does_not_apply"}
        and hpml is not None
        and hpml.outcome == "not_hpml"
    ):
        rights_results = (reg_b, hpml)
    else:
        raise FactError("Appraisal: applicable appraisal-copy rights need review.")
    if as_of is not None:
        from datetime import datetime

        for result in rights_results:
            evaluated = datetime.fromisoformat(result.evaluated_at)
            if evaluated.tzinfo is None or evaluated > as_of:
                raise FactError("Appraisal: the determination was recorded after the send time.")
    schedule = source["schedule"][:60]
    five = five_year_comparison(
        payments=[
            (
                Decimal(str(row["principal"])) + Decimal(str(row["interest"])),
                Decimal(str(row["principal"])),
                Decimal(str(row["mortgage_insurance"])),
            )
            for row in schedule
        ],
        loan_costs=loan_costs,
    )
    air = None
    ranges = []
    if is_arm:
        periods, bounds = source.get("rate_periods"), calculation.get("projected_bounds")
        detail = contract.get("increase_details", {})
        if (
            not isinstance(periods, list)
            or len(periods) != 2
            or not isinstance(bounds, list)
            or len(bounds) != 2
            or periods[1].get("start_month") != detail.get("first_rate_change_month")
            or detail.get("first_payment_change_month") != detail.get("first_rate_change_month")
            or detail.get("maximum_rate_first_month") != detail.get("first_rate_change_month")
            or detail.get("maximum_payment_first_month") != detail.get("first_payment_change_month")
        ):
            raise FactError("Adjustable Interest Rate: rate and payment timing evidence needs review.")
        if (
            _fact(rt, "pricing_terms", terms_id, "adjust_frequency") != "annual"
            or transaction["adjustment_frequency_months"] != 12
            or transaction["introductory_period_months"] + 1 != detail["first_rate_change_month"]
        ):
            raise FactError("Adjustable Interest Rate: product and adjustment periods need review.")
        margin = _fact(rt, "pricing_terms", terms_id, "margin")
        periodic_cap = _fact(rt, "pricing_terms", terms_id, "periodic_cap")
        lifetime_cap = _fact(rt, "pricing_terms", terms_id, "lifetime_cap")
        floor = _fact(rt, "pricing_terms", terms_id, "floor")
        if (
            Decimal(str(periods[1]["margin"])) != margin
            or Decimal(str(periods[1]["periodic_cap"])) != periodic_cap
            or Decimal(str(source["contract_bounds"]["lifetime_cap"])) != lifetime_cap
            or Decimal(str(source["contract_bounds"]["floor"])) != floor
            or Decimal(str(periods[1]["annual_rate"])) != terms["interest_rate"] + lifetime_cap
            or contract["rate_may_increase"] is not True
            or contract["payment_may_increase"] is not True
        ):
            raise FactError("Adjustable Interest Rate: calculation and contract evidence do not agree.")
        from los.notices.content import _label

        air = {
            "index": _label(rt, "pricing_terms.index_name", _fact(rt, "pricing_terms", terms_id, "index_name")),
            "margin": percent(margin),
            "initial_rate": percent(terms["interest_rate"]),
            "minimum_rate": percent(floor),
            "maximum_rate": percent(terms["interest_rate"] + lifetime_cap),
            "first_change_month": detail["first_rate_change_month"],
            "subsequent_change_months": 12,
            "first_change_limit": percent(periodic_cap),
            "subsequent_change_limit": percent(periodic_cap),
            "maximum_payment": Decimal(str(bounds[1]["high_exact"])),
            "maximum_payment_display": cost_subtotal([Decimal(str(bounds[1]["high_exact"]))]),
            "maximum_payment_first_month": detail["maximum_payment_first_month"],
        }
        ranges = [
            {
                "start_month": item["start_month"],
                "low_exact": Decimal(str(item["low_exact"])),
                "high_exact": Decimal(str(item["high_exact"])),
                "low_display": Decimal(str(item["low"])),
                "high_display": Decimal(str(item["high"])),
                "total_low_display": projected_total(Decimal(str(item["low_exact"])), Decimal(0), escrow_monthly),
                "total_high_display": projected_total(Decimal(str(item["high_exact"])), Decimal(0), escrow_monthly),
            }
            for item in bounds[1:]
        ]
        cash = alternative_cash_to_close(terms["loan_amount"], closing_costs, purchase["total_payoffs"])
    else:
        cash = purchase_cash_to_close(
            closing_costs=closing_costs,
            loan_amount=terms["loan_amount"],
            sale_price=transaction["sale_price"],
            assumed_loans=purchase["assumed_loans"],
            third_party_payments=purchase["third_party_payments"],
            deposit=purchase["deposit"],
            seller_credits=purchase["seller_credits"],
            other_adjustments=purchase["other_adjustments"],
        )
    rounded_cash = {
        key: (-cost_subtotal([-value]) if value < 0 else cost_subtotal([value]))
        for key, value in cash.items()
        if key not in {"cash_to_close", "closing_costs_financed"}
    }
    if not is_arm:
        rounded_cash["closing_costs_financed"] = -cost_subtotal([-cash["closing_costs_financed"]])
        rounded_cash["closing_costs"] = closing_costs_display
    else:
        rounded_cash["closing_costs"] = -closing_costs_display
    rounded_cash["cash_to_close"] = sum(rounded_cash.values(), Decimal(0))
    if is_arm and cash["closing_costs_financed"] > 0:
        rounded_cash["closing_costs_financed"] = cost_subtotal([cash["closing_costs_financed"]])
    monthly_taxes = purchase["property_tax_monthly"] + purchase["insurance_monthly"] + purchase["assessments_monthly"]

    def inclusion(field):
        amount = escrowed.get(field, Decimal(0))
        if amount == 0:
            return "not in escrow"
        return "in escrow" if amount == purchase[field] else "partly in escrow"

    return {
        "general": {**data["general"], **transaction, "rate_lock": data["rate_lock"]},
        "loan_terms": {
            "loan_amount": terms["loan_amount"],
            "loan_amount_display": format(terms["loan_amount"], ".0f")
            if terms["loan_amount"] == terms["loan_amount"].to_integral_value()
            else format(terms["loan_amount"], "f"),
            "interest_rate": percent(terms["interest_rate"]),
            "interest_rate_exact": terms["interest_rate"],
            "principal_and_interest": terms["principal_and_interest"],
            **contract,
        },
        "projected_payment": {
            "years": f"1-{((air['first_change_month'] - 1 if air else len(payments)) + 11) // 12}",
            "principal_and_interest": terms["principal_and_interest"],
            "mortgage_insurance": Decimal(0),
            "escrow": cost_subtotal([escrow_monthly]),
            "escrow_exact": escrow_monthly,
            "total_monthly": projected_total(terms["principal_and_interest"], Decimal(0), escrow_monthly),
            "taxes_insurance_assessments": cost_subtotal([monthly_taxes]),
            "taxes_insurance_assessments_exact": monthly_taxes,
            "tax_basis": purchase["tax_basis"],
            "insurance_basis": purchase["insurance_basis"],
            "property_tax_monthly": purchase["property_tax_monthly"],
            "insurance_monthly": purchase["insurance_monthly"],
            "assessments_monthly": purchase["assessments_monthly"],
            "included_in_escrow": escrow is not None,
            "property_tax_escrow": inclusion("property_tax_monthly"),
            "insurance_escrow": inclusion("insurance_monthly"),
            "assessments_escrow": inclusion("assessments_monthly"),
            "adjustable_ranges": ranges,
        },
        "costs": data["costs"],
        "loan_costs_display": loan_costs_display,
        "other_costs_display": other_costs_display,
        **({"initial_escrow": escrow} if escrow is not None else {}),
        **({"prepaid_interest": prepaid_line} if prepaid_line is not None else {}),
        **({"points": point_line} if point_line is not None else {}),
        "closing_costs_display": closing_costs_display,
        **(
            {
                "lender_credits_display": -cost_subtotal([credit_total]),
                "specific_lender_credits": specific,
                "general_lender_credits": general_credit,
            }
            if credit_total
            else {}
        ),
        "cash_to_close": cash,
        "cash_to_close_display": rounded_cash,
        "alternative_cash_table": is_arm,
        **({"adjustable_interest_rate": air} if air is not None else {}),
        "comparisons": {
            "in_five_years": five["total_disclosed"],
            "principal_paid": five["principal_disclosed"],
            "five_year_exact": five,
            "apr": percent(disclosed_apr),
            "apr_calculation_value": disclosed_apr,
            "total_interest_percentage": percent(Decimal(str(calculation["total_interest_percentage"]))),
            "total_interest_percentage_exact": Decimal(str(calculation["total_interest_percentage"])),
        },
        "contact": supp["contact"],
        **(
            {
                "appraisal_statements": [
                    "The lender may order an appraisal to find the property's value and may charge you for it.",
                    "The lender will promptly provide a copy of any appraisal even if the loan does not close.",
                    "You may pay for an additional appraisal for your own use.",
                ]
            }
            if appraisal
            else {}
        ),
        **(
            {
                "foreclosure_statement": "Refinancing may cause you to lose protections under state law. "
                "If foreclosure proceeds do not cover what you owe, you may have to pay the remaining balance. "
                "Consult an attorney for more information."
            }
            if is_arm
            else {}
        ),
        "signature_line": purchase["signature_line"],
        "homeowners_insurance_statement": purchase["homeowners_insurance_statement"],
        "website": "www.consumerfinance.gov/mortgage-estimate",
        "request_id": request_id,
        "credit_request_id": request_id,
        "rate_lock_expiry": data["rate_lock"].get("rate_lock_expires_at", "no rate lock"),
        "tolerance_charges": [
            {"fee_id": line["fee_id"], "amount": line["amount"], "bucket": line["tolerance_bucket"]}
            for section in ("f1", "f2", "f3", "g1", "g2", "g3", "g4")
            for line in data["costs"][section]["lines"]
        ],
        "evidence_event_ids": supp["evidence_event_ids"],
        "calculation_input_fact_ids": terms["calculation_input_fact_ids"],
        "not_applicable": {
            "adjustable_payment_table": "No non-rate payment change or seasonal payment.",
            **(
                {}
                if appraisal
                else {"appraisal_statements": "No Regulation B appraisal-copy duty and not a higher-priced mortgage."}
            ),
            **(
                {}
                if is_arm
                else {
                    "adjustable_rate_table": "The interest rate cannot increase.",
                    "refinance_foreclosure_statement": "This is a purchase.",
                }
            ),
            "construction_reservation": "No construction reservation is disclosed.",
        },
    }


@implements("N-08")
def refinance_facts(facts: dict) -> dict:
    """Validate raw facts for the narrow no-seller alternative table."""
    from decimal import Decimal, InvalidOperation

    amounts = (
        "total_payoffs",
        "specific_lender_credits",
        "general_lender_credits",
        "property_tax_monthly",
        "insurance_monthly",
        "assessments_monthly",
    )
    flags = (
        "all_required_settlement_costs_identified",
        "appraisal_applies",
        "signature_line",
        "homeowners_insurance_statement",
    )
    if not isinstance(facts, dict) or set(facts) - {*amounts, *flags, "tax_basis", "insurance_basis"}:
        raise FactError("Payoffs and Payments: unrecognized refinance evidence.")
    result = {}
    for field in amounts:
        try:
            raw = facts[field]
            if isinstance(raw, (float, bool)):
                raise ValueError("exact amount required")
            value = Decimal(str(raw))
            if not value.is_finite() or value < 0:
                raise ValueError("nonnegative amount required")
        except (KeyError, ValueError, InvalidOperation) as exc:
            raise FactError(f"Payoffs and Payments: establish {field} as an exact amount.") from exc
        result[field] = value
    for field in flags:
        if type(facts.get(field)) is not bool:
            raise FactError(f"Other Considerations: establish {field}.")
        result[field] = facts[field]
    if not result["all_required_settlement_costs_identified"]:
        raise FactError("Closing Costs: complete the settlement cost inventory.")
    for field in ("tax_basis", "insurance_basis"):
        if not isinstance(facts.get(field), str) or not facts[field].strip():
            raise FactError(f"Taxes, Insurance & Assessments: establish {field}.")
        result[field] = facts[field]
    return result
