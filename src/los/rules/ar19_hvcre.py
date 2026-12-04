"""AR-19 High volatility commercial real estate (HVCRE) (specification Part II, section 5).

A credit request is an HVCRE exposure when each test below holds. The tests run in this order. The first
test that fails gives `not_hvcre` with the exclusion in the right column.

| Test                                                                   | Exclusion when it fails    |
| The loan transaction date is on or after `hvcre_start_date`            | before_start_date          |
| The loan amount is at or above `hvcre_small_loan_exclusion`            | small_loan                 |
| A linked collateral is land or improved real property                  | not_real_estate_secured    |
| The loan finances ADC of real property into income-producing property  | not_adc                    |
| Repayment depends on future income, sale or refinancing of the property | repayment_not_dependent   |
| Not 1-4 family residential with the dwelling at 50 percent or more     | one_to_four_family         |
| Not agricultural land for agricultural needs                            | agricultural_land         |
| Not existing income-producing property with sufficient cash flow       | existing_income_producing  |
| Not a project with LTV in limit and enough contributed capital          | contributed_capital       |

When no exclusion applies, the outcome is `hvcre` with the risk weight of 12 CFR 628.32(j).

Subject: a credit request. Reads: the loan amount and the loan transaction date of the credit request (architecture
section 9); `collateral_type`, `residential_units`, `agricultural_land` and `income_producing` of each linked
collateral; the dependency flags of each `repayment_source`; `use_of_proceeds` of each `purpose_allocation`; the
AR-01 outcome; the ADC, LTV and contributed capital facts of the credit request; four `hvcre_*` parameters.

Reclassification out of HVCRE (requirement 150) needs substantial completion and sufficient cash flow. That is a
servicing event after origination, so this rule does not carry it out.
"""

from datetime import date
from decimal import Decimal

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.spec import implements

HVCRE = "hvcre"
NOT_HVCRE = "not_hvcre"
OUTCOMES = (HVCRE, NOT_HVCRE, INDETERMINATE)

BEFORE_START_DATE = "before_start_date"
SMALL_LOAN = "small_loan"
NOT_REAL_ESTATE_SECURED = "not_real_estate_secured"
NOT_ADC = "not_adc"
REPAYMENT_NOT_DEPENDENT = "repayment_not_dependent"
ONE_TO_FOUR_FAMILY = "one_to_four_family"
AGRICULTURAL_LAND = "agricultural_land"
EXISTING_INCOME_PRODUCING = "existing_income_producing"
CONTRIBUTED_CAPITAL = "contributed_capital"

# Collateral types that are land or improved real property. A manufactured home counts, because it can be
# real property; this is the more restrictive reading (see the notes of the draft).
REAL_ESTATE_TYPES = {
    "farm_real_estate",
    "dwelling_1_4",
    "multifamily",
    "manufactured_home",
    "commercial_real_estate",
    "unimproved_land",
}

# These numbers are part of the definition of the 1-4 family exclusion in 12 CFR 628.2, not adjustable
# thresholds. The step file fixes the list of parameters, so they stay here (see the notes of the draft).
MIN_RESIDENTIAL_UNITS = 1
MAX_RESIDENTIAL_UNITS = 4
DWELLING_SHARE_MINIMUM = Decimal("0.5")

LAND_DEVELOPMENT_USES = {"construct_farm_improvements", "develop_land"}

CITES = ("12 CFR 628.2 (definition of high volatility commercial real estate exposure)", "12 CFR 628.32(j)")


@rule("AR-19", subject="credit_request", depends_on=("AR-01",))
@implements("AR-19", "137", "138", "139", "140", "141", "142", "148", "149")
def hvcre(ctx: RuleContext, credit_request_id: str) -> Result:
    transaction_date = ctx.fact("credit_request", credit_request_id, "expected_closing_date", default=None) or ctx.as_of
    start_date = ctx.param("hvcre_start_date")
    if transaction_date < start_date:
        return _not_hvcre(
            BEFORE_START_DATE,
            transaction_date,
            f"The loan is made on {transaction_date.isoformat()}, before {start_date.isoformat()}. "
            "Loans made before that date are not HVCRE.",
        )

    amount = _loan_amount(ctx, credit_request_id)
    small_loan_limit = ctx.param("hvcre_small_loan_exclusion")
    if amount < small_loan_limit:
        return _not_hvcre(
            SMALL_LOAN,
            transaction_date,
            f"The loan amount {amount} is less than {small_loan_limit}, so the loan is not HVCRE.",
        )

    real_estate_ids = _real_estate_collateral(ctx, credit_request_id)
    if not real_estate_ids:
        return _not_hvcre(
            NOT_REAL_ESTATE_SECURED,
            transaction_date,
            "No linked collateral is land or improved real property, so the loan is not HVCRE.",
        )

    # This fact is required: without it the rule can not decide (no default).
    if ctx.fact("credit_request", credit_request_id, "adc_for_income_producing_property") == "N":
        return _not_hvcre(
            NOT_ADC,
            transaction_date,
            "The loan does not finance acquisition, development or construction of income-producing property.",
        )

    if not _repayment_depends_on_property(ctx, credit_request_id):
        return _not_hvcre(
            REPAYMENT_NOT_DEPENDENT,
            transaction_date,
            "No source of repayment depends on future income, sale or refinancing of the property.",
        )

    if _one_to_four_family(ctx, credit_request_id, real_estate_ids):
        return _not_hvcre(
            ONE_TO_FOUR_FAMILY,
            transaction_date,
            "The loan is for 1-4 family residential property, and the dwelling is at least half of the "
            "collateral value.",
        )

    if _agricultural_land(ctx, credit_request_id, real_estate_ids):
        return _not_hvcre(
            AGRICULTURAL_LAND,
            transaction_date,
            "The loan finances agricultural land for agricultural needs, not construction or land development.",
        )

    if _existing_income_producing(ctx, credit_request_id, real_estate_ids):
        return _not_hvcre(
            EXISTING_INCOME_PRODUCING,
            transaction_date,
            "The property already produces income, and its cash flow supports permanent financing.",
        )

    capital_pct = _contributed_capital_pct(ctx, credit_request_id)
    if _contributed_capital_exclusion(ctx, credit_request_id, capital_pct):
        return _not_hvcre(
            CONTRIBUTED_CAPITAL,
            transaction_date,
            f"The LTV is within the limit, and the borrower contributed {capital_pct} percent of the "
            "as-completed value before the first advance and must keep it in the project.",
            capital_pct=capital_pct,
        )

    risk_weight = ctx.param("hvcre_risk_weight_pct")
    return Result(
        HVCRE,
        details=_details("", transaction_date, capital_pct=capital_pct, risk_weight=risk_weight),
        rationale=(
            "The loan finances acquisition, development or construction of income-producing real property, "
            f"repayment depends on that property, and no exclusion applies. The risk weight is {risk_weight} percent."
        ),
        cites=CITES,
    )


def _loan_amount(ctx: RuleContext, credit_request_id: str) -> Decimal:
    """The first amount that has a fact (architecture section 9). Without any, the requested amount is missing."""
    amount = ctx.fact("credit_request", credit_request_id, "note_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "commitment_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "approved_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "requested_amount")
    return amount


def _real_estate_collateral(ctx: RuleContext, credit_request_id: str) -> list[str]:
    """Return the IDs of the linked collateral that is land or improved real property."""
    found = []
    for link_id in ctx.children("credit_request", credit_request_id, "collateral_link"):
        collateral_id = ctx.parent("collateral_link", link_id, "collateral")
        if ctx.fact("collateral", collateral_id, "collateral_type") in REAL_ESTATE_TYPES:
            found.append(collateral_id)
    return found


def _repayment_depends_on_property(ctx: RuleContext, credit_request_id: str) -> bool:
    """True when a source of repayment depends on the property. An unknown flag decides only when no flag is Y."""
    source_ids = ctx.children("credit_request", credit_request_id, "repayment_source")
    if not source_ids:
        # The specification does not say what no source of repayment means. The more restrictive reading:
        # the rule can not decide, so the outcome is indeterminate (see the notes of the draft).
        raise MissingFact("credit_request", credit_request_id, "repayment_source")
    unknown: MissingFact | None = None
    for source_id in source_ids:
        flags = {
            "depends_on_collateral_sale": ctx.fact(
                "repayment_source", source_id, "depends_on_collateral_sale", default=None
            ),
            "depends_on_refinancing": ctx.fact("repayment_source", source_id, "depends_on_refinancing", default=None),
            "depends_on_future_income_of_property": ctx.fact(
                "repayment_source", source_id, "depends_on_future_income_of_property", default=None
            ),
        }
        for attribute, value in flags.items():
            if value == "Y":
                return True
            if value != "N" and unknown is None:
                unknown = MissingFact("repayment_source", source_id, attribute)
    if unknown is not None:
        raise unknown
    return False


def _uses_of_proceeds(ctx: RuleContext, credit_request_id: str) -> list[str | None]:
    """The use of proceeds of each allocation. None stands for an allocation with no known use."""
    return [
        ctx.fact("purpose_allocation", allocation_id, "use_of_proceeds", default=None)
        for allocation_id in ctx.children("credit_request", credit_request_id, "purpose_allocation")
    ]


def _one_to_four_family(ctx: RuleContext, credit_request_id: str, collateral_ids: list[str]) -> bool:
    has_small_residential = False
    for collateral_id in collateral_ids:
        units = ctx.fact("collateral", collateral_id, "residential_units", default=None)
        if units is not None and MIN_RESIDENTIAL_UNITS <= units <= MAX_RESIDENTIAL_UNITS:
            has_small_residential = True
            break
    if not has_small_residential:
        return False
    share = ctx.fact("credit_request", credit_request_id, "dwelling_share_of_collateral_value", default=None)
    if share is None or share < DWELLING_SHARE_MINIMUM:
        return False
    # A loan that only improves land does not qualify. A known use other than land development is needed.
    known_uses = {use for use in _uses_of_proceeds(ctx, credit_request_id) if use is not None}
    return bool(known_uses - {"develop_land"})


def _agricultural_land(ctx: RuleContext, credit_request_id: str, collateral_ids: list[str]) -> bool:
    # An undecided AR-01 does not claim the exclusion. That is the more restrictive reading.
    if ctx.outcome("AR-01", credit_request_id).outcome != "agricultural":
        return False
    if not any(
        ctx.fact("collateral", collateral_id, "agricultural_land", default=None) == "Y"
        for collateral_id in collateral_ids
    ):
        return False
    uses = _uses_of_proceeds(ctx, credit_request_id)
    # An allocation with no known use could be land development, so it does not claim the exclusion.
    if not uses or None in uses:
        return False
    return not (set(uses) & LAND_DEVELOPMENT_USES)


def _existing_income_producing(ctx: RuleContext, credit_request_id: str, collateral_ids: list[str]) -> bool:
    if not any(
        ctx.fact("collateral", collateral_id, "income_producing", default=None) == "Y"
        for collateral_id in collateral_ids
    ):
        return False
    return ctx.fact("credit_request", credit_request_id, "cash_flow_supports_permanent_financing", default=None) == "Y"


@implements("040", "146")
def _contributed_capital_pct(ctx: RuleContext, credit_request_id: str) -> Decimal | None:
    """The contributed capital as a percent of the as-completed value, or None when it can not be computed."""
    capital = ctx.fact("credit_request", credit_request_id, "borrower_contributed_capital", default=None)
    value = ctx.fact("credit_request", credit_request_id, "as_completed_value", default=None)
    if capital is None or value is None or value <= 0:
        return None
    return capital * 100 / value


def _contributed_capital_exclusion(ctx: RuleContext, credit_request_id: str, capital_pct: Decimal | None) -> bool:
    if ctx.fact("credit_request", credit_request_id, "ltv_within_supervisory_limit", default=None) != "Y":
        return False
    if capital_pct is None or capital_pct < ctx.param("hvcre_contributed_capital_pct"):
        return False
    if ctx.fact("credit_request", credit_request_id, "contribution_before_first_advance", default=None) != "Y":
        return False
    return ctx.fact("credit_request", credit_request_id, "capital_retention_required_by_contract", default=None) == "Y"


def _details(
    exclusion: str,
    transaction_date: date,
    *,
    capital_pct: Decimal | None = None,
    risk_weight: Decimal | None = None,
) -> dict[str, str]:
    return {
        "exclusion": exclusion,
        "risk_weight_pct": "" if risk_weight is None else str(risk_weight),
        "contributed_capital_pct": "" if capital_pct is None else str(capital_pct),
        "transaction_date": transaction_date.isoformat(),
    }


def _not_hvcre(exclusion: str, transaction_date: date, rationale: str, *, capital_pct: Decimal | None = None) -> Result:
    return Result(
        NOT_HVCRE,
        details=_details(exclusion, transaction_date, capital_pct=capital_pct),
        rationale=rationale,
        cites=CITES,
    )
