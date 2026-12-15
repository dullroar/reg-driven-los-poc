"""AR-13 Collateral evaluation type (specification Part II, section 5; 12 CFR 614.4260, 614.4265).

| Condition                                                        | Outcome                          |
| The collateral is not real estate                                | not_real_estate                  |
| The transaction value is over the certified threshold            | appraisal_certified              |
| The value is over the licensed threshold, up to the certified    | appraisal_licensed_or_certified  |
| The value is at or below the licensed threshold                  | valuation                        |
| An exemption of 12 CFR 614.4260(c) applies                       | valuation, with the basis        |
| AR-05 requires an HPML appraisal of this collateral              | at least appraisal_licensed_or_certified |

The stricter requirement wins (AR-05 over AR-13). When the value is over the licensed threshold and the
primary repayment source depends on the sale or the rental of real estate, the income and debt-servicing
capacity of the property must be documented (12 CFR 614.4265(c)).

Subject: a collateral link. Reads: `collateral_type` and `attached_to_real_property` of the collateral;
`taken_in_abundance_of_caution` and `appraisal_exemption_claimed` of the link; `transaction_value` (else the
loan amount) of the credit request; `rank`, `depends_on_collateral_sale` and `depends_on_real_estate_rental`
of the rank 1 repayment source; the AR-01 outcome and the AR-05 result of the credit request; the parameters
`fca_appraisal_certified_threshold`, `fca_appraisal_licensed_threshold`, `fca_business_loan_appraisal_exemption`.
"""

from decimal import Decimal, InvalidOperation

from los.rules.ar13_income_capacity import income_capacity_duty
from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.spec import implements

APPRAISAL_CERTIFIED = "appraisal_certified"
APPRAISAL_LICENSED_OR_CERTIFIED = "appraisal_licensed_or_certified"
VALUATION = "valuation"
NOT_REAL_ESTATE = "not_real_estate"
OUTCOMES = (APPRAISAL_CERTIFIED, APPRAISAL_LICENSED_OR_CERTIFIED, VALUATION, NOT_REAL_ESTATE, INDETERMINATE)

# Collateral types that are always real property. A manufactured home is real property only when it is
# attached to the land. "other" is not on the list: see the notes of step b13.
REAL_ESTATE_TYPES = ("farm_real_estate", "dwelling_1_4", "multifamily", "commercial_real_estate", "unimproved_land")
DWELLING_TYPES = ("dwelling_1_4", "manufactured_home")

BUSINESS_LOAN = "business_loan_not_real_estate_dependent"
ABUNDANCE_OF_CAUTION = "abundance_of_caution"
# These claims rest on documents in the file that no fact describes. The rule accepts them as claimed.
LIEN_NOT_REQUIRED = "lien_not_required_other_reasons"
CLAIMS_TAKEN_AS_STATED = ("subsequent_transaction", "us_agency_guaranteed")

CITES = ("12 CFR 614.4240(e)", "12 CFR 614.4260(b)", "12 CFR 614.4260(c)", "12 CFR 614.4265(c)", "12 CFR 1026.35(c)(3)")


@rule("AR-13", subject="collateral_link", depends_on=("AR-01", "AR-05"), version="2", outcomes=OUTCOMES)
@implements("AR-13", "016", "053")
def collateral_evaluation_type(ctx: RuleContext, collateral_link_id: str) -> Result:
    collateral_id = ctx.parent("collateral_link", collateral_link_id, "collateral")
    credit_request_id = ctx.parent("collateral_link", collateral_link_id, "credit_request")
    collateral_type = ctx.fact("collateral", collateral_id, "collateral_type")

    # An HPML can make the requirement stricter for a dwelling. Without the AR-05 result the rule can not
    # know the strictest requirement, so it does not decide (DT-1).
    if collateral_type in DWELLING_TYPES and ctx.outcome("AR-05", credit_request_id).outcome == INDETERMINATE:
        return Result(
            INDETERMINATE,
            rationale="The collateral is a dwelling and the HPML rule (AR-05) did not decide.",
            missing_facts=(f"determination:AR-05:{credit_request_id}",),
        )

    if not _is_real_estate(ctx, collateral_id, collateral_type):
        return Result(
            NOT_REAL_ESTATE,
            details=_details("", "", False, False, False),
            rationale=f"The collateral ({collateral_type}) is not real estate, so the appraisal rules do not apply.",
            cites=("12 CFR 614.4260(b)",),
        )

    if ctx.binding_status() != "legacy":
        adoption = ctx.policy_adoption(
            "lender.d08.minimum_information_program", unit="none", selector="event_date", value_type="text"
        )
        matched = ctx.binding_status() == "matched" and ctx.matched_release() == adoption.bundle_id
        if not matched or (
            adoption.status != "before_adoption"
            and (
                adoption.status != "active"
                or adoption.selected is None
                or adoption.selected.value != "not offered"
                or adoption.selected.bundle_id != ctx.matched_release()
            )
        ):
            raise MissingFact("setting", "lender.d08.minimum_information_program", "verified_dated_row")

    value = _transaction_value(ctx, credit_request_id)
    selected = None
    business_limit = None
    if ctx.binding_status() != "legacy":
        selected = ctx.setting("cev.fca.appraisal_thresholds", unit="none", selector="event_date", value_type="object")
        if selected is None or ctx.binding_status() != "matched" or ctx.matched_release() != selected.bundle_id:
            raise MissingFact("setting", "cev.fca.appraisal_thresholds", "verified_dated_row")
        try:
            data = selected.value
            if data["operator_for_appraiser_requirement"] != "gt" or data["business_loan_operator"] != "le":
                raise ValueError("unsupported threshold operators")
            licensed = Decimal(data["licensed_above_usd"])
            certified = Decimal(data["certified_above_usd"])
            business_limit = Decimal(data["business_loan_max_usd"])
            if not all(x.is_finite() and x >= 0 for x in (licensed, certified, business_limit)) or certified < licensed:
                raise ValueError("invalid threshold")
        except (KeyError, TypeError, ValueError, InvalidOperation):
            raise MissingFact("setting", "cev.fca.appraisal_thresholds", "validated_value") from None
    else:
        licensed = ctx.param("fca_appraisal_licensed_threshold")
        certified = ctx.param("fca_appraisal_certified_threshold")
    if value > certified:
        outcome = APPRAISAL_CERTIFIED
    elif value > licensed:
        outcome = APPRAISAL_LICENSED_OR_CERTIFIED
    else:
        outcome = VALUATION

    income_threshold = licensed
    if selected is not None:
        income_setting = ctx.setting(
            "cev.fca.income_capacity_threshold", unit="USD", selector="event_date", value_type="decimal"
        )
        if (
            income_setting is None
            or ctx.binding_status() != "matched"
            or income_setting.bundle_id != ctx.matched_release()
            or not isinstance(income_setting.value, Decimal)
            or not income_setting.value.is_finite()
            or income_setting.value < 0
        ):
            raise MissingFact("setting", "cev.fca.income_capacity_threshold", "verified_dated_row")
        income_threshold = income_setting.value
    income_documentation, income_reason, income_missing = income_capacity_duty(
        ctx, collateral_link_id, applicable=value > income_threshold
    )

    exemption_basis = ""
    exemption_reason = ""
    exemption_missing: tuple[str, ...] = ()
    if outcome != VALUATION:
        try:
            exemption_basis, exemption_reason, exemption_missing = _exemption_basis(
                ctx, collateral_link_id, credit_request_id, value, business_limit=business_limit
            )
        except MissingFact as error:
            hpml = ctx.outcome("AR-05", credit_request_id).details
            hpml_applies = (
                hpml.get("appraisal_required") is True and hpml.get("principal_dwelling_collateral_id") == collateral_id
            )
            return Result(
                INDETERMINATE,
                details=_details(
                    str(value),
                    "",
                    hpml_applies,
                    hpml_applies and hpml.get("second_appraisal_required") is True,
                    income_documentation,
                    income_reason,
                    "The claimed appraisal exemption needs more evidence.",
                ),
                rationale="The claimed appraisal exemption needs more evidence.",
                cites=CITES,
                missing_facts=tuple(dict.fromkeys((*income_missing, error.reference))),
            )
        if exemption_basis:
            outcome = VALUATION

    hpml = ctx.outcome("AR-05", credit_request_id).details
    if (
        hpml.get("principal_dwelling_collateral_id") == collateral_id
        and "appraisal_required" in hpml
        and (hpml["appraisal_required"] is None or str(hpml["appraisal_required"]).lower() == "unknown")
    ):
        return Result(
            INDETERMINATE,
            rationale="The HPML first appraisal requirement is not decided for this collateral.",
            missing_facts=(f"determination:AR-05:{credit_request_id}:appraisal_required",),
        )
    hpml_applies = (
        hpml.get("appraisal_required") is True and hpml.get("principal_dwelling_collateral_id") == collateral_id
    )
    second_appraisal = hpml_applies and hpml.get("second_appraisal_required") is True
    raised_by_hpml = hpml_applies and outcome == VALUATION
    if raised_by_hpml:
        outcome = APPRAISAL_LICENSED_OR_CERTIFIED

    text = _requirement_text(outcome, value, licensed, certified, exemption_basis, raised_by_hpml)
    if exemption_reason:
        text += " " + exemption_reason
    extras = []
    if hpml_applies and not raised_by_hpml:
        extras.append("an interior visit (HPML rule)")
    if second_appraisal:
        extras.append("a second appraisal by a different appraiser (HPML rule)")
    if income_documentation is True:
        extras.append("documentation of the income and debt-servicing capacity of the property")
    if extras:
        text += " Also required: " + " and ".join(extras) + "."

    details = _details(
        str(value),
        exemption_basis,
        hpml_applies,
        second_appraisal,
        income_documentation,
        income_reason,
        exemption_reason,
    )
    if selected is not None:
        board = ctx.setting("policy.native.cev_board_adoption", unit="none", selector="event_date", value_type="object")
        if (
            board is not None
            and ctx.binding_status() == "matched"
            and board.bundle_id == ctx.matched_release()
            and board.authority_class == "synthetic_demo_profile"
            and board.value == {"record_id": "BRD-2026-CEV-01", "synthetic_demo_profile": True}
        ):
            details["board_adoption"] = {
                "record_id": board.value["record_id"],
                "row_id": board.row_id,
                "bundle_id": board.bundle_id,
                "as_of": board.as_of,
                "authority_class": board.authority_class,
                "source": board.source,
                "source_url": board.source_url,
                "verified_snapshot_date": board.verified_snapshot_date,
                "extrapolation_method": board.extrapolation_method,
                "counsel_review_required_before_production": board.counsel_review_required_before_production,
            }
        else:
            details["board_adoption"] = {"status": "review"}
        details["setting_evidence"] = {
            "key": selected.key,
            "row_id": selected.row_id,
            "bundle_id": selected.bundle_id,
            "as_of": selected.as_of,
            "source": selected.source,
        }
    return Result(
        outcome,
        details=details,
        rationale=text,
        cites=CITES,
        missing_facts=tuple(dict.fromkeys((*income_missing, *exemption_missing))),
    )


def _is_real_estate(ctx: RuleContext, collateral_id: str, collateral_type: str) -> bool:
    if collateral_type in REAL_ESTATE_TYPES:
        return True
    if collateral_type == "manufactured_home":
        return ctx.fact("collateral", collateral_id, "attached_to_real_property") == "Y"
    return False


def _transaction_value(ctx: RuleContext, credit_request_id: str) -> Decimal:
    """Return the transaction value, else the loan amount (architecture section 9)."""
    value = ctx.fact("credit_request", credit_request_id, "transaction_value", default=None)
    if value is None:
        value = ctx.fact("credit_request", credit_request_id, "note_amount", default=None)
    if value is None:
        value = ctx.fact("credit_request", credit_request_id, "commitment_amount", default=None)
    if value is None:
        value = ctx.fact("credit_request", credit_request_id, "approved_amount", default=None)
    if value is None:
        value = ctx.fact("credit_request", credit_request_id, "requested_amount")
    return value


def _rank_one_source(ctx: RuleContext, credit_request_id: str) -> str:
    found = []
    for source_id in ctx.children("credit_request", credit_request_id, "repayment_source"):
        if ctx.fact("repayment_source", source_id, "rank") == 1:
            found.append(source_id)
    if len(found) == 1:
        return found[0]
    raise MissingFact(
        "credit_request",
        credit_request_id,
        "child:repayment_source:rank_1" if not found else "child:repayment_source:unique_rank_1",
    )


def _exemption_basis(
    ctx: RuleContext, collateral_link_id: str, credit_request_id: str, value: Decimal, *, business_limit=None
) -> tuple[str, str, tuple[str, ...]]:
    """Return the 12 CFR 614.4260(c) exemption that applies, or an empty text."""
    claim = ctx.fact("collateral_link", collateral_link_id, "appraisal_exemption_claimed", default=None)
    if claim == BUSINESS_LOAN:
        if value > (
            business_limit if business_limit is not None else ctx.param("fca_business_loan_appraisal_exemption")
        ):
            return "", "The transaction exceeds the business-loan exemption limit.", ()
        proof = ctx.fact("credit_request", credit_request_id, "fca_business_loan_evidence", default=None)
        if (
            isinstance(proof, dict)
            and proof.get("category") == "not_business"
            and isinstance(proof.get("reference"), str)
            and proof["reference"].strip()
        ):
            return "", "The recorded FCA category is not a business loan.", ()
        if (
            not isinstance(proof, dict)
            or proof.get("category") not in ("business_entity", "farming_individual")
            or not isinstance(proof.get("reference"), str)
            or not proof["reference"].strip()
        ):
            return (
                "",
                "The FCA business-loan category is not established; review the claim.",
                (f"credit_request:{credit_request_id}:fca_business_loan_evidence",),
            )
        source_id = _rank_one_source(ctx, credit_request_id)
        sale = ctx.fact("repayment_source", source_id, "depends_on_real_estate_sale", default=None)
        rental = ctx.fact("repayment_source", source_id, "depends_on_real_estate_rental", default=None)
        if sale == "Y":
            return "", "The principal repayment source depends on real estate sale.", ()
        cash_rental = ctx.fact("repayment_source", source_id, "depends_on_cash_rental_of_real_estate", default=None)
        if cash_rental is None and rental == "N":
            cash_rental = "N"
        if cash_rental == "Y":
            return "", "The principal repayment source depends on cash rental of real estate.", ()
        if sale != "N":
            raise MissingFact("repayment_source", source_id, "depends_on_real_estate_sale")
        if cash_rental != "N":
            raise MissingFact("repayment_source", source_id, "depends_on_cash_rental_of_real_estate")
        return BUSINESS_LOAN, "", ()
    if claim == ABUNDANCE_OF_CAUTION:
        taken = ctx.fact("collateral_link", collateral_link_id, "taken_in_abundance_of_caution", default=False)
        if taken is not True:
            return "", "", ()
        proof = ctx.fact("collateral_link", collateral_link_id, "abundance_of_caution_assessment", default=None)
        keys = ("five_factors_support_without_property", "decision_based_on_other_support")
        if isinstance(proof, dict) and any(proof.get(key) is False for key in keys):
            return "", "The independent support assessment does not establish the exemption.", ()
        if (
            not isinstance(proof, dict)
            or not isinstance(proof.get("reference"), str)
            or not proof["reference"].strip()
            or any(proof.get(key) is not True for key in keys)
        ):
            return (
                "",
                "The independent support assessment needs review.",
                (f"collateral_link:{collateral_link_id}:abundance_of_caution_assessment",),
            )
        return ABUNDANCE_OF_CAUTION, "", ()
    if claim == LIEN_NOT_REQUIRED:
        return (
            (claim if ctx.fact("collateral_link", collateral_link_id, "statutorily_required_lien") is False else ""),
            "",
            (),
        )
    if claim in CLAIMS_TAKEN_AS_STATED:
        return claim, "", ()
    # A claim of the business-loan exemption that fails the test above gives no exemption.
    return "", "", ()


def _requirement_text(
    outcome: str, value: Decimal, licensed: Decimal, certified: Decimal, basis: str, raised_by_hpml: bool
) -> str:
    if raised_by_hpml:
        return (
            "The loan is a higher-priced mortgage loan secured by this dwelling, so a state licensed or certified "
            "appraiser must appraise it with an interior visit."
        )
    if basis:
        return (
            f"The exemption {basis} of 12 CFR 614.4260(c) applies, so a valuation by a qualified evaluator is enough."
        )
    if outcome == APPRAISAL_CERTIFIED:
        return f"The transaction value {value} is over {certified}, so a state certified appraiser must appraise it."
    if outcome == APPRAISAL_LICENSED_OR_CERTIFIED:
        return (
            f"The transaction value {value} is over {licensed} and not over {certified}, so a state licensed or "
            "certified appraiser must appraise it."
        )
    return f"The transaction value {value} is not over {licensed}, so a valuation by a qualified evaluator is enough."


def _details(
    value: str,
    basis: str,
    hpml_applies: bool,
    second: bool,
    income: bool | None,
    income_reason: str = "",
    exemption_reason: str = "",
) -> dict[str, object]:
    return {
        "transaction_value": value,
        "exemption_basis": basis,
        "hpml_appraisal_applies": hpml_applies,
        "interior_visit_required": hpml_applies,
        "second_appraisal_required": second,
        "income_capacity_documentation_required": income,
        "income_capacity_documentation_reason": income_reason,
        "business_loan_exemption_reason": exemption_reason,
    }
