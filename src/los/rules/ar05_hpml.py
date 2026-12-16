"""AR-05 Higher-priced mortgage loan (specification Part II, section 5; requirements 128 to 136).

| Condition                                                                      | Outcome        |
| AR-03 is not `covered`                                                         | not_applicable |
| The credit is not closed-end                                                   | not_applicable |
| No linked collateral is the consumer's principal dwelling (AR-02)              | not_applicable |
| `rate_spread` is at or above the threshold for the lien position and the size  | hpml           |
| Otherwise                                                                      | not_hpml       |

Threshold: a subordinate lien uses the subordinate spread. A first lien with a loan amount over the
conforming limit of the year of `rate_set_date` uses the jumbo spread. Every other first lien uses the
conforming spread.

For an HPML the rule also decides three things:

- Escrow (131): required for a first lien, unless the first matching exemption applies: cooperative unit,
  initial construction, bridge loan of 12 months or less, reverse mortgage, PACE, small creditor.
- Appraisal (135): required unless the first matching exemption applies: qualified mortgage, small loan,
  manufactured home not attached to real property, initial construction, bridge loan of 12 months or less,
  reverse mortgage, streamlined refinance.
- Second appraisal (133, 134): for the purchase of the dwelling, when the seller held it a short time and
  the price rose by more than the parameter percent.

Subject: a credit request. Reads: the AR-03 outcome of the credit request; the AR-02 result of each linked
collateral; `credit_form`, the loan amount and the exemption flags of the credit request; `lien_position`
of the link; the collateral type and the seller facts of the collateral; `rate_spread` and `rate_set_date`
of the latest `pricing_terms`; `use_of_proceeds` of each `purpose_allocation`; the HPML parameters and the
annual tables `conforming_limit` and `hpml_appraisal_exemption`.
"""

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from los.rules.base import INDETERMINATE, UNKNOWN, DictSource, MissingFact, Result, RuleContext, rule
from los.spec import implements

HPML = "hpml"
NOT_HPML = "not_hpml"
NOT_APPLICABLE = "not_applicable"
OUTCOMES = (HPML, NOT_HPML, NOT_APPLICABLE, INDETERMINATE)

CITES = (
    "12 CFR 1026.35(a)(1)",
    "12 CFR 1026.35(b)(1)-(2)",
    "12 CFR 1026.35(c)(2)",
    "12 CFR 1026.35(c)(4)",
)
DEFINITION_CITES = ("12 CFR 1026.35(a)(1)",)

# 12 CFR 1026.35(b)(2)(i)(C) and (c)(2)(vi) state "twelve months or less" in the text of the rule.
# No parameter carries this value yet, and the step file fixes it. See the notes of the draft.
BRIDGE_LOAN_MAX_TERM_MONTHS = 12
PRINCIPAL_FIELDS = ("note_amount", "commitment_amount", "approved_amount", "requested_amount")


@rule("AR-05", subject="credit_request", depends_on=("AR-03", "AR-02", "AR-22"), outcomes=OUTCOMES, version="2")
@implements("AR-05", "128", "129", "130", "131", "133", "134", "135")
def hpml(ctx: RuleContext, credit_request_id: str) -> Result:
    coverage = ctx.outcome("AR-03", credit_request_id)
    if coverage.outcome == INDETERMINATE:
        return Result(
            INDETERMINATE,
            details=_details(),
            rationale="Regulation Z coverage (AR-03) is not decided, so the HPML test cannot run.",
            missing_facts=(f"determination:AR-03:{credit_request_id}",),
        )
    if coverage.outcome != "covered":
        return _not_applicable("Regulation Z does not cover this credit (AR-03), so the HPML rules do not apply.")

    if ctx.fact("credit_request", credit_request_id, "credit_form") != "closed_end":
        return _not_applicable("The credit is not closed-end, so the HPML rules do not apply.")

    dwelling = _principal_dwelling(ctx, credit_request_id)
    if dwelling is None:
        return _not_applicable("No collateral of this credit is the consumer's principal dwelling.")
    link_id, collateral_id = dwelling

    pricing_id, rate_set_date = _latest_pricing_terms(ctx, credit_request_id)
    rate_spread = ctx.fact("pricing_terms", pricing_id, "rate_spread")
    apor_date = ctx.fact("pricing_terms", pricing_id, "apor_table_date")
    apor = ctx.fact("pricing_terms", pricing_id, "apor")
    apr = ctx.fact("pricing_terms", pricing_id, "apr")
    rate_type = ctx.fact("pricing_terms", pricing_id, "rate_type")
    term = ctx.fact("pricing_terms", pricing_id, "apor_term_used")
    months = ctx.fact("pricing_terms", pricing_id, "apor_comparable_term_months")
    current_months = ctx.fact("credit_request", credit_request_id, "term_months", default=None)
    if (
        not isinstance(rate_set_date, date)
        or rate_set_date > ctx.as_of
        or not isinstance(apor_date, date)
        or apor_date > rate_set_date
        or (rate_set_date - apor_date).days > 7
        or rate_type not in {"fixed", "adjustable"}
        or not isinstance(term, int)
        or term <= 0
        or apr - apor != rate_spread
        or (current_months is not None and current_months != months)
        or not ctx.hpml_apor_matches(rate_type, months, rate_set_date, term, apor_date, apor)
    ):
        raise MissingFact("pricing_terms", pricing_id, "comparable_apor_evidence")
    first_lien = ctx.fact("collateral_link", link_id, "lien_position") <= 1
    threshold, lien_kind = _threshold(ctx, credit_request_id, first_lien, rate_set_date, collateral_id, pricing_id)
    source_row = next((row for row in reversed(ctx.setting_reads) if row.key == "hpml.rate_spread_thresholds"), None)
    threshold_receipt = (
        {
            "bundle_id": source_row.bundle_id,
            "row_id": source_row.row_id,
            "as_of": source_row.as_of,
            "pricing_id": pricing_id,
            "link_id": link_id,
            "threshold": str(threshold),
        }
        if source_row is not None
        else None
    )

    if rate_spread < threshold:
        return Result(
            NOT_HPML,
            details=_details(
                rate_spread=str(rate_spread),
                threshold=str(threshold),
                threshold_receipt=threshold_receipt,
                principal_dwelling_collateral_id=collateral_id,
            ),
            rationale=(
                f"The rate spread {rate_spread} is below the {lien_kind} threshold {threshold}, "
                "so the loan is not a higher-priced mortgage loan. "
                "This determination is provisional until the executed principal is checked at consummation."
            ),
            cites=DEFINITION_CITES,
        )

    # A subordinate-lien HPML needs no escrow account: 12 CFR 1026.35(b)(1) covers first liens only.
    missing: list[str] = []
    escrow_exemption = ""
    appraisal_exemption = ""
    try:
        escrow_exemption = _escrow_exemption(ctx, credit_request_id, collateral_id) if first_lien else ""
        escrow_required = first_lien and not escrow_exemption
    except MissingFact as error:
        missing.append(error.reference)
        escrow_required = None
    try:
        appraisal_exemption = _appraisal_exemption(ctx, credit_request_id, collateral_id, rate_set_date)
        appraisal_required = not appraisal_exemption
    except MissingFact as error:
        missing.append(error.reference)
        appraisal_required = None
    second_appraisal_required = None
    second_appraisal_status = "pending"
    second_appraisal_reason = "The first appraisal requirement is not established."
    if appraisal_required is False:
        second_appraisal_required = False
        second_appraisal_status = "not_required"
        second_appraisal_reason = "The loan is exempt from the HPML appraisal requirement."
    else:
        try:
            purchase = _is_dwelling_purchase(ctx, credit_request_id)
            if not purchase:
                second_appraisal_required = False
                second_appraisal_status = "not_required"
                second_appraisal_reason = "The credit request is not a dwelling purchase."
            elif appraisal_required is True:
                second_appraisal_required, second_appraisal_reason = _resale_appraisal(
                    ctx, credit_request_id, collateral_id
                )
                second_appraisal_status = "required" if second_appraisal_required else "not_required"
        except MissingFact as error:
            missing.append(error.reference)
            if error.reference.startswith("purpose_allocation:") or error.reference.endswith(
                ":child:purpose_allocation"
            ):
                second_appraisal_reason = "The credit purpose is not established."
            elif error.reference.startswith("parameter:"):
                second_appraisal_reason = "A resale appraisal threshold is not available."
            elif error.reference.endswith(":hpml_prior_sale_evidence"):
                second_appraisal_reason = "Written prior sale and agreement review is missing or stale."
            else:
                second_appraisal_reason = "The seller acquisition or consumer contract facts are not established."
        except InvalidResaleChronology:
            second_appraisal_reason = "The seller acquisition date is after the consumer agreement date."

    return Result(
        HPML,
        details=_details(
            rate_spread=str(rate_spread),
            threshold=str(threshold),
            threshold_receipt=threshold_receipt,
            escrow_required=escrow_required,
            escrow_exemption=escrow_exemption,
            appraisal_required=appraisal_required,
            appraisal_exemption=appraisal_exemption,
            second_appraisal_required=second_appraisal_required,
            second_appraisal_status=second_appraisal_status,
            second_appraisal_reason=second_appraisal_reason,
            principal_dwelling_collateral_id=collateral_id,
        ),
        rationale=(
            f"The rate spread {rate_spread} is at or above the {lien_kind} threshold {threshold}, "
            "so the loan is a higher-priced mortgage loan. "
            "This result is provisional until the executed principal is checked at consummation. "
            f"Escrow: {_requirement_text(escrow_required, escrow_exemption)}; "
            f"appraisal: {_requirement_text(appraisal_required, appraisal_exemption)}; "
            f"second appraisal: {second_appraisal_status.replace('_', ' ')}."
        ),
        cites=CITES,
        missing_facts=tuple(dict.fromkeys(missing)),
    )


def _principal_dwelling(ctx: RuleContext, credit_request_id: str) -> tuple[str, str] | None:
    """Return (link ID, collateral ID) of the first collateral that is the consumer's principal dwelling.

    A collateral whose AR-02 flag is not decided makes the result indeterminate, but only when no other
    collateral is the principal dwelling. Not applicable would be the less restrictive answer.
    """
    unresolved: str | None = None
    for link_id in ctx.children("credit_request", credit_request_id, "collateral_link"):
        collateral_id = ctx.parent("collateral_link", link_id, "collateral")
        flags = ctx.outcome("AR-02", collateral_id)
        flag = flags.details.get("principal_dwelling_reg_z")
        if flag is True or flag == "Y":
            return link_id, collateral_id
        if flags.outcome == INDETERMINATE or flag is None or flag == UNKNOWN:
            unresolved = unresolved or collateral_id
    if unresolved is not None:
        raise MissingFact("determination", "AR-02", unresolved)
    return None


def _latest_pricing_terms(ctx: RuleContext, credit_request_id: str) -> tuple[str, date]:
    """Return the pricing terms with the latest rate set date. The APOR of that date applies."""
    latest: tuple[str, date] | None = None
    for pricing_id in ctx.children("credit_request", credit_request_id, "pricing_terms"):
        rate_set_date = ctx.fact("pricing_terms", pricing_id, "rate_set_date")
        if latest is None or rate_set_date >= latest[1]:
            latest = (pricing_id, rate_set_date)
    if latest is None:
        raise MissingFact("credit_request", credit_request_id, "pricing_terms")
    return latest


def _threshold(
    ctx: RuleContext, credit_request_id: str, first_lien: bool, rate_set_date: date, collateral_id: str, pricing_id: str
) -> tuple[Decimal, str]:
    """Return the spread threshold of 12 CFR 1026.35(a)(1) and a short name of the lien kind."""
    binding = _binding(ctx)
    if binding not in ("legacy", "matched"):
        raise MissingFact("parameter", "hpml.rate_spread_thresholds", "verified_release")

    def checked_spreads() -> dict[str, Decimal] | None:
        if binding == "legacy":
            return None
        row = ctx.setting(
            "hpml.rate_spread_thresholds",
            unit="none",
            selector="rate_set_date",
            value_type="object",
            as_of=rate_set_date,
        )
        if (
            row is None
            or not isinstance(row.value, dict)
            or row.value.get("operator") != "ge"
            or row.value.get("unit") != "percentage_point"
        ):
            raise MissingFact("parameter", "hpml.rate_spread_thresholds", "dated_row")
        try:
            spreads = {
                name: Decimal(row.value[name])
                for name in ("subordinate_lien", "first_lien_above_limit", "first_lien_at_or_below_limit")
            }
            if any(not value.is_finite() or value < 0 for value in spreads.values()):
                raise ValueError
        except (KeyError, TypeError, ValueError, ArithmeticError):
            raise MissingFact("parameter", "hpml.rate_spread_thresholds", "invalid_row") from None
        return spreads

    if not first_lien:
        spreads = checked_spreads()
        return (
            spreads["subordinate_lien"] if spreads is not None else ctx.param("hpml_spread_subordinate")
        ), "subordinate lien"
    year = rate_set_date.year
    name = f"conforming_limit.{year}.baseline_1_unit"
    limit = ctx.param(name, as_of=rate_set_date)  # check_rule_reads: ignore (annual table)
    if ctx.national_baseline_status(name, rate_set_date) == "review":
        raise MissingFact("parameter", name, "verified_release")
    amount = _loan_amount(ctx, credit_request_id)
    if amount > limit:
        evidence = ctx.fact("credit_request", credit_request_id, "hpml_limit_evidence")
        county = ctx.fact("collateral", collateral_id, "county_fips")
        units = ctx.fact("collateral", collateral_id, "residential_units")
        if (
            not isinstance(evidence, dict)
            or evidence.get("collateral_id") != collateral_id
            or evidence.get("county_fips") != county
            or evidence.get("units") != units
            or evidence.get("year") != year
            or evidence.get("rate_set_date") != rate_set_date.isoformat()
            or evidence.get("pricing_terms_id") != pricing_id
            or not ctx.matched_release()
            or evidence.get("bundle_id") != ctx.matched_release()
        ):
            raise MissingFact("credit_request", credit_request_id, "hpml_limit_evidence")
        try:
            applicable = Decimal(evidence["amount"])
        except (KeyError, TypeError, ValueError):
            raise MissingFact("credit_request", credit_request_id, "hpml_limit_evidence") from None
        if not applicable.is_finite() or applicable < limit or not evidence.get("source_sha256"):
            raise MissingFact("credit_request", credit_request_id, "hpml_limit_evidence")
        if binding == "matched":
            county_source = ctx.setting(
                "hpml.fhfa.county_limits",
                unit="none",
                selector="rate_set_date",
                value_type="object",
                as_of=rate_set_date,
            )
            if (
                county_source is None
                or county_source.bundle_id != ctx.matched_release()
                or not isinstance(county_source.value, dict)
                or county_source.value.get("format") != "xlsx"
                or county_source.value.get("area_keys") != "state FIPS and county FIPS"
                or county_source.value.get("unit_columns") != "one, two, three and four units"
                or county_source.value.get("sha256") != evidence["source_sha256"]
            ):
                raise MissingFact("setting", "hpml.fhfa.county_limits", "verified_dated_row")
        limit = applicable
    spreads = checked_spreads()
    if amount > limit:
        return (
            spreads["first_lien_above_limit"] if spreads is not None else ctx.param("hpml_spread_first_lien_jumbo")
        ), "first lien jumbo"
    return (
        spreads["first_lien_at_or_below_limit"]
        if spreads is not None
        else ctx.param("hpml_spread_first_lien_conforming")
    ), "first lien conforming"


def _loan_amount(ctx: RuleContext, credit_request_id: str) -> Decimal:
    """Return the first amount that has a fact: note, commitment, approved, requested (architecture 9)."""
    for field in PRINCIPAL_FIELDS:
        amount = ctx.fact(  # check_rule_reads: ignore (fixed fields)
            "credit_request", credit_request_id, field, default=None
        )
        if amount == UNKNOWN:
            raise MissingFact("credit_request", credit_request_id, field)
        if amount is not None:
            return amount
    raise MissingFact("credit_request", credit_request_id, "requested_amount")


def _short_bridge_loan(ctx: RuleContext, credit_request_id: str) -> bool:
    if not ctx.fact("credit_request", credit_request_id, "bridge_loan", default=False):
        return False
    return ctx.fact("credit_request", credit_request_id, "term_months") <= BRIDGE_LOAN_MAX_TERM_MONTHS


def _binding(ctx: RuleContext) -> str:
    # The standalone dictionary fixture has no binding, even when a test supplies APOR callbacks.
    if isinstance(ctx._source, DictSource) and not callable(getattr(ctx._source, "binding_status", None)):
        return "legacy"
    return ctx.binding_status()


def _escrow_exemption(ctx: RuleContext, credit_request_id: str, collateral_id: str) -> str:
    """Return the first escrow exemption of 12 CFR 1026.35(b)(2) that applies, or an empty text."""
    if ctx.fact("collateral", collateral_id, "cooperative_unit", default=False):
        return "cooperative_unit"
    if ctx.fact("credit_request", credit_request_id, "initial_construction_of_dwelling", default=False):
        return "initial_construction"
    if _short_bridge_loan(ctx, credit_request_id):
        return "bridge_loan_12_months"
    if ctx.fact("credit_request", credit_request_id, "reverse_mortgage", default=False):
        return "reverse_mortgage"
    if ctx.fact("credit_request", credit_request_id, "pace_financing", default=False):
        return "pace"
    binding = _binding(ctx)
    if binding == "review":
        raise MissingFact("parameter", "hpml_small_creditor_escrow_exempt", "verified_release")
    if binding == "matched":
        closing = ctx.fact("credit_request", credit_request_id, "expected_closing_date", default=None)
        if not isinstance(closing, date):
            raise MissingFact("credit_request", credit_request_id, "expected_closing_date")
        policy = ctx.setting(
            "lender.d09.default_exemption", unit="none", selector="event_date", value_type="text", as_of=closing
        )
        independent = ctx.setting(
            "lender.d09.independent_exception_support",
            unit="none",
            selector="event_date",
            value_type="text",
            as_of=closing,
        )
        if policy is not None or independent is not None:
            if (
                policy is None
                or independent is None
                or policy.value != "no default claim"
                or independent.value != "dated independently reviewed evidence for selected exception"
            ):
                raise MissingFact("parameter", "lender.d09", "policy_review")
            # A default denial does not assert that a documented exception exists.
            return ""
        historic = ctx.setting(
            "policy.native.hpml_small_creditor_escrow_exempt",
            unit="none",
            selector="consummation_date",
            value_type="boolean",
            as_of=closing,
        )
        if historic is None:
            raise MissingFact("parameter", "hpml_small_creditor_escrow_exempt", "dated_row")
        return "small_creditor" if historic.value is True else ""
    if ctx.param("hpml_small_creditor_escrow_exempt") == "Y":
        return "small_creditor"
    return ""


def _appraisal_exemption(ctx: RuleContext, credit_request_id: str, collateral_id: str, rate_set_date: date) -> str:
    """Return the first appraisal exemption of 12 CFR 1026.35(c)(2) that applies, or an empty text."""
    atr = ctx.raw_outcome("AR-22", credit_request_id)
    if atr.outcome == "qualified_mortgage" and atr.details.get("qm_status") == "qualified":
        return "qualified_mortgage"
    small_loan_error = None
    try:
        closing = ctx.fact("credit_request", credit_request_id, "expected_closing_date")
        if not isinstance(closing, date) or closing < rate_set_date:
            raise MissingFact("credit_request", credit_request_id, "expected_closing_date")
        if _binding(ctx) == "matched":
            selected = ctx.setting(
                "hpml.appraisal.small_loan_exemption",
                unit="USD",
                selector="consummation_date",
                value_type="decimal",
                as_of=closing,
            )
            if selected is None:
                raise MissingFact("parameter", "hpml.appraisal.small_loan_exemption", "dated_row")
            limit = selected.value
        else:
            limit = ctx.param(  # check_rule_reads: ignore (annual table)
                f"hpml_appraisal_exemption.{closing.year}.amount"
            )
        if _loan_amount(ctx, credit_request_id) <= limit:
            return "small_loan"
    except MissingFact as error:
        small_loan_error = error
        # With no usable date, a large loan can proceed only within the published
        # current and following-year horizon. G-05 rechecks any saved exemption.
        closing = ctx.fact("credit_request", credit_request_id, "expected_closing_date", default=None)
        if (not isinstance(closing, date) or closing < rate_set_date) and _binding(ctx) == "matched":
            as_of = max(rate_set_date, ctx.as_of)
            current = ctx.setting(
                "hpml.appraisal.small_loan_exemption",
                unit="USD",
                selector="consummation_date",
                value_type="decimal",
                as_of=as_of,
            )
            following = ctx.setting(
                "hpml.appraisal.small_loan_exemption",
                unit="USD",
                selector="consummation_date",
                value_type="decimal",
                as_of=date(as_of.year + 1, 1, 1),
            )
            if current is not None:
                ceiling = max(current.value, following.value if following is not None else current.value)
                if _loan_amount(ctx, credit_request_id) > ceiling:
                    small_loan_error = None
        if (not isinstance(closing, date) or closing < rate_set_date) and _binding(ctx) != "matched":
            try:
                year = max(rate_set_date.year, ctx.as_of.year)
                current = ctx.param(  # check_rule_reads: ignore (annual table)
                    f"hpml_appraisal_exemption.{year}.amount"
                )
                try:
                    following = ctx.param(  # check_rule_reads: ignore (annual table)
                        f"hpml_appraisal_exemption.{year + 1}.amount"
                    )
                except MissingFact:
                    following = current
                if _loan_amount(ctx, credit_request_id) > max(current, following):
                    small_loan_error = None
            except MissingFact:
                pass
    if ctx.fact("credit_request", credit_request_id, "initial_construction_of_dwelling", default=False):
        return "initial_construction"
    if _short_bridge_loan(ctx, credit_request_id):
        return "bridge_loan_12_months"
    if ctx.fact("credit_request", credit_request_id, "reverse_mortgage", default=False):
        return "reverse_mortgage"
    if ctx.fact("credit_request", credit_request_id, "streamlined_refinance", default=False):
        raise MissingFact("credit_request", credit_request_id, "hpml_streamlined_refinance_evidence")
    if small_loan_error is not None:
        raise small_loan_error
    return ""


def _is_dwelling_purchase(ctx: RuleContext, credit_request_id: str) -> bool:
    allocation_ids = ctx.children("credit_request", credit_request_id, "purpose_allocation")
    if not allocation_ids:
        raise MissingFact("credit_request", credit_request_id, "child:purpose_allocation")
    for allocation_id in allocation_ids:
        if ctx.fact("purpose_allocation", allocation_id, "use_of_proceeds") == "purchase_dwelling":
            return True
    return False


class InvalidResaleChronology(Exception):
    """The seller acquisition date cannot follow the consumer's agreement date."""


def _resale_appraisal(ctx: RuleContext, request_id: str, collateral_id: str) -> tuple[bool, str]:
    """Apply the resale test of 12 CFR 1026.35(c)(4)(i) and state what decided it."""
    evidence = ctx.fact("credit_request", request_id, "hpml_prior_sale_evidence", default=None)
    if (
        isinstance(evidence, dict)
        and evidence.get("collateral_id") == collateral_id
        and evidence.get("conflicting_information") is True
    ):
        raise MissingFact("credit_request", request_id, "hpml_prior_sale_evidence")
    acquired_on = ctx.fact("collateral", collateral_id, "seller_acquisition_date")
    contract_on = ctx.fact("collateral", collateral_id, "contract_date")
    days_held = (contract_on - acquired_on).days
    if days_held < 0:
        raise InvalidResaleChronology
    if _binding(ctx) == "matched":
        selected = ctx.setting(
            "hpml.resale_appraisal_conditions", unit="none", selector="event_date", value_type="table"
        )
        if selected is None or len(selected.value) != 2:
            raise MissingFact("parameter", "hpml.resale_appraisal_conditions", "dated_row")
        try:
            rows = selected.value
            bounds = [(int(r["days_min"]), int(r["days_max"])) for r in rows]
            if (
                bounds[0][0] != 0
                or bounds[0][1] < 0
                or bounds[1][0] != bounds[0][1] + 1
                or bounds[1][1] < bounds[1][0]
                or any(r["increase_operator"] != "gt" for r in rows)
            ):
                raise ValueError
            first_days, second_days = (end for _, end in bounds)
            first_pct, second_pct = (Decimal(r["increase_percent"]) for r in rows)
            if any(not p.is_finite() or p < 0 for p in (first_pct, second_pct)):
                raise ValueError
        except (KeyError, TypeError, ValueError, InvalidOperation):
            raise MissingFact("parameter", "hpml.resale_appraisal_conditions", "invalid_row") from None
    else:
        first_days, second_days = ctx.param("hpml_second_appraisal_days_1"), ctx.param("hpml_second_appraisal_days_2")
        first_pct, second_pct = ctx.param("hpml_second_appraisal_pct_1"), ctx.param("hpml_second_appraisal_pct_2")
    if days_held <= first_days:
        increase_pct = first_pct
    elif days_held <= second_days:
        increase_pct = second_pct
    else:
        _require_prior_sale_review(ctx, request_id, collateral_id, ("seller_acquisition_date", "contract_date"))
        return False, "The seller acquired the dwelling outside the resale window."
    acquisition_price = ctx.fact("collateral", collateral_id, "seller_acquisition_price")
    contract_price = ctx.fact("collateral", collateral_id, "contract_price")
    # The parameters are percents. The regulation requires an increase of more than the percent.
    factor = Decimal(1) + Decimal(increase_pct) / Decimal(100)
    required = contract_price > acquisition_price * factor
    if required:
        return True, "The recorded price increase exceeds the threshold for this resale period."
    _require_prior_sale_review(
        ctx,
        request_id,
        collateral_id,
        ("seller_acquisition_date", "contract_date", "seller_acquisition_price", "contract_price"),
    )
    return False, "The recorded price increase does not exceed the threshold for this resale period."


def _require_prior_sale_review(ctx: RuleContext, request_id: str, collateral_id: str, fields: tuple[str, ...]) -> None:
    evidence = ctx.fact("credit_request", request_id, "hpml_prior_sale_evidence", default=None)
    if (
        not isinstance(evidence, dict)
        or evidence.get("request_id") != request_id
        or evidence.get("collateral_id") != collateral_id
        or evidence.get("written_sources_reviewed") is not True
        or evidence.get("conflicting_information") is not False
        or ("seller_acquisition_price" in fields and evidence.get("sale_price_is_actual") is not True)
        or not ctx.documented_request_fact(request_id, "hpml_prior_sale_evidence", evidence)
        or not isinstance(evidence.get("fact_versions"), dict)
        or any(
            evidence["fact_versions"].get(field) != ctx.facts_read.get(f"collateral:{collateral_id}:{field}")
            for field in fields
        )
    ):
        raise MissingFact("credit_request", request_id, "hpml_prior_sale_evidence")
    pricing_versions = evidence.get("pricing_versions")
    pricing_ids = ctx.children("credit_request", request_id, "pricing_terms")
    if not isinstance(pricing_versions, dict) or set(pricing_versions) != set(pricing_ids):
        raise MissingFact("credit_request", request_id, "hpml_prior_sale_evidence")
    for pricing_id in pricing_ids:
        for field in ("rate_set_date", "rate_spread", "note_rate", "rate_type", "apr"):
            ctx.fact("pricing_terms", pricing_id, field, default=None)  # check_rule_reads: ignore (fixed fields)
            if pricing_versions[pricing_id].get(field) != ctx.facts_read.get(f"pricing_terms:{pricing_id}:{field}"):
                raise MissingFact("credit_request", request_id, "hpml_prior_sale_evidence")
    document_versions = evidence.get("document_versions")
    documents = (evidence.get("document_id"), evidence.get("contract_document_id"))
    if not isinstance(document_versions, dict) or any(not isinstance(doc, str) or not doc for doc in documents):
        raise MissingFact("credit_request", request_id, "hpml_prior_sale_evidence")
    for doc in documents:
        recorded = document_versions.get(doc)
        if not isinstance(recorded, dict):
            raise MissingFact("credit_request", request_id, "hpml_prior_sale_evidence")
        values = {
            "document_type": ctx.fact("document", doc, "document_type", default=None),
            "received_or_generated_at": ctx.fact("document", doc, "received_or_generated_at", default=None),
            "expires_at": ctx.fact("document", doc, "expires_at", default=None),
            "verification_status": ctx.fact("document", doc, "verification_status", default=None),
            "hash": ctx.fact("document", doc, "hash", default=None),
        }
        for field, value in values.items():
            if recorded.get(field) != ctx.facts_read.get(f"document:{doc}:{field}"):
                raise MissingFact("credit_request", request_id, "hpml_prior_sale_evidence")
            if field == "expires_at" and value is not None and value < ctx.as_of:
                raise MissingFact("credit_request", request_id, "hpml_prior_sale_evidence")


def _requirement_text(required: bool | None, exemption: str) -> str:
    if required is None:
        return "pending"
    if required:
        return "required"
    return f"not required ({exemption})" if exemption else "not required"


def _not_applicable(rationale: str) -> Result:
    return Result(NOT_APPLICABLE, details=_details(), rationale=rationale, cites=DEFINITION_CITES)


def _details(
    *,
    rate_spread: str = "",
    threshold: str = "",
    escrow_required: bool | None = False,
    escrow_exemption: str = "",
    appraisal_required: bool | None = False,
    appraisal_exemption: str = "",
    second_appraisal_required: bool | None = False,
    second_appraisal_status: str = "not_required",
    second_appraisal_reason: str = "",
    principal_dwelling_collateral_id: str = "",
    threshold_receipt: dict | None = None,
) -> dict[str, Any]:
    """Give every outcome the same keys, because gates, screens and reports read them."""
    return {
        "rate_spread": rate_spread,
        "threshold": threshold,
        "escrow_required": escrow_required,
        "escrow_exemption": escrow_exemption,
        "appraisal_required": appraisal_required,
        "appraisal_exemption": appraisal_exemption,
        "second_appraisal_required": second_appraisal_required,
        "second_appraisal_status": second_appraisal_status,
        "second_appraisal_reason": second_appraisal_reason,
        "principal_dwelling_collateral_id": principal_dwelling_collateral_id,
        **({"threshold_receipt": threshold_receipt} if threshold_receipt is not None else {}),
    }
