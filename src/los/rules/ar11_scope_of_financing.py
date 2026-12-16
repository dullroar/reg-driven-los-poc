"""AR-11 Scope of financing and credit posture (specification Part II, section 5; 12 CFR 613.3005).

| Condition                                                                 | Outcome                        |
| AR-10 is not decided                                                      | indeterminate                  |
| AR-10 is ineligible, processing_marketing, farm_related_service or        | not_applicable                 |
|   similar_entity_participation                                            |                                |
| AR-10 is rural_home; rural home loans with this loan are over the cap     | portfolio_cap_exceeded         |
| AR-10 is rural_home; within the cap (exactly at the cap is within)        | not_applicable                 |
| AR-10 is farmer_rancher_aquatic; speculation is a primary factor (N)      | prohibited_speculation         |
| AR-10 is farmer_rancher_aquatic; otherwise                                | the farming posture            |

Permitted purposes by posture (12 CFR 613.3005):

- full_time: all creditworthy needs;
- part_time: agricultural, mortgage and family needs (a business purpose is outside the scope);
- essentially_other_than_farming: agricultural needs only.

Subject: an application. Reads: the AR-10 result of the application and its `party_id`; the attribute
`speculation_attestation` of the application; `farming_posture` of the principal applicant; `purpose_class`
and `use_of_proceeds` of each purpose allocation; `amount` and `agricultural` of the income lines of the newest
financial statement of the party; for a rural home, the loan amount of each credit request and the parameters
`rural_home_portfolio_cap_pct`, `outstanding_loans_prior_fye` and `rural_home_loans_outstanding`.
"""

from datetime import date
from decimal import Decimal

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.spec import implements

FULL_TIME = "full_time"
PART_TIME = "part_time"
ESSENTIALLY_OTHER_THAN_FARMING = "essentially_other_than_farming"
NOT_APPLICABLE = "not_applicable"
PROHIBITED_SPECULATION = "prohibited_speculation"
PORTFOLIO_CAP_EXCEEDED = "portfolio_cap_exceeded"
OUTCOMES = (
    FULL_TIME,
    PART_TIME,
    ESSENTIALLY_OTHER_THAN_FARMING,
    NOT_APPLICABLE,
    PROHIBITED_SPECULATION,
    PORTFOLIO_CAP_EXCEEDED,
    INDETERMINATE,
)

# The order follows the text of the specification, so that a screen shows the purposes in that order.
PERMITTED_PURPOSES = {
    FULL_TIME: ("all_creditworthy_needs",),
    PART_TIME: ("agricultural", "mortgage", "family"),
    ESSENTIALLY_OTHER_THAN_FARMING: ("agricultural",),
}
POSTURE_LABELS = {
    FULL_TIME: "a full-time farmer",
    PART_TIME: "a part-time farmer",
    ESSENTIALLY_OTHER_THAN_FARMING: "an applicant whose business is essentially other than farming",
}
# Section 613.3005 governs farmers only. These eligibility classes have their own scope rules.
OTHER_CLASSES = {"ineligible", "processing_marketing", "farm_related_service", "similar_entity_participation"}

FARMER_CITE = "12 CFR 613.3005"
RURAL_HOME_CITE = "12 CFR 613.3030(d)(2)"
PROCESSING_MARKETING_CITE = "12 CFR 613.3010(b)"
HUNDRED = Decimal("100")
FOUR_PLACES = Decimal("0.0001")


@rule("AR-11", subject="application", depends_on=("AR-10",), version="2", outcomes=OUTCOMES)
@implements("AR-11", "085", "086", "087")
def scope_of_financing(ctx: RuleContext, application_id: str) -> Result:
    if ctx.binding_status() == "review":
        raise MissingFact("setting", "binding", "matched_release")
    eligibility = ctx.outcome("AR-10", application_id)
    if eligibility.outcome == INDETERMINATE:
        if ctx.binding_status() == "matched":
            return _d15_request_screen(ctx, application_id)
        return Result(
            INDETERMINATE,
            details=_details(),
            rationale="The eligibility class (AR-10) is not decided, so the scope of financing is not known.",
            missing_facts=(f"determination:AR-10:{application_id}",),
        )

    if eligibility.outcome in OTHER_CLASSES:
        # The district limit for processing and marketing loans to borrowers that supply less than 20 percent
        # of the throughput (12 CFR 613.3010(b)) is tracked by the funding bank. The proof of concept does not
        # check it. See issue b11-ar11-scope-of-financing-posture-test.
        return Result(
            NOT_APPLICABLE,
            details=_details(),
            rationale=f"The eligibility class is {eligibility.outcome}, so the farmer scope rules do not apply.",
            cites=(FARMER_CITE, PROCESSING_MARKETING_CITE),
        )

    if eligibility.outcome == "rural_home":
        return _rural_home_cap(ctx, application_id)

    if eligibility.outcome != "farmer_rancher_aquatic":
        # An outcome that this rule does not know can not be classified. The more restrictive reading is to
        # stop and ask.
        return Result(
            INDETERMINATE,
            details=_details(),
            rationale=f"The eligibility class {eligibility.outcome} is not known to this rule.",
            missing_facts=(f"determination:AR-10:{application_id}",),
        )

    binding = ctx.binding_status()
    if binding == "review":
        raise MissingFact("setting", "binding", "matched_release")

    # An absent or Unknown attestation raises MissingFact: no credit until the underwriter attests.
    if ctx.fact("application", application_id, "speculation_attestation") == "N":
        return Result(
            PROHIBITED_SPECULATION,
            details=_details(),
            rationale="Investment in agricultural assets for speculative appreciation is a primary factor, "
            "so no credit may be extended.",
            cites=(FARMER_CITE,),
        )

    party_id = eligibility.details.get("party_id") or _principal_applicant(ctx, application_id)
    posture = ctx.fact("party", party_id, "farming_posture")
    if posture not in PERMITTED_PURPOSES:
        raise MissingFact("party", party_id, "farming_posture")

    outside = _allocations_outside_scope(ctx, application_id, posture)
    # Issue b11-ar11-scope-of-financing-posture-test: the specification gives no numeric test for the three
    # postures. The posture is the recorded classification of the underwriter; the share is for the file only.
    share = _agricultural_income_share(ctx, party_id)

    permitted = PERMITTED_PURPOSES[posture]
    rationale = (
        f"The principal applicant is {POSTURE_LABELS[posture]}, so the permitted purposes are: "
        + ", ".join(permitted)
        + "."
    )
    if outside:
        rationale += " Allocations outside the scope: " + ", ".join(f"{pid} ({use})" for pid, use in outside) + "."
    details = _details(permitted, [pid for pid, _ in outside], share)
    if binding == "matched":
        try:
            screen = _d15_request_screen(ctx, application_id)
            details["d15_review"] = {**screen.details, "missing_facts": list(screen.missing_facts)}
        except MissingFact as error:
            details["d15_review"] = {"status": "review_required", "missing_facts": [error.reference]}
    return Result(
        posture,
        details=details,
        rationale=rationale,
        cites=(FARMER_CITE,),
    )


def _details(
    permitted: tuple[str, ...] = (), outside: list[str] | None = None, share: str = "", cap_used: str = ""
) -> dict[str, object]:
    return {
        "permitted_purposes": list(permitted),
        "purpose_allocation_ids_outside_scope": sorted(outside or []),
        "agricultural_income_share": share,
        "rural_home_cap_used_pct": cap_used,
    }


def _rural_home_cap(ctx: RuleContext, application_id: str) -> Result:
    """Check the 15 percent portfolio cap of rural home loans (12 CFR 613.3030(d)(2))."""
    if ctx.binding_status() == "matched":
        key = "elig.rural_home.direct_lender_portfolio_cap"
        row = ctx.setting(key, unit="percent", selector="event_date", value_type="decimal")
        if row is None:
            raise MissingFact("setting", key, "verified_dated_row")
        cap_pct = row.value
        native = {}
        for name in ("rural_home_loans_outstanding", "outstanding_loans_prior_fye"):
            key = f"policy.native.{name}"
            selected = ctx.setting(key, unit="USD", selector="effective_date", value_type="decimal")
            if selected is None:
                raise MissingFact("setting", key, "verified_dated_row")
            native[name] = selected.value
        rural_review = "review_required"
    else:
        rural_review = None
    new_amount = Decimal(0)
    for credit_request_id in ctx.children("application", application_id, "credit_request"):
        new_amount += _loan_amount(ctx, credit_request_id)
    # `rural_home_loans_outstanding` stands in for a portfolio query.
    if rural_review:
        existing = native["rural_home_loans_outstanding"]
        base = native["outstanding_loans_prior_fye"]
    else:
        existing = ctx.param("rural_home_loans_outstanding")
        base = ctx.param("outstanding_loans_prior_fye")
        cap_pct = ctx.param("rural_home_portfolio_cap_pct")
    if base <= 0:
        raise MissingFact("parameter", "outstanding_loans_prior_fye", "value")

    total = existing + new_amount
    used_pct = (total * HUNDRED / base).quantize(FOUR_PLACES)
    details = _details(cap_used=str(used_pct))
    if rural_review:
        details["dated_rural_portfolio_reconciliation"] = rural_review
    # Compare by multiplication so that a division does not round the boundary.
    if total * HUNDRED > cap_pct * base:
        return Result(
            PORTFOLIO_CAP_EXCEEDED,
            details=details,
            rationale=f"With this loan, rural home loans are {used_pct} percent of the loans outstanding at the "
            f"prior fiscal year end. The cap is {cap_pct} percent.",
            cites=(RURAL_HOME_CITE,),
        )
    return Result(
        NOT_APPLICABLE,
        details=details,
        rationale=f"With this loan, rural home loans are {used_pct} percent of the loans outstanding at the "
        f"prior fiscal year end, within the cap of {cap_pct} percent.",
        cites=(RURAL_HOME_CITE,),
    )


def _loan_amount(ctx: RuleContext, credit_request_id: str) -> Decimal:
    """The first of note, commitment, approved and requested amount that has a fact (architecture section 9)."""
    amount = ctx.fact("credit_request", credit_request_id, "note_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "commitment_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "approved_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "requested_amount")
    return amount


def _principal_applicant(ctx: RuleContext, application_id: str) -> str:
    """Find the principal applicant when AR-10 did not name one (architecture section 9)."""
    recipient = ctx.fact("application", application_id, "notice_recipient_party_id", default=None)
    if recipient:
        return recipient
    for link_id in sorted(ctx.children("application", application_id, "application_party")):
        if ctx.fact("application_party", link_id, "role") in ("applicant", "borrower"):
            return ctx.parent("application_party", link_id, "party")
    raise MissingFact("application", application_id, "notice_recipient_party_id")


def _allocations_outside_scope(ctx: RuleContext, application_id: str, posture: str) -> list[tuple[str, str]]:
    """Return (allocation ID, use of proceeds) for each allocation that the posture does not permit."""
    outside = []
    for credit_request_id in ctx.children("application", application_id, "credit_request"):
        for allocation_id in ctx.children("credit_request", credit_request_id, "purpose_allocation"):
            use = ctx.fact("purpose_allocation", allocation_id, "use_of_proceeds", default=None)
            if use == "processing_marketing":
                produces = ctx.fact("purpose_allocation", allocation_id, "borrower_regularly_produces_throughput")
                if produces != "Y":
                    outside.append((allocation_id, use))
                    continue
            if posture == FULL_TIME:
                continue
            purpose_class = ctx.fact("purpose_allocation", allocation_id, "purpose_class")
            if posture == PART_TIME:
                # Personal, family and household uses are the mortgage and family needs of a part-time farmer.
                is_outside = purpose_class == "business_commercial"
            else:
                is_outside = purpose_class != "agricultural"
            if is_outside:
                use = ctx.fact("purpose_allocation", allocation_id, "use_of_proceeds", default=None)
                outside.append((allocation_id, use or "use not recorded"))
    return sorted(outside)


def _agricultural_income_share(ctx: RuleContext, party_id: str) -> str:
    """Agricultural income over all income of the newest statement, as text, or empty when not known."""
    newest_id = None
    newest_key: tuple[date, str] | None = None
    for statement_id in ctx.children("party", party_id, "financial_statement"):
        period_end = ctx.fact("financial_statement", statement_id, "period_end", default=None)
        # A statement with no period end counts as the oldest, so that a dated statement wins.
        key = (period_end or date.min, statement_id)
        if newest_key is None or key > newest_key:
            newest_id, newest_key = statement_id, key
    if newest_id is None:
        return ""

    agricultural = Decimal(0)
    total = Decimal(0)
    for line_id in ctx.children("financial_statement", newest_id, "income_line"):
        amount = ctx.fact("income_line", line_id, "amount", default=None)
        is_agricultural = ctx.fact("income_line", line_id, "agricultural", default=None)
        # The share is information only. A partial share would mislead, so give none.
        if amount is None or is_agricultural is None:
            return ""
        total += amount
        if is_agricultural:
            agricultural += amount
    if total <= 0:
        return ""
    return str((agricultural / total).quantize(FOUR_PLACES))


_D15_POLICIES = {
    "lender.d15.coverage_separation": "Do not reuse this screen for Regulation Z or HMDA coverage.",
    "lender.d15.measure_evidence": "Record amounts denominators date and independent judgment for both measures.",
    "lender.d15.other_needs_cap": "lesser of verified need and demonstrated repayment capacity",
    "lender.d15.repayment_source_verification": "Verify the repayment source for other needs separately.",
}


def _d15_policy_holds(ctx: RuleContext, application_id: str, other_needs: bool) -> list[str]:
    """Keep policy and external evidence review separate from the legal posture."""
    bundle = ctx.matched_release()
    missing = []
    pre_adoption = []
    for key, expected in _D15_POLICIES.items():
        adoption = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text")
        if adoption.status == "before_adoption" and bundle and adoption.bundle_id == bundle:
            pre_adoption.append(key)
            continue
        row = ctx.setting(key, unit="none", selector="event_date", value_type="text")
        if not (
            adoption.status == "active"
            and bundle
            and adoption.bundle_id == bundle
            and row is not None
            and row.bundle_id == bundle
            and row.value == expected
        ):
            missing.append(f"setting:{key}:verified_dated_row")
    if len(pre_adoption) == len(_D15_POLICIES):
        return []
    missing.extend(
        (
            f"application:{application_id}:d15_verified_aggregate_measure",
            f"application:{application_id}:d15_independent_measure_judgment",
        )
    )
    if other_needs:
        missing.extend(
            (
                f"application:{application_id}:d15_verified_other_needs_repayment_source",
                f"application:{application_id}:d15_verified_other_needs_cap",
            )
        )
    return missing


def _d15_request_screen(ctx: RuleContext, application_id: str) -> Result:
    """Report an internal proceeds screen without asserting the separate legal eligibility."""
    key = "lender.d15.request_proceeds_screen"
    row = ctx.setting(key, unit="none", selector="event_date", value_type="text")
    if row is None or row.value != "more than 50 percent agricultural request allocated proceeds":
        raise MissingFact("setting", key, "supported_dated_row")
    requests = ctx.children("application", application_id, "credit_request")
    if len(requests) != 1:
        raise MissingFact("application", application_id, "single_request_for_d15_screen")
    request = requests[0]
    allocations = ctx.children("credit_request", request, "purpose_allocation")
    if not allocations:
        raise MissingFact("credit_request", request, "purpose_allocation")
    total, agricultural = Decimal(0), Decimal(0)
    for allocation in allocations:
        amount = ctx.fact("purpose_allocation", allocation, "amount")
        purpose = ctx.fact("purpose_allocation", allocation, "purpose_class")
        if (
            not isinstance(amount, Decimal)
            or amount < 0
            or purpose not in ("agricultural", "business_commercial", "personal_family_household")
        ):
            raise MissingFact("purpose_allocation", allocation, "documented_amount_and_class")
        total += amount
        if purpose == "agricultural":
            agricultural += amount
    requested = ctx.fact("credit_request", request, "requested_amount")
    if not isinstance(requested, Decimal) or total <= 0 or total != requested:
        raise MissingFact("credit_request", request, "reconciled_allocation_amount")
    evidence = {
        k: getattr(row, k)
        for k in ("bundle_id", "key", "row_id", "source", "as_of", "start", "end", "unit", "selector")
    }
    policy_holds = _d15_policy_holds(ctx, application_id, agricultural < total)
    return Result(
        INDETERMINATE,
        details={
            "d15_request_agricultural": str(agricultural),
            "d15_request_total": str(total),
            "d15_request_screen": "above_half" if agricultural * 2 > total else "review",
            "d15_aggregate_credit": "unavailable",
            "d15_second_approval": "review_required",
            "settings": [evidence],
        },
        rationale=(
            "This is an internal request-proceeds screen, not a legal eligibility determination. "
            "Aggregate credit evidence needs review."
        ),
        missing_facts=(
            f"application:{application_id}:documented_aggregate_credit",
            f"application:{application_id}:d15_independent_second_approval",
            *policy_holds,
        ),
    )
