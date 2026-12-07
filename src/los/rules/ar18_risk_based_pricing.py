"""AR-18 Risk-based pricing notice (specification Part II, section 5; requirements 076, 174, 175).

| Condition                                                            | Outcome                                     |
| AR-01 is `agricultural` or `business_commercial`                     | not_applicable                              |
| AR-01 is not decided                                                 | indeterminate                               |
| No consumer report of a borrower is used in pricing                  | not_applicable                              |
| The credit is secured by residential real property with 1 to 4 units | score_disclosure_exception, 12 CFR 1022.74(d) |
| The terms are materially less favorable                              | notice_required, 12 CFR 1022.72(a)          |
| The terms are not materially less favorable                          | not_applicable                              |

When the current pricing terms name the credit report that the pricing used (`used_credit_report_id`), and it
is a report of a borrower, the rule reads only that report. If not, it reads the `used_in_pricing` flag of each
report of each borrower.

Subject: a credit request. Reads: the AR-01 outcome of the credit request; `role` of each application party;
`used_in_pricing` of each credit report of each borrower; `collateral_type`, `residential_units` and
`attached_to_real_property` of each linked collateral; `rate_set_date` (only when there are several rows) and
`materially_less_favorable_terms` of the current pricing terms.

The notice must come before consummation and not before the approval is communicated (DL-30,
12 CFR 1022.73(c)(1)). The deadline engine owns that timing. This rule only says which disclosure is due.

The proof of concept uses the credit score disclosure exception whenever it is available, as most mortgage
lenders do. The specification marks the exception [U] (issue b18-ar18-risk-based-pricing-score-exception).
"""

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.spec import implements

NOTICE_REQUIRED = "notice_required"
SCORE_DISCLOSURE_EXCEPTION = "score_disclosure_exception"
NOT_APPLICABLE = "not_applicable"
OUTCOMES = (NOTICE_REQUIRED, SCORE_DISCLOSURE_EXCEPTION, NOT_APPLICABLE, INDETERMINATE)

REASON_BUSINESS = "business_or_agricultural_credit"
REASON_NO_REPORT = "no_consumer_report_used_in_pricing"
REASON_TERMS = "terms_not_materially_less_favorable"

BORROWER_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}

# Collateral types that can be residential real property. Other types (equipment, livestock, land with no
# dwelling) can never give the exception, so the rule does not read their unit count.
RESIDENTIAL_REAL_PROPERTY_TYPES = {"dwelling_1_4", "farm_real_estate", "manufactured_home", "multifamily"}

# "One to four units" is part of the definition in 12 CFR 1022.74(d), not an adjustable threshold.
# So it is a constant and not a parameter.
MIN_UNITS = 1
MAX_UNITS = 4

CITES = ("12 CFR 1022.72(a)", "12 CFR 1022.73(c)(1)", "12 CFR 1022.74(d)")


@rule("AR-18", subject="credit_request", depends_on=("AR-01",), outcomes=OUTCOMES, version="2")
@implements("AR-18", "076", "174", "175")
def risk_based_pricing(ctx: RuleContext, credit_request_id: str) -> Result:
    primary_purpose = ctx.outcome("AR-01", credit_request_id)
    if primary_purpose.outcome in ("agricultural", "business_commercial"):
        return Result(
            NOT_APPLICABLE,
            details=_details(REASON_BUSINESS, []),
            rationale=f"The primary purpose is {primary_purpose.outcome}, so the pricing notice rule does not apply.",
            cites=CITES,
        )
    if primary_purpose.outcome != "consumer":
        return Result(
            INDETERMINATE,
            details=_details("", []),
            rationale="The primary purpose (AR-01) is not decided, so the rule cannot say if a notice is due.",
            cites=CITES,
            missing_facts=(f"determination:AR-01:{credit_request_id}",),
        )

    report_ids = _reports_used_in_pricing(ctx, credit_request_id)
    if not report_ids:
        return Result(
            NOT_APPLICABLE,
            details=_details(REASON_NO_REPORT, []),
            rationale="No consumer report of a borrower was used to set the terms, so no notice is due.",
            cites=CITES,
        )

    if _secured_by_one_to_four_unit_residential_real_property(ctx, credit_request_id):
        return Result(
            SCORE_DISCLOSURE_EXCEPTION,
            details=_details("", report_ids),
            rationale=(
                "The credit is secured by residential real property with 1 to 4 units. "
                "Give each applicant the credit score disclosure instead of the risk-based pricing notice."
            ),
            cites=CITES,
        )

    terms_id = _current_pricing_terms(ctx, credit_request_id)
    less_favorable = ctx.fact("pricing_terms", terms_id, "materially_less_favorable_terms")
    if less_favorable == "N":
        return Result(
            NOT_APPLICABLE,
            details=_details(REASON_TERMS, report_ids),
            rationale="A consumer report was used in pricing, but the terms are not materially less favorable.",
            cites=CITES,
        )
    if less_favorable != "Y":
        return Result(
            INDETERMINATE,
            details=_details("", report_ids),
            rationale="The facts do not say if the terms are materially less favorable, so a notice may be due.",
            cites=CITES,
            missing_facts=(f"pricing_terms:{terms_id}:materially_less_favorable_terms",),
        )
    return Result(
        NOTICE_REQUIRED,
        details=_details("", report_ids),
        rationale=(
            "A consumer report was used in pricing and the terms are materially less favorable. "
            "Give the risk-based pricing notice before consummation."
        ),
        cites=CITES,
    )


def _details(reason: str, report_ids: list[str]) -> dict[str, object]:
    return {"reason": reason, "credit_report_ids": sorted(report_ids)}


def _reports_used_in_pricing(ctx: RuleContext, credit_request_id: str) -> list[str]:
    """Return the IDs of the credit reports of the borrowers that were used in pricing, sorted."""
    application_id = ctx.parent("credit_request", credit_request_id, "application")
    party_ids: set[str] = set()
    for link_id in ctx.children("application", application_id, "application_party"):
        if ctx.fact("application_party", link_id, "role") in BORROWER_ROLES:
            party_ids.add(ctx.parent("application_party", link_id, "party"))
    named = _report_named_by_terms(ctx, credit_request_id)
    if named and any(named in ctx.children("party", party_id, "credit_report") for party_id in party_ids):
        return [named]
    used: set[str] = set()
    for party_id in sorted(party_ids):
        for report_id in ctx.children("party", party_id, "credit_report"):
            if ctx.fact("credit_report", report_id, "used_in_pricing"):
                used.add(report_id)
    return sorted(used)


def _report_named_by_terms(ctx: RuleContext, credit_request_id: str) -> str | None:
    """Return the credit report that the current pricing terms name, or None."""
    terms_ids = ctx.children("credit_request", credit_request_id, "pricing_terms")
    named = {item: ctx.fact("pricing_terms", item, "used_credit_report_id", default=None) for item in terms_ids}
    if not any(named.values()):
        return None
    return named[_current_pricing_terms(ctx, credit_request_id)]


def _secured_by_one_to_four_unit_residential_real_property(ctx: RuleContext, credit_request_id: str) -> bool:
    """Say if a linked collateral is residential real property with 1 to 4 units.

    The exception is a relief for the institution. So the rule uses it only when the facts prove it:
    an `Unknown` attachment to real property gives `indeterminate`, not the exception.
    """
    for link_id in ctx.children("credit_request", credit_request_id, "collateral_link"):
        collateral_id = ctx.parent("collateral_link", link_id, "collateral")
        if ctx.fact("collateral", collateral_id, "collateral_type") not in RESIDENTIAL_REAL_PROPERTY_TYPES:
            continue
        units = ctx.fact("collateral", collateral_id, "residential_units")
        if not MIN_UNITS <= units <= MAX_UNITS:
            continue
        if ctx.fact("collateral", collateral_id, "attached_to_real_property") == "Y":
            return True
    return False


def _current_pricing_terms(ctx: RuleContext, credit_request_id: str) -> str:
    """Return the pricing terms row with the latest `rate_set_date`. The terms of the last rate set count."""
    terms_ids = ctx.children("credit_request", credit_request_id, "pricing_terms")
    if not terms_ids:
        raise MissingFact("credit_request", credit_request_id, "child:pricing_terms")
    if len(terms_ids) == 1:
        return terms_ids[0]
    latest_id = terms_ids[0]
    latest_date = ctx.fact("pricing_terms", latest_id, "rate_set_date")
    for terms_id in terms_ids[1:]:
        rate_set_date = ctx.fact("pricing_terms", terms_id, "rate_set_date")
        # A tie goes to the later row in the stable order of the children.
        if rate_set_date >= latest_date:
            latest_id, latest_date = terms_id, rate_set_date
    return latest_id
