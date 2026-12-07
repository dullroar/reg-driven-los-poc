"""AR-02 Dwelling flags (specification Part II, section 5; Part I 014 and 033).

Each regime defines "dwelling" in its own way. So the rule does not give one label. It gives four
independent flags from the facts of the collateral and its structures:

| Flag                                     | True when                                                          |
| `dwelling_reg_b`                         | 1 to 4 residential units, attached to real property or not         |
| `dwelling_reg_c`                         | 1 or more residential units (multifamily counts)                   |
| `principal_dwelling_reg_z`               | `dwelling_reg_b`, and the occupancy is `principal_residence`       |
| `residential_improved_real_estate_flood` | a structure, 1 or more units or a residential structure, and the   |
|                                          | collateral is not known to be detached from real property          |

| Condition                                                   | Outcome          |
| The collateral is not real estate and not a home            | not_a_dwelling   |
| One flag or more is true                                    | dwelling         |
| No flag is true                                             | not_a_dwelling   |

Subject: a collateral. Reads: `collateral_type`, `residential_units`, `occupancy`, `has_structure` and
`attached_to_real_property` of the collateral, and `residential_use` of each `structure` child.
"""

from los.rules.base import INDETERMINATE, UNKNOWN, MissingFact, Result, RuleContext, rule
from los.spec import implements

DWELLING = "dwelling"
NOT_A_DWELLING = "not_a_dwelling"
OUTCOMES = (DWELLING, NOT_A_DWELLING, INDETERMINATE)

# These collateral types are not real estate and not a home. No dwelling definition can apply to them.
NOT_REAL_ESTATE_OR_HOME = frozenset(
    {
        "equipment",
        "livestock",
        "crops",
        "inventory",
        "receivables",
        "securities",
        "government_guarantee",
        "stock_in_institution",
    }
)

# The 1-to-4-unit limit is part of the definition of "dwelling" in the regulation text (12 CFR 1002.14(b)(2),
# 12 CFR 1026.2(a)(19)). It is not an adjustable threshold, so it is not a parameter.
MAX_UNITS_REG_B = 4

FLAG_NAMES = {
    "dwelling_reg_b": "Regulation B",
    "dwelling_reg_c": "Regulation C (HMDA)",
    "principal_dwelling_reg_z": "Regulation Z principal dwelling",
    "residential_improved_real_estate_flood": "flood residential improved real estate",
}
CITES = (
    "12 CFR 1002.14(b)(2)",
    "12 CFR 1003.2(f)",
    "12 CFR 1026.2(a)(19)",
    "12 CFR 1026.2(a)(24)",
    "12 CFR 614.4925",
)


@rule("AR-02", subject="collateral", depends_on=(), outcomes=OUTCOMES)
@implements("AR-02", "014", "033")
def dwelling_flags(ctx: RuleContext, collateral_id: str) -> Result:
    collateral_type = ctx.fact("collateral", collateral_id, "collateral_type")
    if collateral_type in NOT_REAL_ESTATE_OR_HOME:
        return Result(
            NOT_A_DWELLING,
            details=_details(False, False, False, False),
            rationale=f"The collateral is {collateral_type}. It is not real estate and not a home, "
            "so no dwelling definition applies.",
            cites=CITES,
        )

    units = ctx.fact("collateral", collateral_id, "residential_units")
    dwelling_reg_c = units >= 1
    dwelling_reg_b = 1 <= units <= MAX_UNITS_REG_B

    # Occupancy matters only for a dwelling of 1 to 4 units, so read it only then.
    principal_dwelling_reg_z = False
    if dwelling_reg_b:
        principal_dwelling_reg_z = ctx.fact("collateral", collateral_id, "occupancy") == "principal_residence"

    flood = _residential_improved_real_estate(ctx, collateral_id, units)

    details = _details(dwelling_reg_b, dwelling_reg_c, principal_dwelling_reg_z, flood)
    true_flags = [FLAG_NAMES[key] for key, value in details.items() if value]
    if true_flags:
        return Result(
            DWELLING,
            details=details,
            rationale=f"The collateral ({collateral_type}) has {units} residential units. "
            f"It is a dwelling for: {', '.join(true_flags)}.",
            cites=CITES,
        )
    return Result(
        NOT_A_DWELLING,
        details=details,
        rationale=f"The collateral ({collateral_type}) has {units} residential units and no residential "
        "structure, so no dwelling definition applies.",
        cites=CITES,
    )


def _residential_improved_real_estate(ctx: RuleContext, collateral_id: str, units: int) -> bool:
    """Flood flag: a residential structure that is part of real property (12 CFR 614.4925)."""
    # Look for residential use first. Bare land with no units and no residential structure needs no more facts.
    if units < 1 and not _has_residential_structure(ctx, collateral_id):
        return False
    if ctx.fact("collateral", collateral_id, "has_structure") != "Y":
        return False
    # The step file says "not N": an absent or Unknown attachment counts as attached. This is the more
    # restrictive reading, because the flood escrow rules then apply.
    attached = ctx.fact("collateral", collateral_id, "attached_to_real_property", default=UNKNOWN)
    return attached != "N"


def _has_residential_structure(ctx: RuleContext, collateral_id: str) -> bool:
    """True when one structure has residential use. An unknown use blocks a "no" answer."""
    first_unknown = None
    for structure_id in ctx.children("collateral", collateral_id, "structure"):
        use = ctx.fact("structure", structure_id, "residential_use", default=UNKNOWN)
        if use == "Y":
            return True
        if use == UNKNOWN and first_unknown is None:
            first_unknown = structure_id
    if first_unknown is not None:
        # One "Y" would decide the question, so an unknown use makes the flag undecided (DT-1).
        raise MissingFact("structure", first_unknown, "residential_use")
    return False


def _details(reg_b: bool, reg_c: bool, reg_z: bool, flood: bool) -> dict[str, bool]:
    return {
        "dwelling_reg_b": reg_b,
        "dwelling_reg_c": reg_c,
        "principal_dwelling_reg_z": reg_z,
        "residential_improved_real_estate_flood": flood,
    }
