"""AR-16 Flood (specification Part II, section 5; requirements 151 to 165).

| Condition                                                                    | Outcome                          |
| The collateral has no building and no mobile home on a permanent foundation  | no_structure                     |
| A structure exists and no flood determination is on file                     | determination_required           |
| The structure is not in a special flood hazard area (SFHA)                   | not_in_sfha                      |
| In an SFHA, and the community does not take part in the NFIP                 | in_sfha_no_nfip (notice only)    |
| In an SFHA, the community takes part, and an exemption applies               | exempt (notice only)             |
| In an SFHA, the community takes part, and no exemption applies               | designated_loan                  |

Exemptions (first match): state-owned property under approved self-insurance; a small loan (amount and term at or
below the parameters); each structure is detached from the primary residence and is not residential.

Required coverage: sum the NFIP limits of the buildings that need coverage, up to the loan amount.
When the institution caps coverage at insurable value (OI-05), apply the cap to each building.

Escrow of premiums: required for a designated loan on residential improved real estate (AR-02) or on a manufactured
home, unless (first match): business or agricultural purpose (AR-01); a subordinate lien with adequate senior
coverage; a policy that an association pays; a home equity line; a term of 12 months or less.

A private policy and its acceptance are checked at the closing gate, not here.

Subject: a collateral link. Reads: `has_structure`, `collateral_type`, `residential_units`, `state_owned_self_insured`
and `association_paid_flood_policy` of the collateral; `residential_use`, `detached_from_primary_residence` and
`insurable_value` of its structures; `determination_date`, `in_sfha` and `community_participates` of the latest flood
determination; the loan amount, `term_months` and `home_equity_line` of the credit request; `lien_position` and
`senior_lien_flood_coverage_adequate` of the link; the AR-01 and AR-02 results; the flood parameters and the NFIP
limit of the year of `ctx.as_of`.
"""

from datetime import date
from decimal import Decimal
from typing import Any

from los.rules.base import INDETERMINATE, Result, RuleContext, rule
from los.spec import implements

NO_STRUCTURE = "no_structure"
DETERMINATION_REQUIRED = "determination_required"
NOT_IN_SFHA = "not_in_sfha"
IN_SFHA_NO_NFIP = "in_sfha_no_nfip"
DESIGNATED_LOAN = "designated_loan"
EXEMPT = "exempt"
OUTCOMES = (
    NO_STRUCTURE,
    DETERMINATION_REQUIRED,
    NOT_IN_SFHA,
    IN_SFHA_NO_NFIP,
    DESIGNATED_LOAN,
    EXEMPT,
    INDETERMINATE,
)

CITES = ("12 CFR 614.4930", "12 CFR 614.4932", "12 CFR 614.4935", "12 CFR 614.4940", "12 CFR 614.4955")
NON_CONSUMER_PURPOSES = ("agricultural", "business_commercial")
CENT = Decimal("0.01")  # Money has exactly 2 places (specification 0.3).
NON_RESIDENTIAL_BUILDING = "non_residential_building"


def _details(**values: Any) -> dict[str, Any]:
    """Give every key that gates, screens and reports read, so that no key is ever absent."""
    details: dict[str, Any] = {
        "required_coverage": "",
        "notice_required": False,
        "escrow_required": False,
        "escrow_exception": "",
        "exemption": "",
        "nfip_limit_key": "",
        "flood_determination_id": "",
    }
    details.update(values)
    return details


def _latest_determination(ctx: RuleContext, collateral_id: str) -> str | None:
    """Return the flood determination with the latest date, or None when there is none."""
    determination_ids = ctx.children("collateral", collateral_id, "flood_determination")
    if len(determination_ids) <= 1:
        # One form needs no comparison, so the rule does not need its date.
        return determination_ids[0] if determination_ids else None
    latest_id, latest_date = None, None
    for determination_id in determination_ids:
        day = ctx.fact("flood_determination", determination_id, "determination_date")
        # On a tie, the later row in the stable order wins.
        if latest_date is None or day >= latest_date:
            latest_id, latest_date = determination_id, day
    return latest_id


def latest_determination_id(dated: list[tuple[str, Any]]) -> str | None:
    """Return the ID with the latest date from `(ID, determination date)` pairs in ID order, or None.

    The engine and the notices use this to find the form that holds the results of the rule. It never stops for a
    date that is not known: such a form counts as the earliest. On a tie, the later pair wins.
    """
    if not dated:
        return None
    ranked = [
        (isinstance(day, date), day if isinstance(day, date) else date.min, i) for i, (_, day) in enumerate(dated)
    ]
    return dated[max(ranked)[2]][0]


def _loan_amount(ctx: RuleContext, credit_request_id: str) -> Decimal:
    """The first of note, commitment, approved and requested amount that has a fact (architecture section 9)."""
    amount = ctx.fact("credit_request", credit_request_id, "note_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "commitment_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "approved_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "requested_amount")
    return amount


def _detached_non_residential(ctx: RuleContext, structure_id: str) -> bool:
    if ctx.fact("structure", structure_id, "residential_use") != "N":
        return False
    return ctx.fact("structure", structure_id, "detached_from_primary_residence") == "Y"


def _exemption(ctx: RuleContext, collateral_id: str, credit_request_id: str, loan_amount: Decimal) -> str:
    """Return the name of the first exemption that applies (12 CFR 614.4932), or an empty text."""
    if ctx.fact("collateral", collateral_id, "state_owned_self_insured", default=False):
        return "state_owned_self_insured"
    if loan_amount <= ctx.param("flood_small_loan_amount"):
        term_months = ctx.fact("credit_request", credit_request_id, "term_months")
        if term_months <= ctx.param("flood_small_loan_term_months"):
            return "small_loan"
    return ""


def _nfip_limit_key(units: int) -> str:
    """Choose the NFIP property type. The key names give the unit ranges of the FEMA table."""
    if 1 <= units <= 4:
        return "residential_1_4_building"
    if units >= 5:
        return "other_residential_building"
    return NON_RESIDENTIAL_BUILDING


def _building_coverage(ctx: RuleContext, collateral_id: str, loan_amount: Decimal) -> tuple[Decimal, str]:
    """Return coverage for one collateral link and the distinct NFIP property types."""
    # Structure rows share the collateral's units and determination (f02-review-rules-fca-flood-building-data).
    units = ctx.fact("collateral", collateral_id, "residential_units")
    structure_ids = ctx.children("collateral", collateral_id, "structure")
    covered = [sid for sid in structure_ids if units == 0 or not _detached_non_residential(ctx, sid)]
    if structure_ids and not covered:
        return Decimal(0), ""
    cap = ctx.param("flood_cap_at_insurable_value")
    total = Decimal(0)
    keys: set[str] = set()
    # With no structure records, use the property type without an insurable value cap.
    for sid in covered or [None]:
        key = _nfip_limit_key(units)
        if sid is not None and ctx.fact("structure", sid, "residential_use") == "N":
            key = NON_RESIDENTIAL_BUILDING
        keys.add(key)
        limit = ctx.param(f"nfip_limit.{ctx.as_of.year}.{key}")  # check_rule_reads: ignore (annual table)
        if cap and sid is not None:
            limit = min(limit, ctx.fact("structure", sid, "insurable_value"))
        total += limit
    return min(total, loan_amount), ",".join(sorted(keys))


def _residential_or_mobile_home(ctx: RuleContext, collateral_id: str) -> bool | None:
    """True or False when known. None when AR-02 did not decide and the collateral type does not decide."""
    dwelling = ctx.outcome("AR-02", collateral_id)
    flag = None if dwelling.outcome == INDETERMINATE else dwelling.details.get("residential_improved_real_estate_flood")
    if flag is True:
        return True
    if ctx.fact("collateral", collateral_id, "collateral_type") == "manufactured_home":
        return True
    if flag is False:
        return False
    return None


def _escrow(
    ctx: RuleContext, collateral_link_id: str, collateral_id: str, credit_request_id: str
) -> tuple[bool, str, str]:
    """Return (escrow required, exception, missing reference). The reference is set only when the answer is open."""
    covered = _residential_or_mobile_home(ctx, collateral_id)
    if covered is False:
        return False, "", ""
    purpose = ctx.outcome("AR-01", credit_request_id).outcome
    # An undecided purpose can not claim the exception. The rule tries the other exceptions first.
    if purpose in NON_CONSUMER_PURPOSES:
        return False, "business_or_agricultural_purpose", ""
    if (
        ctx.fact("collateral_link", collateral_link_id, "lien_position") > 1
        and ctx.fact("collateral_link", collateral_link_id, "senior_lien_flood_coverage_adequate") == "Y"
    ):
        return False, "subordinate_lien_senior_coverage", ""
    if ctx.fact("collateral", collateral_id, "association_paid_flood_policy", default=False):
        return False, "association_policy", ""
    if ctx.fact("credit_request", credit_request_id, "home_equity_line", default=False):
        return False, "home_equity_line", ""
    # The nonperforming-loan exception is not tested: an origination never makes a nonperforming loan.
    # The 12-month escrow term uses the parameter of the small-loan exemption; both are 12 months in the text.
    if ctx.fact("credit_request", credit_request_id, "term_months") <= ctx.param("flood_small_loan_term_months"):
        return False, "term_12_months_or_less", ""
    if covered is None:
        return True, "", f"determination:AR-02:{collateral_id}"
    if purpose == INDETERMINATE:
        return True, "", f"determination:AR-01:{credit_request_id}"
    return True, "", ""


@rule("AR-16", subject="collateral_link", depends_on=("AR-01", "AR-02"), outcomes=OUTCOMES)
@implements("AR-16", "151", "156", "157", "159", "160", "164")
def flood(ctx: RuleContext, collateral_link_id: str) -> Result:
    collateral_id = ctx.parent("collateral_link", collateral_link_id, "collateral")

    # 1. Each building or mobile home needs a completed determination form, wherever the property is.
    if ctx.fact("collateral", collateral_id, "has_structure") == "N":
        return Result(
            NO_STRUCTURE,
            details=_details(),
            rationale="The collateral has no building and no mobile home, so the flood rules do not apply.",
            cites=CITES,
        )
    determination_id = _latest_determination(ctx, collateral_id)
    if determination_id is None:
        return Result(
            DETERMINATION_REQUIRED,
            details=_details(),
            rationale="The collateral has a structure and no flood determination is on file. "
            "Get a completed Standard Flood Hazard Determination Form before the loan is made.",
            cites=CITES,
        )

    # 2. A designated loan: the structure is in an SFHA and the community takes part in the NFIP.
    if ctx.fact("flood_determination", determination_id, "in_sfha") == "N":
        return Result(
            NOT_IN_SFHA,
            details=_details(flood_determination_id=determination_id),
            rationale="The structure is not in a special flood hazard area, so flood insurance is not required.",
            cites=CITES,
        )
    if ctx.fact("flood_determination", determination_id, "community_participates") == "N":
        return Result(
            IN_SFHA_NO_NFIP,
            details=_details(notice_required=True, flood_determination_id=determination_id),
            rationale="The structure is in a special flood hazard area, but the community does not take part in "
            "the NFIP. Send the flood notice; no insurance is required.",
            cites=CITES,
        )

    # 3. Exemptions from the insurance requirement.
    credit_request_id = ctx.parent("collateral_link", collateral_link_id, "credit_request")
    loan_amount = _loan_amount(ctx, credit_request_id)
    exemption = _exemption(ctx, collateral_id, credit_request_id, loan_amount)
    if not exemption:
        required, limit_key = _building_coverage(ctx, collateral_id, loan_amount)
        if not limit_key:
            exemption = "detached_non_residential_structure"
    if exemption:
        return Result(
            EXEMPT,
            details=_details(notice_required=True, exemption=exemption, flood_determination_id=determination_id),
            rationale=f"The structure is in a special flood hazard area, but the exemption {exemption} applies. "
            "Send the flood notice; no insurance is required.",
            cites=CITES,
        )

    # 4. Each covered building contributes its own limit.
    required_text = str(required.quantize(CENT))

    # 7. Escrow of the flood premiums.
    escrow_required, escrow_exception, missing = _escrow(ctx, collateral_link_id, collateral_id, credit_request_id)
    details = _details(
        required_coverage=required_text,
        notice_required=True,
        escrow_required=escrow_required,
        escrow_exception=escrow_exception,
        nfip_limit_key=limit_key,
        flood_determination_id=determination_id,
    )
    if missing:
        # Escrow stays required (the more restrictive reading) until the earlier rule decides.
        return Result(
            INDETERMINATE,
            details=details,
            rationale=f"The loan is a designated loan with required coverage of {required_text}, but the rule "
            f"cannot decide the flood escrow: {missing} is not decided.",
            cites=CITES,
            missing_facts=(missing,),
        )
    escrow_text = (
        "Escrow of the premiums is required."
        if escrow_required
        else f"Escrow is not required ({escrow_exception or 'not residential property or a mobile home'})."
    )
    return Result(
        DESIGNATED_LOAN,
        details=details,
        rationale=f"The structure is in a special flood hazard area and the community takes part in the NFIP. "
        f"Flood insurance of at least {required_text} must be in force before the loan is made. {escrow_text}",
        cites=CITES,
    )
