"""AR-01 Primary purpose (specification Part II, section 5; open item OI-07).

| Condition                                                    | Outcome                       |
| A current analysis is documented                            | the conclusion of the analysis |
| One purpose class has all the proceeds                      | that class                    |
| An existing analysis does not match the allocation versions | indeterminate                |
| The allocation is mixed and no current analysis exists      | indeterminate                 |

An analysis is current only when its recorded allocation membership and fact versions match the current facts.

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


def allocation_snapshot(ctx: RuleContext, credit_request_id: str) -> dict[str, dict[str, str | None]]:
    """Capture current allocation membership and each selected fact version, including absence."""
    snapshot: dict[str, dict[str, str | None]] = {}
    for allocation_id in sorted(ctx.children("credit_request", credit_request_id, "purpose_allocation")):
        ctx.fact("purpose_allocation", allocation_id, "amount", default=None)
        ctx.fact("purpose_allocation", allocation_id, "purpose_class", default=None)
        ctx.fact("purpose_allocation", allocation_id, "use_of_proceeds", default=None)
        snapshot[allocation_id] = {
            attribute: ctx.facts_read.get(f"purpose_allocation:{allocation_id}:{attribute}")
            for attribute in ALLOCATION_FACTS
        }
    return snapshot


def _changes(recorded: object, current: dict[str, dict[str, str | None]]) -> dict[str, object]:
    if not isinstance(recorded, dict) or any(
        not isinstance(key, str)
        or not isinstance(fields, dict)
        or set(fields) != set(ALLOCATION_FACTS)
        or any(value is not None and not isinstance(value, str) for value in fields.values())
        for key, fields in recorded.items()
    ):
        return {"provenance_missing": True, "added": [], "removed": [], "fields": []}
    added = sorted(set(current) - set(recorded))
    removed = sorted(set(recorded) - set(current))
    fields = [
        {"allocation_id": allocation_id, "attribute": attribute}
        for allocation_id in sorted(set(recorded) & set(current))
        for attribute in ALLOCATION_FACTS
        if recorded[allocation_id][attribute] != current[allocation_id][attribute]
    ]
    return {"provenance_missing": False, "added": added, "removed": removed, "fields": fields}


@rule("AR-01", subject="credit_request", outcomes=OUTCOMES)
@implements("AR-01", "009")
def primary_purpose(ctx: RuleContext, credit_request_id: str) -> Result:
    snapshot = allocation_snapshot(ctx, credit_request_id)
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
    changes = _changes(analysis.get("allocation_versions") if isinstance(analysis, dict) else None, snapshot)
    stale = concluded is not None and any(changes.values())
    if stale:
        reason = (
            "The analysis has no reliable record of the allocation versions it reviewed."
            if changes["provenance_missing"]
            else "The purpose analysis is older than a change of the purpose allocations."
        )
        return Result(
            INDETERMINATE,
            details={
                "shares": {},
                "method": "documented_analysis",
                "analysis_status": "stale",
                "analysis_stale": True,
                "allocation_changes": changes,
            },
            rationale=f"{reason} Confirm or replace it.",
            cites=CITES,
            missing_facts=(f"credit_request:{credit_request_id}:primary_purpose_analysis",),
        )
    totals: dict[str, Decimal] = {}
    for allocation_id in snapshot:
        purpose_class = ctx.fact("purpose_allocation", allocation_id, "purpose_class")
        amount = ctx.fact("purpose_allocation", allocation_id, "amount")
        totals[purpose_class] = totals.get(purpose_class, Decimal(0)) + amount
    total = sum(totals.values(), Decimal(0))
    shares = {name: str(totals[name] / total) for name in sorted(totals)} if total > 0 else {}
    if concluded is not None:
        return Result(
            concluded,
            details={
                "shares": shares,
                "method": "documented_analysis",
                "analysis_status": "current",
                "allocation_changes": changes,
            },
            rationale=f"A documented analysis finds that the primary purpose is {concluded}.",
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

    reason = "No single purpose is established."
    return Result(
        INDETERMINATE,
        details={"shares": shares, "method": "documented_analysis"},
        rationale=f"{reason} Record the purpose conclusion, reasons and analyst (OI-07).",
        cites=CITES,
        missing_facts=(f"credit_request:{credit_request_id}:primary_purpose_analysis",),
    )
