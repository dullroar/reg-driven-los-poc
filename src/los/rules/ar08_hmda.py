"""AR-08 HMDA reportability (specification Part II, section 5; open item OI-01).

The rule tests these conditions in this order:

| Condition                                                    | Outcome                                     |
| The institution is not a reporter for the credit form        | institution_not_a_reporter                  |
| It is not known if the institution is a reporter             | indeterminate                               |
| No linked collateral is a dwelling under Regulation C        | excluded: not_dwelling_secured              |
| The loan is temporary financing                              | excluded: temporary_financing               |
| The loan amount is under the HMDA minimum amount             | excluded: under_minimum_amount              |
| A securing dwelling is on primarily agricultural property    | excluded: agricultural_property             |
| AR-01 is `agricultural`                                      | excluded: agricultural_purpose              |
| AR-01 is `business_commercial` and the HMDA purpose is not   | excluded: business_purpose_not_home_related |
|   home purchase, home improvement or refinancing             |                                             |
| The institution acts in a fiduciary capacity                 | excluded: fiduciary_capacity                |
| Otherwise                                                    | reportable                                  |

A reportable loan sets `collect_demographics`, which drives the monitoring information of section 3.8.

Subject: a credit request. Reads: `credit_form` of the credit request; the parameter
`hmda_reporter_closed_end` or `hmda_reporter_open_end`; the AR-02 result (`dwelling_reg_c`) of each linked
collateral; `temporary_financing`; the loan amount (`note_amount`, `commitment_amount`, `approved_amount`,
`requested_amount`); the parameter `hmda_minimum_amount`; the AR-01 outcome; `use_of_proceeds` and `amount` of
each `purpose_allocation` row; `fiduciary_capacity`; the recorded HMDA primary agricultural use of each property.
"""

from decimal import Decimal
from typing import Any

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.spec import implements

REPORTABLE = "reportable"
EXCLUDED = "excluded"
NOT_A_REPORTER = "institution_not_a_reporter"
OUTCOMES = (REPORTABLE, EXCLUDED, NOT_A_REPORTER, INDETERMINATE)

# The values of details["exclusion_reason"].
NOT_DWELLING_SECURED = "not_dwelling_secured"
TEMPORARY_FINANCING = "temporary_financing"
UNDER_MINIMUM_AMOUNT = "under_minimum_amount"
AGRICULTURAL_PURPOSE = "agricultural_purpose"
AGRICULTURAL_PROPERTY = "agricultural_property"
BUSINESS_PURPOSE_NOT_HOME_RELATED = "business_purpose_not_home_related"
FIDUCIARY_CAPACITY = "fiduciary_capacity"

# The values of details["hmda_purpose"].
HOME_PURCHASE = "home_purchase"
HOME_IMPROVEMENT = "home_improvement"
REFINANCING = "refinancing"
OTHER = "other"
HOME_RELATED = (HOME_PURCHASE, HOME_IMPROVEMENT, REFINANCING)
# When two uses of proceeds have the same largest amount, a home-related purpose wins.
# That is the more restrictive reading: it keeps a business loan on the register.
PURPOSE_PREFERENCE = (HOME_PURCHASE, HOME_IMPROVEMENT, REFINANCING, OTHER)
USE_TO_PURPOSE = {
    "purchase_dwelling": HOME_PURCHASE,
    "construct_dwelling": HOME_PURCHASE,
    "improve_dwelling": HOME_IMPROVEMENT,
    "refinance_debt": REFINANCING,
}

CITES = (
    "12 CFR 1003.2(e)",
    "12 CFR 1003.2(g)",
    "12 CFR 1003.3(c)(1)",
    "12 CFR 1003.3(c)(2)",
    "12 CFR 1003.3(c)(3)",
    "12 CFR 1003.3(c)(7)",
    "12 CFR 1003.3(c)(9)",
    "12 CFR 1003.3(c)(10)",
)


@rule("AR-08", subject="credit_request", depends_on=("AR-01", "AR-02"), outcomes=OUTCOMES, version="2")
@implements("AR-08")
def hmda(ctx: RuleContext, credit_request_id: str) -> Result:
    # The institution test of 12 CFR 1003.2(g), with the volume thresholds of 1003.3(c)(11) and (12), is an
    # institution decision (OI-01). One parameter for each credit form carries it.
    credit_form = ctx.fact("credit_request", credit_request_id, "credit_form")
    reporter_parameter = "hmda_reporter_open_end" if credit_form == "open_end" else "hmda_reporter_closed_end"
    if ctx.binding_status() == "legacy":
        reporter = (
            ctx.param("hmda_reporter_open_end") if credit_form == "open_end" else ctx.param("hmda_reporter_closed_end")
        )
    else:
        key = f"policy.native.{reporter_parameter}"
        selected = ctx.setting(key, unit="none", selector="effective_date", value_type="boolean")
        if (
            ctx.binding_status() != "matched"
            or selected is None
            or selected.bundle_id != ctx.matched_release()
            or type(selected.value) is not bool
        ):
            return Result(
                INDETERMINATE,
                details=_details(),
                rationale="The dated HMDA reporter policy needs review.",
                cites=CITES,
                missing_facts=(f"setting:{key}:verified_dated_row",),
            )
        reporter = "Y" if selected.value else "N"
    if reporter == "N":
        return Result(
            NOT_A_REPORTER,
            details=_details(),
            rationale=f"The institution is not a HMDA reporter for {credit_form} credit, so no register entry is made.",
            cites=CITES,
        )
    if reporter != "Y":
        return Result(
            INDETERMINATE,
            details=_details(),
            rationale=f"It is not known if the institution is a HMDA reporter for {credit_form} credit (OI-01).",
            cites=CITES,
            missing_facts=(f"parameter:{reporter_parameter}:value",),
        )

    primary_purpose = ctx.outcome("AR-01", credit_request_id).outcome
    business = primary_purpose == "business_commercial"
    # References that stop a `reportable` outcome. A later exclusion can still decide the question.
    undecided: list[str] = []

    # A lien on unimproved land is not a lien on a dwelling, so this test also carries 1003.3(c)(2).
    secured, unknown_collateral, agricultural, unknown_use = _secured_by_dwelling(ctx, credit_request_id)
    if not secured and not unknown_collateral:
        return _excluded(
            NOT_DWELLING_SECURED,
            "No collateral of the credit request is a dwelling under Regulation C, so HMDA does not apply.",
            business,
        )
    undecided.extend(unknown_collateral)
    undecided.extend(unknown_use)
    if agricultural:
        return _excluded(
            AGRICULTURAL_PROPERTY, "A securing dwelling is on property used primarily for agriculture.", business
        )

    if ctx.fact("credit_request", credit_request_id, "temporary_financing", default=False):
        return _excluded(TEMPORARY_FINANCING, "The loan is temporary financing, which Regulation C excludes.", business)

    try:
        amount = _loan_amount(ctx, credit_request_id)
    except MissingFact as exc:
        amount = None
        undecided.append(exc.reference)
    minimum = None
    if ctx.binding_status() == "legacy":
        minimum = ctx.param("hmda_minimum_amount")
    elif amount is not None:
        selected = ctx.setting("hmda.excluded.small_amount", unit="USD", selector="event_date", value_type="decimal")
        if (
            selected is None
            or ctx.binding_status() != "matched"
            or selected.bundle_id != ctx.matched_release()
            or not isinstance(selected.value, Decimal)
            or not selected.value.is_finite()
            or selected.value < 0
        ):
            undecided.append("setting:hmda.excluded.small_amount:verified_dated_row")
        else:
            minimum = selected.value
    if amount is not None and minimum is not None and amount < minimum:
        return _excluded(
            UNDER_MINIMUM_AMOUNT,
            f"The loan amount {amount} is under the HMDA minimum amount of {minimum}, so Regulation C excludes it.",
            business,
        )

    if primary_purpose == "agricultural":
        return _excluded(
            AGRICULTURAL_PURPOSE, "The primary purpose is agricultural, which Regulation C excludes.", business
        )
    purpose = ""
    if business:
        try:
            purpose = _hmda_purpose(ctx, credit_request_id)
        except MissingFact as exc:
            undecided.append(exc.reference)
        if purpose and purpose not in HOME_RELATED:
            return _excluded(
                BUSINESS_PURPOSE_NOT_HOME_RELATED,
                "The primary purpose is business or commercial, and the loan is not for home purchase, "
                "home improvement or refinancing.",
                business,
                purpose,
            )
    elif primary_purpose == INDETERMINATE:
        # An agricultural or business purpose can still exclude the loan, so it can not be reportable yet.
        undecided.append(f"determination:AR-01:{credit_request_id}")

    if ctx.fact("credit_request", credit_request_id, "fiduciary_capacity", default=False):
        return _excluded(
            FIDUCIARY_CAPACITY,
            "The institution acts in a fiduciary capacity, which Regulation C excludes.",
            business,
            purpose,
        )

    # The purchase-related exclusions of 1003.3(c)(4) to (6) and (8) apply only to loans that the institution
    # buys. This system originates loans, so these exclusions never apply here.

    if undecided:
        return Result(
            INDETERMINATE,
            details=_details(business=business, purpose=purpose),
            rationale="No exclusion applies so far, but a dwelling flag, property use, loan amount "
            "or primary purpose is not decided.",
            cites=CITES,
            missing_facts=tuple(undecided),
        )

    purpose = purpose or _hmda_purpose(ctx, credit_request_id)
    details = _details(collect=True, business=business, purpose=purpose)
    policy_missing = []
    if ctx.binding_status() == "matched":
        expected = {
            "lender.d13.draft_only": "draft and synthetic identifier",
            "lender.d13.no_partial_exemption": "no partial exemption claimed",
            "lender.d13.quarterly_annual_review": "compliance specialist each quarter and annual draft",
        }
        statuses = []
        for key, value in expected.items():
            adoption = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text")
            if adoption.status == "before_adoption" and adoption.bundle_id == ctx.matched_release():
                statuses.append("before_adoption")
            elif (
                adoption.status == "active"
                and adoption.bundle_id == ctx.matched_release()
                and adoption.selected is not None
                and adoption.selected.value == value
            ):
                statuses.append("active")
            else:
                statuses.append("review")
                policy_missing.append(f"setting:{key}:verified_dated_policy")
        if statuses != ["before_adoption"] * len(expected):
            details["d13_policy_status"] = "selected" if statuses == ["active"] * len(expected) else "review"
            details["reporting_boundary"] = "draft_only_synthetic_identifier"
            details["partial_exemption"] = "not_claimed"
            details["compliance_review"] = "quarterly_and_annual_required"
    return Result(
        REPORTABLE,
        details=details,
        missing_facts=tuple(policy_missing),
        rationale=f"The loan is secured by a dwelling and no exclusion applies, so it goes on the HMDA register "
        f"(purpose: {purpose}). Request the demographic information.",
        cites=CITES,
    )


def _secured_by_dwelling(ctx: RuleContext, credit_request_id: str) -> tuple[bool, list[str], bool, list[str]]:
    """Return known dwelling and agricultural status, and the decisive unresolved fact references."""
    uncertain_dwellings: list[tuple[str, str | None]] = []
    unknown_use: list[str] = []
    secured = False
    agricultural = False
    for link_id in ctx.children("credit_request", credit_request_id, "collateral_link"):
        collateral_id = ctx.parent("collateral_link", link_id, "collateral")
        flags = ctx.outcome("AR-02", collateral_id)
        value = None if flags.outcome == INDETERMINATE else flags.details.get("dwelling_reg_c")
        if value is True:
            secured = True
            use = ctx.fact("collateral", collateral_id, "hmda_primary_agricultural_use", default=None)
            if use == "Y":
                agricultural = True
            elif use != "N":
                unknown_use.append(f"collateral:{collateral_id}:hmda_primary_agricultural_use")
        elif value is not False:
            use = ctx.fact("collateral", collateral_id, "hmda_primary_agricultural_use", default=None)
            uncertain_dwellings.append((collateral_id, use))
    undecided = [
        f"determination:AR-02:{collateral_id}"
        for collateral_id, use in uncertain_dwellings
        if not secured or use != "N"
    ]
    return secured, undecided, agricultural, unknown_use


def _loan_amount(ctx: RuleContext, credit_request_id: str) -> Decimal:
    """Return the first amount that has a fact (architecture section 9)."""
    for found in (
        ctx.fact("credit_request", credit_request_id, "note_amount", default=None),
        ctx.fact("credit_request", credit_request_id, "commitment_amount", default=None),
        ctx.fact("credit_request", credit_request_id, "approved_amount", default=None),
    ):
        if found is not None:
            return found
    return ctx.fact("credit_request", credit_request_id, "requested_amount")


def _hmda_purpose(ctx: RuleContext, credit_request_id: str) -> str:
    """Return the HMDA purpose of the use of proceeds with the largest total amount."""
    totals: dict[str, Decimal] = {}
    for allocation_id in ctx.children("credit_request", credit_request_id, "purpose_allocation"):
        use = ctx.fact("purpose_allocation", allocation_id, "use_of_proceeds")
        amount = ctx.fact("purpose_allocation", allocation_id, "amount")
        totals[use] = totals.get(use, Decimal(0)) + amount
    if not totals:
        # Without a use of proceeds the register purpose is not known. Do not guess "other".
        raise MissingFact("credit_request", credit_request_id, "purpose_allocation")
    largest = max(totals.values())
    candidates = {USE_TO_PURPOSE.get(use, OTHER) for use, amount in totals.items() if amount == largest}
    return min(candidates, key=PURPOSE_PREFERENCE.index)


def _excluded(reason: str, rationale: str, business: bool, purpose: str = "") -> Result:
    return Result(
        EXCLUDED,
        details=_details(reason=reason, business=business, purpose=purpose),
        rationale=rationale,
        cites=CITES,
    )


def _details(*, reason: str = "", collect: bool = False, business: bool = False, purpose: str = "") -> dict[str, Any]:
    return {
        "exclusion_reason": reason,
        "collect_demographics": collect,
        "hmda_business_purpose_flag": business,
        "hmda_purpose": purpose,
    }
