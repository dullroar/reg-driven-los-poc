"""AR-07 Regulation B appraisal copies and monitoring information (specification Part II, section 5).

| Condition                                                                         | Result                          |
| A linked collateral has lien position 1 and is a Regulation B dwelling (AR-02)    | appraisal copies are required   |
| More than half of the proceeds buys or refinances a linked Regulation B dwelling  | monitoring information is       |
| that is the principal residence of the applicant                                  | required                        |
| One of the two holds                                                              | applies                         |
| Neither holds                                                                     | does_not_apply                  |

The purpose of the credit does not matter for appraisal copies (12 CFR 1002.14(a)(1)). Monitoring information
applies only to credit that is primarily to buy or refinance the principal residence that secures it
(12 CFR 1002.13(a)(1)). The rule lists AR-01 as a dependency for the engine order only. It does not read AR-01,
because the monitoring test looks at the use of proceeds and not at the purpose class.

Subject: a credit request. Reads: `lien_position` of each `collateral_link`; the AR-02 result of each linked
collateral that the rule needs (`details["dwelling_reg_b"]`); `occupancy` of a collateral; `use_of_proceeds`,
`amount` and `property_improved_or_acquired` of each `purpose_allocation` row.
"""

from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.rules.base import INDETERMINATE, Result, RuleContext, rule
from los.spec import implements

APPLIES = "applies"
DOES_NOT_APPLY = "does_not_apply"
OUTCOMES = (APPLIES, DOES_NOT_APPLY, INDETERMINATE)

PURCHASE_OR_REFINANCE = ("purchase_dwelling", "refinance_debt")
CITES = ("12 CFR 1002.14(a)(1)", "12 CFR 1002.13(a)(1)")


class _Undecided(Exception):
    """An input that is not a single fact (an earlier rule, a list of rows) is not known."""

    def __init__(self, reference: str, reason: str):
        super().__init__(reference)
        self.reference = reference
        self.reason = reason


@rule("AR-07", subject="credit_request", depends_on=("AR-01", "AR-02"), outcomes=OUTCOMES)
@implements("AR-07", "064", "065", "121")
def reg_b_appraisal_and_monitoring(ctx: RuleContext, credit_request_id: str) -> Result:
    result = _reg_b_appraisal_and_monitoring(ctx, credit_request_id)
    if ctx.binding_status() != "matched":
        return result
    expected = {
        "lender.d23.lawful_marital_basis": "document lawful basis before inquiry for individual unsecured credit",
        "lender.d23.marital_terms": "married unmarried separated",
        "lender.d23.no_narrative_answers": "true",
        "lender.d23.uncertain_inquiry_review": (
            "Escalate uncertain inquiries and disputed scope without inventing an answer."
        ),
        "lender.d23.voluntary_response": "true",
    }
    states = []
    missing = list(result.missing_facts)
    for key, value in expected.items():
        adoption = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text")
        if adoption.status == "before_adoption" and adoption.bundle_id == ctx.matched_release():
            states.append("before_adoption")
        elif (
            adoption.status == "active"
            and adoption.bundle_id == ctx.matched_release()
            and adoption.selected is not None
            and adoption.selected.value == value
        ):
            states.append("active")
        else:
            states.append("review")
            missing.append(f"setting:{key}:verified_dated_policy")
    if states == ["before_adoption"] * len(expected):
        return result
    details = dict(result.details)
    details["d23_policy_status"] = "selected" if states == ["active"] * len(expected) else "review"
    details["marital_inquiry"] = "review_lawful_basis_before_inquiry"
    details["marital_terms"] = ("married", "unmarried", "separated")
    details["monitoring_response"] = "voluntary_no_narrative"
    details["uncertain_inquiry"] = "specialist_review"
    return Result(
        result.outcome, details=details, rationale=result.rationale, cites=result.cites, missing_facts=tuple(missing)
    )


def _reg_b_appraisal_and_monitoring(ctx: RuleContext, credit_request_id: str) -> Result:
    dwelling_flags: dict[str, bool] = {}
    linked: set[str] = set()
    first_lien_dwellings: set[str] = set()
    try:
        for link_id in ctx.children("credit_request", credit_request_id, "collateral_link"):
            collateral_id = ctx.parent("collateral_link", link_id, "collateral")
            linked.add(collateral_id)
            if ctx.fact("collateral_link", link_id, "lien_position") == 1 and _is_reg_b_dwelling(
                ctx, collateral_id, dwelling_flags
            ):
                first_lien_dwellings.add(collateral_id)

    except _Undecided as undecided:
        return Result(INDETERMINATE, rationale=undecided.reason, cites=CITES, missing_facts=(undecided.reference,))

    monitoring_issue = None
    try:
        monitoring_required = bool(linked) and _primarily_buys_or_refinances_residence(
            ctx, credit_request_id, linked, dwelling_flags
        )
    except _Undecided as undecided:
        monitoring_required = None
        monitoring_issue = undecided
    copies_required = bool(first_lien_dwellings)
    details = {
        "appraisal_copies_required": copies_required,
        "monitoring_information_required": monitoring_required,
        "first_lien_dwelling_collateral_ids": sorted(first_lien_dwellings),
    }
    rationale = _rationale(copies_required, monitoring_required, sorted(first_lien_dwellings))
    outcome = APPLIES if copies_required or monitoring_required else DOES_NOT_APPLY
    if monitoring_issue and not copies_required:
        outcome = INDETERMINATE
    missing = (monitoring_issue.reference,) if monitoring_issue else ()
    if copies_required and ctx.binding_status() != "legacy":
        selected = ctx.setting(
            "ecoa.valuation_copy_requirements", unit="none", selector="event_date", value_type="object"
        )
        expected = {
            "delivery": (
                "promptly on completion or three business days before consummation or account opening "
                "whichever is earlier"
            ),
            "notice_business_days": "3",
            "waived_no_closing_days": "30",
            "waived_no_closing_trigger": "creditor determines consummation or account opening will not occur",
            "waiver": "timing waiver subject to paragraph (a)(1), including clerical revision exception",
        }
        if (
            selected is None
            or ctx.binding_status() != "matched"
            or selected.bundle_id != ctx.matched_release()
            or selected.value != expected
        ):
            missing += ("setting:ecoa.valuation_copy_requirements:verified_dated_row",)
            details["valuation_timing_source"] = "review"
        else:
            details["valuation_timing_source"] = "selected"
            details["valuation_timing_evidence"] = {
                "row_id": selected.row_id,
                "bundle_id": selected.bundle_id,
                "source": selected.source,
                "as_of": selected.as_of,
            }
            details["notice_calendar"] = "creditor_open_business_days"
            details["delivery_calendar"] = "specific_business_days"
        rationale += " The timing source does not establish delivery or waiver."
    return Result(outcome, details=details, rationale=rationale, cites=CITES, missing_facts=missing)


def _is_reg_b_dwelling(ctx: RuleContext, collateral_id: str, cache: dict[str, bool]) -> bool:
    """Return the Regulation B dwelling flag of AR-02. An undecided flag stops the rule (DT-1)."""
    if collateral_id not in cache:
        flags = ctx.outcome("AR-02", collateral_id)
        flag = flags.details.get("dwelling_reg_b") if flags.outcome != INDETERMINATE else None
        if not isinstance(flag, bool):
            raise _Undecided(
                f"determination:AR-02:{collateral_id}",
                f"The dwelling flags (AR-02) of collateral {collateral_id} are not decided.",
            )
        cache[collateral_id] = flag
    return cache[collateral_id]


def _primarily_buys_or_refinances_residence(
    ctx: RuleContext, credit_request_id: str, linked: set[str], cache: dict[str, bool]
) -> bool:
    """True when more than half of the allocated amount buys or refinances a secured principal residence."""
    allocation_ids = ctx.children("credit_request", credit_request_id, "purpose_allocation")
    if not allocation_ids:
        # Without a use of proceeds the rule can not exclude a home purchase. This is the restrictive reading.
        raise _Undecided(
            f"credit_request:{credit_request_id}:purpose_allocation",
            "No use of proceeds is recorded, so the rule can not tell if the credit buys or refinances a home.",
        )
    total = Decimal(0)
    qualifying = Decimal(0)
    for allocation_id in allocation_ids:
        use_of_proceeds = ctx.fact("purpose_allocation", allocation_id, "use_of_proceeds")
        amount = ctx.fact("purpose_allocation", allocation_id, "amount")
        total += amount
        if use_of_proceeds in PURCHASE_OR_REFINANCE and _is_secured_principal_residence(
            ctx, credit_request_id, allocation_id, linked, cache
        ):
            qualifying += amount
    # "Primarily" means more than half, as in AR-01. Exactly half does not qualify.
    return total > 0 and qualifying * 2 > total


def _is_secured_principal_residence(
    ctx: RuleContext, credit_request_id: str, allocation_id: str, linked: set[str], cache: dict[str, bool]
) -> bool:
    """True when the property of the row secures the credit, is a dwelling and is the principal residence."""
    property_id = ctx.fact("purpose_allocation", allocation_id, "property_improved_or_acquired")
    if property_id not in linked:
        return False  # The property does not secure this credit.
    if ctx.binding_status() == "legacy":
        dwelling = _is_reg_b_dwelling(ctx, property_id, cache)
    else:
        application = ctx.parent("credit_request", credit_request_id, "application")
        received = ctx.fact("application", application, "received_at", default=None)
        if not isinstance(received, datetime) or received.tzinfo is None or received.utcoffset() is None:
            raise _Undecided(f"application:{application}:received_at", "The monitoring application date needs review.")
        application_date = received.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        if application_date > ctx.as_of:
            raise _Undecided(
                f"application:{application}:received_at", "The monitoring application date is in the future."
            )
        selected = ctx.setting(
            "vmi.dwelling.maximum_units",
            unit="count",
            selector="application_date",
            value_type="integer",
            as_of=application_date,
        )
        if (
            selected is None
            or ctx.binding_status() != "matched"
            or selected.bundle_id != ctx.matched_release()
            or type(selected.value) is not int
            or selected.value <= 0
        ):
            raise _Undecided(
                "setting:vmi.dwelling.maximum_units:verified_dated_row",
                "The monitoring dwelling scope needs a verified source.",
            )
        units = ctx.fact("collateral", property_id, "residential_units", default=None)
        if type(units) is not int or units < 0:
            raise _Undecided(
                f"collateral:{property_id}:residential_units", "The monitoring dwelling unit count needs review."
            )
        dwelling = 1 <= units <= selected.value
    if not dwelling:
        return False
    return ctx.fact("collateral", property_id, "occupancy") == "principal_residence"


def _rationale(copies_required: bool, monitoring_required: bool, first_lien_ids: list[str]) -> str:
    if copies_required:
        copies = (
            f"A first lien on a dwelling ({', '.join(first_lien_ids)}) secures the credit, "
            "so the applicant gets the notice of the right to appraisal copies."
        )
    else:
        copies = "No first lien on a dwelling secures the credit, so the appraisal copy rule does not apply."
    if monitoring_required is None:
        monitoring = "Monitoring scope needs review."
    elif monitoring_required:
        monitoring = (
            "More than half of the proceeds buys or refinances the principal residence that secures the credit, "
            "so monitoring information is requested."
        )
    else:
        monitoring = (
            "The credit is not primarily to buy or refinance a principal residence that secures it, "
            "so monitoring information is not requested."
        )
    return f"{copies} {monitoring}"
