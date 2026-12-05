"""AR-17 FCRA adverse action content (specification Part II, section 5). Mark: [U], not checked against the text.

| Condition                                                               | Outcome          |
| A credit report of a party of the application was used in the decision | content_required |
| No party has a credit report, or no report was used in the decision     | not_required     |
| A report of a party has no `used_in_decision` fact                      | indeterminate    |

When the institution bases adverse action in whole or in part on a consumer report, the notice must name
the consumer reporting agency. It must also say that the agency did not make the decision, give the right
to a free report within 60 days and the right to dispute, and disclose each credit score used with its key
factors, range, date and source (15 U.S.C. 1681m(a)).

The rule runs for every application. Gate G-04 uses the result only when the action is adverse. The notice
step reads the reports and the scores that `details` names.

Subject: an application. Reads: each `application_party` row of the application and its party, the
`credit_report` rows of each party with their `used_in_decision` fact, and the IDs of the `credit_score`
rows of each used report.
"""

from los.rules.base import INDETERMINATE, Result, RuleContext, rule
from los.spec import implements

CONTENT_REQUIRED = "content_required"
NOT_REQUIRED = "not_required"
OUTCOMES = (CONTENT_REQUIRED, NOT_REQUIRED, INDETERMINATE)

CITES = ("15 U.S.C. 1681m(a)",)


@rule("AR-17", subject="application", depends_on=(), outcomes=OUTCOMES)
@implements("AR-17", "171", "172", "173")
def fcra_adverse_action(ctx: RuleContext, application_id: str) -> Result:
    # A report of any party counts, not only of a borrower: a decision can rest on the report of a guarantor
    # too, and the notice must then carry its content. This is the more restrictive reading.
    party_ids: set[str] = set()
    for link_id in ctx.children("application", application_id, "application_party"):
        party_ids.add(ctx.parent("application_party", link_id, "party"))

    used_report_ids: set[str] = set()
    used_party_ids: set[str] = set()
    score_ids: set[str] = set()
    for party_id in sorted(party_ids):
        for report_id in ctx.children("party", party_id, "credit_report"):
            # No default: an absent fact must stop the rule, because the notice could miss a report.
            if ctx.fact("credit_report", report_id, "used_in_decision"):
                used_report_ids.add(report_id)
                used_party_ids.add(party_id)
                score_ids.update(ctx.children("credit_report", report_id, "credit_score"))

    details = {
        "credit_report_ids": sorted(used_report_ids),
        "party_ids": sorted(used_party_ids),
        "score_disclosure_ids": sorted(score_ids),
    }
    if used_report_ids:
        return Result(
            CONTENT_REQUIRED,
            details=details,
            rationale=(
                f"The decision used credit reports {', '.join(sorted(used_report_ids))}. An adverse action notice "
                "must name the agency, say that it did not decide, give the rights to a free report and to "
                "dispute, and disclose each score used."
            ),
            cites=CITES,
        )
    return Result(
        NOT_REQUIRED,
        details=details,
        rationale="The decision used no credit report of a party, so the notice needs no credit report content.",
        cites=CITES,
    )
