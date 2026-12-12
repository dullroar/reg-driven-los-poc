"""Read actual escrow analysis and reconcile its aggregate deposit."""

from decimal import Decimal

from los.calc.escrow import sourced_charge
from los.errors import FactError
from los.spec import implements

ESCROW_DEPOSIT_ID = "initial-escrow"


@implements("N-08")
def purchase_escrow(rt, app, request, profile, allocation, *, as_of):
    from los.deadlines.escrow_evidence import valid_account
    from los.notices.escrow_content import statement_content
    from los.notices.loan_estimate_escrow import initial_escrow_disclosure
    from los.operations.escrow import ESTABLISHED
    from los.rules.determinations import current
    from los.workflow.events import events_of

    property_monthly = {
        "Property Taxes": profile["property_tax_monthly"],
        "Homeowner's Insurance": profile["insurance_monthly"],
        "Other Assessments": profile["assessments_monthly"],
    }
    total_property_monthly = sum(property_monthly.values())
    escrow_rows = [line for line in allocation["lines"] if line["section"] == "g3"]
    if "escrow_account" not in profile:
        hpml = current(rt.conn, "AR-05", request)
        if escrow_rows or (hpml and hpml.details.get("escrow_required") is True):
            raise FactError("Escrow Account: provide the applicable aggregate analysis.")
        return {
            "exists": False,
            "annual_costs": total_property_monthly * 12,
            "reason": profile["escrow_reason"],
            "waiver_fee": profile["escrow_waiver_fee"],
            "monthly": Decimal(0),
            "escrowed_by_label": {},
        }
    source = profile["escrow_account"]
    if not isinstance(source, dict) or set(source) != {"event_id", "line_items"} or type(source["event_id"]) is not int:
        raise FactError("Escrow Account: identify the established account and each collection term.")
    matches = [
        event
        for event in events_of(rt, app, ESTABLISHED)
        if event.event_id == source["event_id"]
        and event.payload.get("credit_request_id") == request
        and event.occurred_at <= as_of
        and event.recorded_at <= as_of
        and valid_account(rt, event)
    ]
    if len(matches) != 1:
        raise FactError("Escrow Account: the current request needs its documented aggregate analysis.")
    account = matches[0]
    analysis = statement_content(account)
    initial = Decimal(analysis["initial_deposit"])
    monthly = Decimal(analysis["monthly_escrow"])
    labels = {
        "property_tax": "Property Taxes",
        "homeowners_insurance": "Homeowner's Insurance",
        "assessment": "Other Assessments",
    }
    charges = tuple(sourced_charge(item) for item in analysis["charges"])
    collections = initial_escrow_disclosure(charges, monthly, source["line_items"])
    if set(collections["monthly_by_category"]) - labels.keys():
        raise FactError("Escrow Account: identify flood insurance separately before disclosing it.")
    escrowed = {labels[key]: value for key, value in collections["monthly_by_category"].items()}
    if any(value > property_monthly[label] for label, value in escrowed.items()):
        raise FactError("Escrow Account: escrowed charges exceed the documented property costs.")
    if initial and (
        len(escrow_rows) != 1
        or escrow_rows[0].get("kind") != "initial_escrow"
        or escrow_rows[0]["fee_id"] != ESCROW_DEPOSIT_ID
        or escrow_rows[0]["amount"] != initial
        or escrow_rows[0]["paid"]["borrower_at"] != initial
    ):
        raise FactError("Initial Escrow Payment: reconcile the full aggregate deposit to borrower-paid closing costs.")
    if not initial and escrow_rows:
        raise FactError("Initial Escrow Payment: this account has no aggregate deposit.")
    return {
        "exists": True,
        "account_event_id": account.event_id,
        "annual_costs": total_property_monthly * 12,
        "annual_escrowed_costs": monthly * 12,
        "annual_non_escrowed_costs": (total_property_monthly - monthly) * 12,
        "initial": initial,
        "collections": collections["lines"],
        "aggregate_adjustment": initial - collections["exact_total"],
        "monthly": monthly,
        "escrowed_by_label": escrowed,
    }
