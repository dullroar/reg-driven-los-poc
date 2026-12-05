"""AR-03 Regulation Z coverage (specification Part II, section 5).

| Condition                                           | Outcome                    |
| AR-01 is `agricultural` or `business_commercial`    | exempt, 12 CFR 1026.3(a)(1) |
| The borrower is not a natural person                | exempt, 12 CFR 1026.3(a)(2) |
| Otherwise                                           | covered                    |

Subject: a credit request. Reads: the AR-01 outcome of the same credit request, and `party_kind` of each
applicant and borrower of the application.
"""

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.spec import implements

EXEMPT_PURPOSE = "exempt_business_or_agricultural_purpose"
EXEMPT_NOT_NATURAL_PERSON = "exempt_not_a_natural_person"
COVERED = "covered"
OUTCOMES = (EXEMPT_PURPOSE, EXEMPT_NOT_NATURAL_PERSON, COVERED, INDETERMINATE)

BORROWER_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}


@rule("AR-03", subject="credit_request", depends_on=("AR-01",), outcomes=OUTCOMES)
@implements("AR-03")
def reg_z_coverage(ctx: RuleContext, credit_request_id: str) -> Result:
    primary_purpose = ctx.outcome("AR-01", credit_request_id)
    if primary_purpose.outcome in ("agricultural", "business_commercial"):
        return Result(
            EXEMPT_PURPOSE,
            rationale=f"The primary purpose is {primary_purpose.outcome}, so Regulation Z does not apply.",
            cites=("12 CFR 1026.3(a)(1)",),
        )

    # The purpose is consumer or not yet known. The second exemption can still decide the question.
    application_id = ctx.parent("credit_request", credit_request_id, "application")
    borrower_kinds = []
    for link_id in ctx.children("application", application_id, "application_party"):
        if ctx.fact("application_party", link_id, "role") in BORROWER_ROLES:
            party_id = ctx.parent("application_party", link_id, "party")
            borrower_kinds.append(ctx.fact("party", party_id, "party_kind"))
    if not borrower_kinds:
        raise MissingFact("application", application_id, "application_party")
    if all(kind == "legal_entity" for kind in borrower_kinds):
        return Result(
            EXEMPT_NOT_NATURAL_PERSON,
            rationale="No borrower is a natural person, so Regulation Z does not apply.",
            cites=("12 CFR 1026.3(a)(2)",),
        )

    if primary_purpose.outcome == INDETERMINATE:
        return Result(
            INDETERMINATE,
            rationale="The primary purpose (AR-01) is not decided, and a borrower is a natural person.",
            missing_facts=(f"determination:AR-01:{credit_request_id}",),
        )
    return Result(
        COVERED,
        rationale="The primary purpose is consumer and a borrower is a natural person.",
        cites=("12 CFR 1026.3(a)", "12 CFR 1026.1(c)"),
    )
