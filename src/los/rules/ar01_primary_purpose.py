"""AR-01 Primary purpose (specification Part II, section 5; open item OI-07).

| Condition                                                    | Outcome                       |
| A current analysis is documented                            | the conclusion of the analysis |
| One purpose class has all the proceeds                      | that class                    |
| The same, but an old analysis says consumer and it does not | indeterminate                 |
| The allocation is mixed and no current analysis exists      | indeterminate                 |

An analysis is current when it is newer than each `amount`, `purpose_class` and `use_of_proceeds` fact of the
allocation rows. An older analysis does not decide (issue systest-s04-purpose-analysis-stale).

Subject: a credit request. Reads: `amount`, `purpose_class` and `use_of_proceeds` of each `purpose_allocation`
row, and the attribute `primary_purpose_analysis` of the credit request.
"""

from decimal import Decimal

from los.rules.base import INDETERMINATE, Result, RuleContext, rule
from los.spec import implements

AGRICULTURAL = "agricultural"
BUSINESS_COMMERCIAL = "business_commercial"
CONSUMER = "consumer"
OUTCOMES = (AGRICULTURAL, BUSINESS_COMMERCIAL, CONSUMER, INDETERMINATE)

CLASS_TO_OUTCOME = {
    "agricultural": AGRICULTURAL,
    "business_commercial": BUSINESS_COMMERCIAL,
    "personal_family_household": CONSUMER,
}
CITES = ("12 CFR 1026.3(a)(1)", "12 CFR 1003.3(c)(9)-(10)")
# A new version of one of these facts makes an older analysis stale.
ALLOCATION_FACTS = ("amount", "purpose_class", "use_of_proceeds")


def _version(ctx: RuleContext, entity: str, entity_id: str, attribute: str) -> int | None:
    """Return the number of the fact version that the rule read. A later record has a higher number."""
    version = ctx.facts_read.get(f"{entity}:{entity_id}:{attribute}", "")
    return int(version) if version.isdigit() else None


def _is_current(ctx: RuleContext, credit_request_id: str, allocation_ids: list[str]) -> bool:
    """Say if the analysis is newer than each allocation fact. An unknown order counts as not newer."""
    analyzed = _version(ctx, "credit_request", credit_request_id, "primary_purpose_analysis")
    if analyzed is None:
        return False
    for allocation_id in allocation_ids:
        for attribute in ALLOCATION_FACTS:
            if f"purpose_allocation:{allocation_id}:{attribute}" not in ctx.facts_read:
                continue
            changed = _version(ctx, "purpose_allocation", allocation_id, attribute)
            if changed is None or changed > analyzed:
                return False
    return True


@rule("AR-01", subject="credit_request", outcomes=OUTCOMES)
@implements("AR-01", "009")
def primary_purpose(ctx: RuleContext, credit_request_id: str) -> Result:
    totals: dict[str, Decimal] = {}
    allocation_ids = ctx.children("credit_request", credit_request_id, "purpose_allocation")
    for allocation_id in allocation_ids:
        purpose_class = ctx.fact("purpose_allocation", allocation_id, "purpose_class")
        amount = ctx.fact("purpose_allocation", allocation_id, "amount")
        # The use does not change the shares. The read puts its version in `facts_read`.
        ctx.fact("purpose_allocation", allocation_id, "use_of_proceeds", default=None)
        totals[purpose_class] = totals.get(purpose_class, Decimal(0)) + amount
    total = sum(totals.values(), Decimal(0))
    shares = {name: str(totals[name] / total) for name in sorted(totals)} if total > 0 else {}

    analysis = ctx.fact("credit_request", credit_request_id, "primary_purpose_analysis", default=None)
    concluded = None
    if isinstance(analysis, dict) and all(
        isinstance(analysis.get(key), str) and analysis[key].strip()
        for key in ("conclusion", "reasons", "analyst_user_id")
    ):
        conclusion = analysis["conclusion"]
        outcome = CLASS_TO_OUTCOME.get(conclusion, conclusion)
        if outcome in (AGRICULTURAL, BUSINESS_COMMERCIAL, CONSUMER):
            concluded = outcome
    stale = concluded is not None and not _is_current(ctx, credit_request_id, allocation_ids)
    if concluded is not None and not stale:
        return Result(
            concluded,
            details={"shares": shares, "method": "documented_analysis"},
            rationale=f"A documented analysis finds that the primary purpose is {concluded}.",
            cites=CITES,
        )

    funded_classes = [name for name, amount in totals.items() if amount != 0]
    if total > 0 and len(funded_classes) == 1:
        [name] = funded_classes
        outcome = CLASS_TO_OUTCOME[name]
        # An old consumer conclusion must not disappear in favor of an exempt purpose with no new analysis.
        if not (stale and concluded == CONSUMER and outcome != CONSUMER):
            return Result(
                outcome,
                details={"shares": shares, "method": "majority"},
                rationale=f"All proceeds are for {name}, so the primary purpose is {outcome}.",
                cites=CITES,
            )

    reason = (
        "The analysis is older than a change of the purpose allocations."
        if stale
        else "No single purpose is established."
    )
    return Result(
        INDETERMINATE,
        details={"shares": shares, "method": "documented_analysis"},
        rationale=f"{reason} Record the purpose conclusion, reasons and analyst (OI-07).",
        cites=CITES,
        missing_facts=(f"credit_request:{credit_request_id}:primary_purpose_analysis",),
    )
