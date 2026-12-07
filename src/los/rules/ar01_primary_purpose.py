"""AR-01 Primary purpose (specification Part II, section 5; open item OI-07).

| Condition                                                    | Outcome                       |
| One purpose class has all the proceeds                      | that class unless analysis differs |
| The allocation is mixed and an analysis is documented       | the conclusion of the analysis |
| The allocation is mixed and no analysis is documented       | indeterminate                 |

Subject: a credit request. Reads: `amount` and `purpose_class` of each `purpose_allocation` row, and the
attribute `primary_purpose_analysis` of the credit request.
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


@rule("AR-01", subject="credit_request", outcomes=OUTCOMES)
@implements("AR-01", "009")
def primary_purpose(ctx: RuleContext, credit_request_id: str) -> Result:
    totals: dict[str, Decimal] = {}
    for allocation_id in ctx.children("credit_request", credit_request_id, "purpose_allocation"):
        purpose_class = ctx.fact("purpose_allocation", allocation_id, "purpose_class")
        amount = ctx.fact("purpose_allocation", allocation_id, "amount")
        totals[purpose_class] = totals.get(purpose_class, Decimal(0)) + amount
    total = sum(totals.values(), Decimal(0))
    shares = {name: str(totals[name] / total) for name in sorted(totals)} if total > 0 else {}

    analysis = ctx.fact("credit_request", credit_request_id, "primary_purpose_analysis", default=None)
    if isinstance(analysis, dict) and all(
        isinstance(analysis.get(key), str) and analysis[key].strip()
        for key in ("conclusion", "reasons", "analyst_user_id")
    ):
        conclusion = analysis["conclusion"]
        outcome = CLASS_TO_OUTCOME.get(conclusion, conclusion)
        if outcome in (AGRICULTURAL, BUSINESS_COMMERCIAL, CONSUMER):
            return Result(
                outcome,
                details={"shares": shares, "method": "documented_analysis"},
                rationale=f"A documented analysis finds that the primary purpose is {outcome}.",
                cites=CITES,
            )

    funded_classes = [name for name, amount in totals.items() if amount != 0]
    if total > 0 and len(funded_classes) == 1:
        [name] = funded_classes
        outcome = CLASS_TO_OUTCOME[name]
        return Result(
            outcome,
            details={"shares": shares, "method": "majority"},
            rationale=f"All proceeds are for {name}, so the primary purpose is {outcome}.",
            cites=CITES,
        )

    return Result(
        INDETERMINATE,
        details={"shares": shares, "method": "documented_analysis"},
        rationale="No single purpose is established. Record the purpose conclusion, reasons and analyst (OI-07).",
        cites=CITES,
        missing_facts=(f"credit_request:{credit_request_id}:primary_purpose_analysis",),
    )
