"""AR-04 TRID coverage (specification Part II, section 5).

TRID (the integrated disclosures of 12 CFR 1026.19(e) and (f)) covers a credit request when all of these hold:

| Condition                                                    | When it fails: outcome and reason                 |
| AR-03 is covered (Regulation Z applies)                      | not_covered, reg_z_exempt                         |
| `credit_form` is `closed_end`                                | not_covered, open_end                             |
| The loan is not a reverse mortgage                           | not_covered, reverse_mortgage                     |
| A linked collateral is real property or a cooperative unit   | not_covered, not_secured_by_real_property         |

A manufactured home is real property only when it is attached to real property. A manufactured home that
is not real property is outside TRID, but Regulation Z still applies and the loan can be an HPML (AR-05).

Subject: a credit request. Reads: the AR-03 outcome of the same credit request; `credit_form` and
`reverse_mortgage` of the credit request; and for each linked collateral `cooperative_unit`,
`collateral_type` and, for a manufactured home, `attached_to_real_property`.
"""

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.spec import implements

COVERED = "covered"
NOT_COVERED = "not_covered"
OUTCOMES = (COVERED, NOT_COVERED, INDETERMINATE)

REASON_REG_Z_EXEMPT = "reg_z_exempt"
REASON_OPEN_END = "open_end"
REASON_NOT_SECURED_BY_REAL_PROPERTY = "not_secured_by_real_property"
REASON_REVERSE_MORTGAGE = "reverse_mortgage"

REG_Z_COVERED = "covered"  # the AR-03 outcome that lets TRID apply
REAL_PROPERTY_TYPES = {
    "farm_real_estate",
    "dwelling_1_4",
    "multifamily",
    "commercial_real_estate",
    "unimproved_land",
}
MANUFACTURED_HOME = "manufactured_home"
CITES = ("12 CFR 1026.19(e)(1)(i)", "12 CFR 1026.19(f)(1)(i)")


@rule("AR-04", subject="credit_request", depends_on=("AR-03",), outcomes=OUTCOMES)
@implements("AR-04")
def trid_coverage(ctx: RuleContext, credit_request_id: str) -> Result:
    reg_z = ctx.outcome("AR-03", credit_request_id)
    if reg_z.outcome.startswith("exempt"):
        return _not_covered(
            REASON_REG_Z_EXEMPT,
            f"Regulation Z does not apply to this loan ({reg_z.outcome}), so TRID does not apply.",
        )
    # An undecided AR-03 and an outcome that this rule does not know both stop the rule (DT-1).
    if reg_z.outcome != REG_Z_COVERED:
        return Result(
            INDETERMINATE,
            details={"reason": ""},
            rationale="Regulation Z coverage (AR-03) is not decided, so TRID coverage can not be decided.",
            cites=CITES,
            missing_facts=(f"determination:AR-03:{credit_request_id}",),
        )

    credit_form = ctx.fact("credit_request", credit_request_id, "credit_form")
    if credit_form != "closed_end":
        return _not_covered(REASON_OPEN_END, "The credit is open-end, and TRID covers only closed-end credit.")

    if ctx.fact("credit_request", credit_request_id, "reverse_mortgage", default=False):
        return _not_covered(REASON_REVERSE_MORTGAGE, "The loan is a reverse mortgage, and TRID does not cover it.")

    secured, chattel_home = _secured_by_real_property(ctx, credit_request_id)
    if not secured:
        rationale = "No linked collateral is real property or a cooperative unit, so TRID does not apply."
        if chattel_home:
            rationale = (
                "The manufactured home is not real property, so TRID does not apply. "
                "Regulation Z still applies, and the loan can be a higher-priced mortgage loan (HPML)."
            )
        return _not_covered(REASON_NOT_SECURED_BY_REAL_PROPERTY, rationale)

    return Result(
        COVERED,
        details={"reason": ""},
        rationale=(
            "Regulation Z applies, the credit is closed-end, it is not a reverse mortgage, "
            "and real property or a cooperative unit secures it, so TRID applies."
        ),
        cites=CITES,
    )


def _secured_by_real_property(ctx: RuleContext, credit_request_id: str) -> tuple[bool, bool]:
    """Return (a linked collateral is real property or a cooperative unit, a chattel manufactured home is linked).

    One collateral that is real property decides the question. So a missing fact on another collateral does
    not stop the rule. When no collateral decides and a fact is missing, the first missing fact is raised:
    the more restrictive reading is `indeterminate`, not `not_covered`.
    """
    first_missing: MissingFact | None = None
    chattel_home = False
    for link_id in ctx.children("credit_request", credit_request_id, "collateral_link"):
        try:
            collateral_id = ctx.parent("collateral_link", link_id, "collateral")
            if ctx.fact("collateral", collateral_id, "cooperative_unit", default=False):
                return True, chattel_home
            collateral_type = ctx.fact("collateral", collateral_id, "collateral_type")
            if collateral_type in REAL_PROPERTY_TYPES:
                return True, chattel_home
            if collateral_type == MANUFACTURED_HOME:
                if ctx.fact("collateral", collateral_id, "attached_to_real_property") == "Y":
                    return True, chattel_home
                chattel_home = True
        except MissingFact as missing:
            if first_missing is None:
                first_missing = missing
    if first_missing is not None:
        raise first_missing
    return False, chattel_home


def _not_covered(reason: str, rationale: str) -> Result:
    return Result(NOT_COVERED, details={"reason": reason}, rationale=rationale, cites=CITES)
