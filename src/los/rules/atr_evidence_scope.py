"""Inputs that bind an underwriting review to one borrower group and loan."""

from datetime import date

_REQUEST = (
    "dti_evidence",
    "product_id",
    "credit_form",
    "requested_amount",
    "term_months",
    "amortization_months",
    "first_payment_date",
    "maturity_date",
    "payment_frequency",
    "expected_closing_date",
    "bridge_loan",
    "initial_construction_of_dwelling",
    "reverse_mortgage",
    "home_equity_line",
    "primary_purpose_analysis",
)
_PRICING = (
    "note_rate",
    "rate_type",
    "rate_set_date",
    "index_name",
    "margin",
    "floor",
    "periodic_cap",
    "lifetime_cap",
    "adjust_frequency",
    "accrual_basis",
    "calculation_evidence",
    "apr_schedule",
    "apr",
    "apor",
    "apor_table_date",
    "rate_spread",
)
_PARTY_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}
_CHILD_INPUTS = (
    ("pricing_terms", _PRICING),
    ("purpose_allocation", ("amount", "purpose_class", "use_of_proceeds", "property_improved_or_acquired")),
    ("collateral_link", ("lien_position",)),
    ("fee", ("amount", "fee_type", "paid_by", "payee_party_id", "paid_to_category", "finance_charge_evidence")),
)
_COLLATERAL = ("collateral_type", "has_structure", "residential_units", "attached_to_real_property", "cooperative_unit")
_SCOPE_REQUEST = (
    "credit_form",
    "bridge_loan",
    "initial_construction_of_dwelling",
    "term_months",
    "reverse_mortgage",
    "home_equity_line",
    "product_id",
    "primary_purpose_analysis",
)


def obligors(ctx, request):
    """Read each primary applicant or borrower and the link facts that select them."""
    application = ctx.parent("credit_request", request, "application")
    parties = set()
    for link in ctx.children("application", application, "application_party"):
        role = ctx.fact("application_party", link, "role", default=None)
        liability = ctx.fact("application_party", link, "liability", default=None)
        if role in _PARTY_ROLES and liability == "primary":
            parties.add(ctx.parent("application_party", link, "party"))
    return sorted(parties)


def snapshot(ctx, request, *, scope_only=False):
    """Capture examined versions, including absent optional inputs and each scoped child."""
    application = ctx.parent("credit_request", request, "application")
    sources = {}

    def bind(entity, entity_id, attributes):
        for attribute in attributes:
            ctx.fact(entity, entity_id, attribute, default=None)
            key = f"{entity}:{entity_id}:{attribute}"
            sources[key] = ctx.facts_read.get(key)

    bind("application", application, ("originating_institution_id", "received_at"))
    bind("credit_request", request, _SCOPE_REQUEST if scope_only else _REQUEST)
    for entity, attributes in _CHILD_INPUTS:
        if scope_only and entity in ("pricing_terms", "fee"):
            continue
        for child in ctx.children("credit_request", request, entity):
            bind(entity, child, attributes)
            if entity == "collateral_link":
                collateral = ctx.parent(entity, child, "collateral")
                bind("collateral", collateral, _COLLATERAL)
                for structure in ctx.children("collateral", collateral, "structure"):
                    bind("structure", structure, ("structure_kind", "residential_use", "residential_units"))
    for link in ctx.children("application", application, "application_party"):
        bind("application_party", link, ("role", "liability"))
        bind("party", ctx.parent("application_party", link, "party"), ("party_kind",))
    return sources


def current(ctx, request, record):
    """Confirm the provenance and the version of every bound input."""
    return _current(ctx, request, record, "atr_evidence", scope_only=False)


def current_scope(ctx, request, record):
    """Check the documented scope claim against the current collateral and loan."""
    return _current(ctx, request, record, "atr_scope_evidence", scope_only=True)


def _current(ctx, request, record, attribute, *, scope_only):
    if not isinstance(record, dict) or record.get("request_id") != request:
        return False
    day = record.get("as_of_date")
    try:
        past_or_current = date.fromisoformat(day) <= ctx.as_of
    except (TypeError, ValueError):
        return False
    return (
        past_or_current
        and ctx.documented_request_fact(request, attribute, record)
        and record.get("source_snapshot") == snapshot(ctx, request, scope_only=scope_only)
    )
