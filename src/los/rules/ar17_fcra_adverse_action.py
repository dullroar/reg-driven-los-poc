"""AR-17 FCRA adverse action content (specification Part II, section 5). Mark: [U], not checked against the text.

| Condition                                                               | Outcome          |
| The latest decision names the credit reports that it used               | content_required |
| A credit report of a party of the application was used in the decision  | content_required |
| No party has a credit report, or no report was used in the decision     | not_required     |
| A report of a party has no `used_in_decision` fact                      | indeterminate    |

When the latest decision names its reports, the rule reads only those reports and the scores that the decision
stored. The other rows apply when it names none: then the rule reads the `used_in_decision` flag of each report.
Two decisions with the same latest time both count.

When the institution bases adverse action in whole or in part on a consumer report, the notice must name
the consumer reporting agency. It must also say that the agency did not make the decision, give the right
to a free report within 60 days and the right to dispute, and disclose each credit score used with its key
factors, range, date and source (15 U.S.C. 1681m(a)).

The rule runs for every application. Gate G-04 uses the result only when the action is adverse. The notice
step reads the reports and the scores that `details` names.

Subject: an application. Reads: `credit_reports_used` of the latest `credit_decision` (and `decided_at` when
there are several); each `application_party` row of the application and its party, the `credit_report` rows of
each party with their `used_in_decision` fact, and the IDs of the `credit_score` rows of each used report.
"""

from los.rules.base import INDETERMINATE, Result, RuleContext, rule
from los.spec import implements

CONTENT_REQUIRED = "content_required"
NOT_REQUIRED = "not_required"
OUTCOMES = (CONTENT_REQUIRED, NOT_REQUIRED, INDETERMINATE)

CITES = ("15 U.S.C. 1681m(a)",)


@rule("AR-17", subject="application", depends_on=(), outcomes=OUTCOMES, version="2")
@implements("AR-17", "171", "172", "173")
def fcra_adverse_action(ctx: RuleContext, application_id: str) -> Result:
    # A report of any party counts, not only of a borrower: a decision can rest on the report of a guarantor
    # too, and the notice must then carry its content. This is the more restrictive reading.
    party_ids: set[str] = set()
    for link_id in ctx.children("application", application_id, "application_party"):
        party_ids.add(ctx.parent("application_party", link_id, "party"))

    decision_ids, named = _named_by_decision(ctx, application_id)
    used_report_ids: set[str] = set()
    used_party_ids: set[str] = set()
    score_ids: set[str] = set()
    if named:
        for report_id, ids in named.items():
            used_report_ids.add(report_id)
            used_party_ids.add(ctx.parent("credit_report", report_id, "party"))
            score_ids.update(ids)
    else:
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
    if named:
        details["decision_ids"] = decision_ids  # The notice checks that it prints the reports of this decision.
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


def _named_by_decision(ctx: RuleContext, application_id: str) -> tuple[list[str], dict[str, list[str]]]:
    """Return the latest decisions and `{credit report ID: score IDs}` that they name.

    Both are empty when there is no decision, or when one of the latest decisions names no report. When a
    decision has no time, each decision counts as a latest one (the more restrictive reading).
    """
    latest = ctx.children("application", application_id, "credit_decision")
    if len(latest) > 1:
        times = {item: ctx.fact("credit_decision", item, "decided_at", default=None) for item in latest}
        if all(times.values()):
            newest = max(times.values())
            latest = [item for item in latest if times[item] == newest]
    named: dict[str, list[str]] = {}
    for decision_id in latest:
        used = ctx.fact("credit_decision", decision_id, "credit_reports_used", default=None)
        if not used:
            return [], {}
        for item in used:
            named.setdefault(item["credit_report_id"], []).extend(item["credit_score_ids"])
    return sorted(latest), named
