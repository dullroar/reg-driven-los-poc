"""AR-17 FCRA adverse action content (specification Part II, section 5). Mark: [U], not checked against the text.

| Condition                                                               | Outcome          |
| The latest decision names the credit reports that it used               | content_required |
| A credit report of a party of the application was used in the decision  | content_required |
| No party has a credit report, or no report was used in the decision     | not_required     |
| A report of a party has no `used_in_decision` fact                      | indeterminate    |

The rule uses the union of reports named by the latest decision and reports with a true use flag. It discloses
only scores in a complete score-use declaration. Legacy records without that evidence require review. Two
decisions with the same latest time both count.

When the institution bases adverse action in whole or in part on a consumer report, the notice must name
the consumer reporting agency. It must also say that the agency did not make the decision, give the right
to a free report within 60 days and the right to dispute, and disclose each credit score used with its key
factors, range, date and source (15 U.S.C. 1681m(a)).

The rule runs for every application. Gate G-04 uses the result only when the action is adverse. The notice
step reads the reports and the scores that `details` names.

Subject: an application. Reads `credit_reports_used` of the latest decisions, application parties, report-use
flags, and the parent report of each explicitly used score.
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

    decision_ids, entries = _named_by_decision(ctx, application_id)
    used_report_ids: set[str] = set()
    used_party_ids: set[str] = set()
    score_ids: set[str] = set()
    named = {report_id for report_id, items in entries.items() if any(i.get("report_use_named", True) for i in items)}
    used_report_ids.update(named)
    for party_id in sorted(party_ids):
        for report_id in ctx.children("party", party_id, "credit_report"):
            if report_id not in named and ctx.fact("credit_report", report_id, "used_in_decision"):
                used_report_ids.add(report_id)
    unknown = []
    for report_id in sorted(used_report_ids):
        used_party_ids.add(ctx.parent("credit_report", report_id, "party"))
        items = entries.get(report_id, [])
        if not items or any(item.get("score_use_complete") is not True for item in items):
            unknown.append(report_id)
            continue
        for item in items:
            for score_id in item.get("credit_score_ids", []):
                if ctx.parent("credit_score", score_id, "credit_report") != report_id:
                    unknown.append(report_id)
                else:
                    score_ids.add(score_id)

    details = {
        "credit_report_ids": sorted(used_report_ids),
        "party_ids": sorted(used_party_ids),
        "score_disclosure_ids": sorted(score_ids),
        "score_use_unknown_report_ids": sorted(set(unknown)),
    }
    if decision_ids:
        details["decision_ids"] = decision_ids  # The notice checks that it prints the reports of this decision.
    if unknown:
        return Result(
            INDETERMINATE,
            details=details,
            rationale="Review the evidence of score use for each report.",
            cites=CITES,
            missing_facts=tuple(f"credit_report:{item}:score_use" for item in sorted(set(unknown))),
        )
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


def _named_by_decision(ctx: RuleContext, application_id: str) -> tuple[list[str], dict[str, list[dict]]]:
    """Return the latest decisions and their report-use and score-use entries.

    When a decision has no time, each decision counts as a latest one.
    """
    latest = ctx.children("application", application_id, "credit_decision")
    if len(latest) > 1:
        times = {item: ctx.fact("credit_decision", item, "decided_at", default=None) for item in latest}
        if all(times.values()):
            newest = max(times.values())
            latest = [item for item in latest if times[item] == newest]
    named: dict[str, list[dict]] = {}
    for decision_id in latest:
        used = ctx.fact("credit_decision", decision_id, "credit_reports_used", default=None)
        for item in used or []:
            named.setdefault(item["credit_report_id"], []).append(item)
    return sorted(latest), named
