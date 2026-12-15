"""Decide Regulation X coverage independently from its disclosure routes."""

from los.rules import respa_lender, respa_property, respa_transaction
from los.rules.base import INDETERMINATE, Result, RuleContext, rule
from los.spec import implements

_CITES = ("12 CFR 1024.2(b)", "12 CFR 1024.5")


def _result(outcome, reason, *, route="unknown", missing=()):
    return Result(
        outcome,
        details={"reason": reason, "disclosure_route": route},
        rationale=reason,
        cites=_CITES,
        missing_facts=missing,
    )


def _review(request, field, message):
    return _result(INDETERMINATE, message, missing=(f"credit_request:{request}:{field}",))


def _source(ctx, request, field, value):
    if not isinstance(value, dict) or not isinstance(value.get("source"), str) or not value["source"].strip():
        return None
    as_of = respa_transaction.iso_date(value.get("as_of_date"))
    if not as_of or as_of > ctx.as_of or value.get("request_id") != request:
        return None
    return value if ctx.documented_request_fact(request, field, value) else None


@rule("AR-20", subject="credit_request", depends_on=("AR-01", "AR-04"), outcomes=("covered", "exempt", INDETERMINATE))
@implements("AR-20", "226")
def respa_coverage(ctx: RuleContext, request: str) -> Result:
    purpose = ctx.outcome("AR-01", request).outcome
    if purpose in ("business_commercial", "agricultural"):
        return _result("exempt", "The current primary purpose is business or agricultural.")
    if purpose != "consumer":
        return _result(INDETERMINATE, "The primary purpose needs review.", missing=(f"determination:AR-01:{request}",))
    transaction = _source(
        ctx,
        request,
        "respa_transaction_basis",
        ctx.fact("credit_request", request, "respa_transaction_basis", default=None),
    )
    if transaction is None:
        return _review(request, "respa_transaction_basis", "The loan transaction needs current documentary evidence.")
    if transaction.get("scope_snapshot") != respa_transaction.scope_versions(ctx, request, transaction):
        return _review(request, "respa_transaction_basis", "A material loan fact changed after the RESPA attestation.")
    property_record = _source(
        ctx, request, "respa_property_basis", ctx.fact("credit_request", request, "respa_property_basis", default=None)
    )
    scope = respa_property.current_scope(ctx, request)
    property_result = respa_property.assess(property_record or {}, scope)
    binding = ctx.binding_status()
    if binding == "review":
        return _review(request, "respa_transaction_basis", "The release binding needs review.")
    exception_options = {}
    if binding == "matched" and transaction.get("kind") in ("construction", "vacant"):
        source = ctx.setting(
            "respa.temporary_and_vacant.coverage", unit="none", selector="event_date", value_type="object"
        )
        try:
            value = source.value
            if value["construction_operator"] != "ge" or value["vacant_land_operator"] != "le":
                raise ValueError
            construction_years = int(value["construction_term_years"])
            vacant_years = int(value["vacant_land_years"])
            if not 0 < construction_years <= 100 or not 0 < vacant_years <= 100:
                raise ValueError
        except (AttributeError, KeyError, TypeError, ValueError):
            return _review(request, "respa_transaction_basis", "The dated transaction exception source needs review.")
        exception_options = {"construction_years": construction_years, "vacant_years": vacant_years}
    exception = respa_transaction.assess_exception(
        transaction, property_result.modes, security_complete=property_result.complete, **exception_options
    )
    if exception == "exempt":
        return _result("exempt", "The documented transaction meets a specific exception.")
    if exception == "unknown":
        return _review(request, "respa_transaction_basis", "The transaction exception needs review.")
    if property_result.proven_negative:
        return _result("exempt", "The documented record does not establish qualifying residential security.")
    contract = transaction.get("kind") == "funded_land_contract"
    modes = property_result.modes.values()
    if (
        "present" not in modes
        and "future_structure" in modes
        and transaction.get("kind") != "vacant"
        and any(
            mode == "future_structure"
            and (scope[link]["has_structure"] == "N" or scope[link]["collateral_kind"] == "unimproved_land")
            for link, mode in property_result.modes.items()
        )
    ):
        return _review(request, "respa_transaction_basis", "The documented loan on vacant property needs review.")
    if not (
        ("contract_property" in modes) if contract else any(mode in ("present", "future_structure") for mode in modes)
    ):
        return _review(request, "respa_property_basis", "The current qualifying property and lien basis needs review.")
    lender = _source(
        ctx, request, "respa_lender_basis", ctx.fact("credit_request", request, "respa_lender_basis", default=None)
    )
    binding = ctx.binding_status()
    if binding == "review":
        return _review(request, "respa_lender_basis", "The release binding needs review.")
    kwargs = {}
    if binding == "matched":
        lender_day = respa_transaction.iso_date(lender.get("event_date")) if lender else None
        evidence_day = respa_transaction.iso_date(lender.get("as_of_date")) if lender else None
        volume_row = (
            ctx.setting(
                "respa.lender.annual_volume", unit="USD", selector="event_date", value_type="decimal", as_of=lender_day
            )
            if lender_day and evidence_day and lender_day <= evidence_day <= ctx.as_of
            else None
        )
        support_row = volume_row
        if support_row is None:
            support_row = ctx.setting(
                "respa.lender.annual_volume", unit="USD", selector="event_date", value_type="decimal"
            )
        if support_row is None or support_row.value < 0:
            return _review(request, "respa_lender_basis", "The dated lender source needs review.")
        kwargs["volume_limit"] = volume_row.value if volume_row is not None and volume_row.value >= 0 else None
    if lender is None or respa_lender.qualifies(lender, request, contract=contract, **kwargs) is not True:
        return _review(request, "respa_lender_basis", "A qualifying lender or funding connection needs evidence.")
    trid = ctx.outcome("AR-04", request).outcome
    executed_terms = ctx.respa_executed_amount(request)
    current_assistance = transaction.get("assistance_terms_snapshot") == executed_terms and executed_terms is not None
    assist = respa_transaction.qualify_assistance(
        transaction.get("assistance_3h"),
        subordinate_lien=property_result.subordinate_lien,
        executed_terms=executed_terms if current_assistance else None,
    )
    integrated = transaction.get("integrated_disclosure_applicable")
    if trid == "covered" and integrated is True:
        route = "partial_trid"
    elif assist is True:
        route = "partial_3h"
    elif trid == "not_covered" and integrated is False and assist is False:
        route = "other"
    else:
        route = "unknown"
    return _result("covered", "The documented credit request meets the modeled RESPA coverage predicates.", route=route)
