"""Versioned written-agreement evidence for scoped personal credit."""

from decimal import Decimal


def snapshot(ctx, request):
    for field in ("credit_form", "requested_amount", "term_months", "payment_frequency"):
        ctx.fact("credit_request", request, field, default=None)
    allocations = sorted(ctx.children("credit_request", request, "purpose_allocation"))
    for item in allocations:
        for field in ("amount", "purpose_class", "use_of_proceeds", "property_improved_or_acquired"):
            ctx.fact("purpose_allocation", item, field, default=None)
    links = {}
    has_vehicle = False
    for link in sorted(ctx.children("credit_request", request, "collateral_link")):
        asset = ctx.parent("collateral_link", link, "collateral")
        ctx.fact("collateral_link", link, "lien_position", default=None)
        kind = ctx.fact("collateral", asset, "collateral_type", default=None)
        if kind == "motor_vehicle":
            has_vehicle = True
            ctx.fact("collateral", asset, "owner_party_ids", default=None)
        links[link] = asset
    primary = []
    if has_vehicle:
        app = ctx.parent("credit_request", request, "application")
        for party_link in sorted(ctx.children("application", app, "application_party")):
            role = ctx.fact("application_party", party_link, "role", default=None)
            liability = ctx.fact("application_party", party_link, "liability", default=None)
            if role in ("applicant", "co_applicant", "borrower", "co_borrower") and liability == "primary":
                person = ctx.parent("application_party", party_link, "party")
                if ctx.fact("party", person, "party_kind", default=None) == "individual":
                    primary.append(person)
    return {"allocations": allocations, "links": links, "primary": sorted(primary), "facts": dict(ctx.facts_read)}


def same_scope(ctx, request, payload):
    fresh = type(ctx)(ctx._source, ctx.as_of)
    scope = snapshot(fresh, request)
    ctx.facts_read.update(fresh.facts_read)
    return payload.get("credit_request_id") == request and payload.get("scope_snapshot") == scope


def current(ctx, request, payload, *, installment_threshold=4):
    fresh = type(ctx)(ctx._source, ctx.as_of)
    scope = snapshot(fresh, request)
    ctx.facts_read.update(fresh.facts_read)
    return (
        payload.get("credit_request_id") == request
        and payload.get("purpose") == "personal_loan"
        and payload.get("financed_object") == ""
        and payload.get("consumer_credit") is True
        and payload.get("reg_z_disclosures_apply") is True
        and type(payload.get("written_installment_count")) is int
        and payload["written_installment_count"] > installment_threshold
        and bool(payload.get("written_agreement_document_id"))
        and _security_scope(ctx, request, payload, scope)
        and payload.get("scope_snapshot") == scope
        and ctx.fact("credit_request", request, "credit_form", default=None) == "closed_end"
        and ctx.fact("credit_request", request, "payment_frequency", default=None) == "monthly"
        and ctx.fact("credit_request", request, "term_months", default=None) == payload["written_installment_count"]
    )


def _security_scope(ctx, request, payload, scope):
    if not scope["links"]:
        return payload.get("secured_object") == "" and not payload.get("title_evidence_document_id")
    asset = payload.get("secured_object")
    if not isinstance(asset, str) or not asset or not payload.get("title_evidence_document_id"):
        return False
    if len(scope["links"]) != 1 or list(scope["links"].values()) != [asset]:
        return False
    link = next(iter(scope["links"]))
    position = ctx.fact("collateral_link", link, "lien_position", default=None)
    owners = ctx.fact("collateral", asset, "owner_party_ids", default=None)
    if (
        type(position) is not int
        or position <= 0
        or ctx.fact("collateral", asset, "collateral_type", default=None) != "motor_vehicle"
        or not isinstance(owners, list)
        or not owners
        or any(not isinstance(x, str) or not x for x in owners)
        or not set(owners).intersection(scope["primary"])
    ):
        return False
    amount = ctx.fact("credit_request", request, "requested_amount", default=None)
    total = Decimal(0)
    for item in scope["allocations"]:
        value = ctx.fact("purpose_allocation", item, "amount", default=None)
        if (
            not isinstance(value, Decimal)
            or value <= 0
            or ctx.fact("purpose_allocation", item, "purpose_class", default=None) != "personal_family_household"
            or ctx.fact("purpose_allocation", item, "use_of_proceeds", default=None) != "other"
            or ctx.fact("purpose_allocation", item, "property_improved_or_acquired", default=None) is not None
        ):
            return False
        total += value
    return bool(scope["allocations"]) and isinstance(amount, Decimal) and amount > 0 and total == amount


def cash_out_proved(ctx, request, payload):
    from decimal import Decimal

    if payload.get("cash_out") is not True or payload.get("purpose") not in (
        "personal_property_purchase",
        "vehicle_purchase",
    ):
        return False
    asset = payload.get("financed_object")
    if not isinstance(asset, str) or not asset or asset != payload.get("secured_object"):
        return False
    links = ctx.children("credit_request", request, "collateral_link")
    matching = [link for link in links if ctx.parent("collateral_link", link, "collateral") == asset]
    if (
        len(matching) != 1
        or type(position := ctx.fact("collateral_link", matching[0], "lien_position", default=None)) is not int
        or position <= 0
    ):
        return False
    kind = ctx.fact("collateral", asset, "collateral_type", default=None)
    use_expected = "purchase_motor_vehicle" if payload["purpose"] == "vehicle_purchase" else "machinery_equipment"
    if kind not in (("motor_vehicle",) if payload["purpose"] == "vehicle_purchase" else ("equipment", "other")):
        return False
    total = Decimal(0)
    purchase = cash = False
    for allocation in ctx.children("credit_request", request, "purpose_allocation"):
        amount = ctx.fact("purpose_allocation", allocation, "amount", default=None)
        use = ctx.fact("purpose_allocation", allocation, "use_of_proceeds", default=None)
        target = ctx.fact("purpose_allocation", allocation, "property_improved_or_acquired", default=None)
        purpose = ctx.fact("purpose_allocation", allocation, "purpose_class", default=None)
        if not isinstance(amount, Decimal) or amount <= 0 or purpose != "personal_family_household":
            return False
        if use == use_expected and target == asset:
            purchase = True
        elif use == "other" and target is None:
            cash = True
        else:
            return False
        total += amount
    requested = ctx.fact("credit_request", request, "requested_amount", default=None)
    return purchase and cash and isinstance(requested, Decimal) and total == requested
