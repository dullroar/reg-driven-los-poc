"""AR-09 FCA effective interest rate disclosure (specification Part II, section 5).

| Condition                              | Outcome       |
| AR-03 is exempt (either exemption)     | required      |
| AR-03 is covered                       | not_required  |
| AR-03 is indeterminate                 | indeterminate |

The FCA disclosure rules apply to all loans that the Truth in Lending Act does not cover (12 CFR 617.7100(a)).
So the effective interest rate (EIR) and the Regulation Z APR are alternatives for one loan. AR-03 already
decides Regulation Z coverage, so this rule follows its outcome and does not test the facts again.

Subject: a credit request. Reads: the AR-03 outcome of the same credit request; `existing_borrower_new_note`
of the credit request (an absent fact counts as false); the credit requests of the application; the parameter
`eir_allocation_method`, only when the application has more than one credit request.

This rule decides only that the disclosure is required. The calculation of the rate is in `los.calc`.
"""

from los.rules.base import INDETERMINATE, Result, RuleContext, rule
from los.spec import implements

REQUIRED = "required"
NOT_REQUIRED = "not_required"
OUTCOMES = (REQUIRED, NOT_REQUIRED, INDETERMINATE)

CITES = ("12 CFR 617.7105", "12 CFR 617.7125", "12 CFR 617.7130")
NO_DETAILS = {"existing_borrower_trigger": False, "allocation_method": ""}


@rule("AR-09", subject="credit_request", depends_on=("AR-03",), outcomes=OUTCOMES)
@implements("AR-09", "071", "093")
def fca_eir_disclosure(ctx: RuleContext, credit_request_id: str) -> Result:
    reg_z = ctx.outcome("AR-03", credit_request_id)

    if reg_z.outcome == "covered":
        return Result(
            NOT_REQUIRED,
            details=dict(NO_DETAILS),
            rationale="Regulation Z covers this loan, so the Regulation Z disclosures apply instead of the FCA EIR.",
            cites=CITES,
        )

    if not reg_z.outcome.startswith("exempt"):
        # AR-03 is indeterminate, or it gave an outcome that this rule does not know.
        # Both block the decision, because the more restrictive reading is to decide nothing (DT-1).
        return Result(
            INDETERMINATE,
            details=dict(NO_DETAILS),
            rationale="Regulation Z coverage (AR-03) is not decided, so this rule cannot decide the EIR disclosure.",
            cites=CITES,
            missing_facts=(f"determination:AR-03:{credit_request_id}",),
        )

    # The flag claims a special trigger for an existing borrower. Absent means no such trigger.
    new_note = ctx.fact("credit_request", credit_request_id, "existing_borrower_new_note", default=False)
    existing_borrower_trigger = new_note is True

    # Stock and charges must be allocated by a documented method when several loans close together
    # (12 CFR 617.7125(c), OI-06). Other credit requests of the same application are the stand-in for that.
    application_id = ctx.parent("credit_request", credit_request_id, "application")
    allocation_method = ""
    if len(ctx.children("application", application_id, "credit_request")) > 1:
        allocation_method = str(ctx.param("eir_allocation_method"))

    rationale = (
        f"Regulation Z does not cover this loan ({reg_z.outcome}), "
        "so the FCA effective interest rate disclosure is required no later than loan closing."
    )
    if existing_borrower_trigger:
        rationale += " The borrower is an existing borrower with a new note, so a new disclosure is due."
    return Result(
        REQUIRED,
        details={"existing_borrower_trigger": existing_borrower_trigger, "allocation_method": allocation_method},
        rationale=rationale,
        cites=CITES,
    )
