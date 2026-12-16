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

Reclassification (150) uses a later authorized event supported by substantial completion and sufficient
observed property cash flow. Evaluation alone cannot record that event.
"""

from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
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

# These unit counts identify the 1-4 family property type.
MIN_RESIDENTIAL_UNITS = 1
MAX_RESIDENTIAL_UNITS = 4

LAND_DEVELOPMENT_USES = {"construct_farm_improvements", "develop_land"}

CITES = ("12 CFR 628.2 (definition of high volatility commercial real estate exposure)", "12 CFR 628.32(j)")


@rule("AR-19", subject="credit_request", depends_on=("AR-01",), outcomes=OUTCOMES, version="2")
@implements("AR-19", "137", "138", "139", "140", "141", "142", "148", "149")
def hvcre(ctx: RuleContext, credit_request_id: str) -> Result:
    reclassified = _reclassification(ctx, credit_request_id)
    if reclassified is not None:
        return reclassified
    if ctx.binding_status() == "legacy":
        return _hvcre_assessment(ctx, credit_request_id)
    transaction, date_basis = _transaction_date(ctx, credit_request_id)
    selection_date = transaction if transaction is not None else ctx.as_of
    _d25_policy(ctx, "date_scope_review", "review exact-day interpretation", selection_date)
    adoption = ctx.setting(
        "lender.d25.guidance_adoption_date",
        unit="none",
        selector="origination_date",
        value_type="text",
        as_of=selection_date,
    )
    guidance = ctx.setting(
        "hvcre.fca.implementation_guidance",
        unit="none",
        selector="origination_date",
        value_type="object",
        as_of=selection_date,
    )
    definition = ctx.setting(
        "hvcre.definition.conditions", unit="none", selector="event_date", value_type="object", as_of=selection_date
    )
    # This is informational only: a checked later implementation record does
    # not decide the status of an earlier exposure or a material change.
    implementation_day = date(2026, 1, 1)
    if (
        transaction is not None
        and date(2025, 1, 1) <= transaction < implementation_day
        and definition is not None
        and not adoption
        and not guidance
        and ctx.binding_status() == "matched"
        and definition.bundle_id == ctx.matched_release()
    ):
        future_guidance = ctx.setting(
            "hvcre.fca.implementation_guidance",
            unit="none",
            selector="origination_date",
            value_type="object",
            as_of=implementation_day,
        )
        future_adoption = ctx.setting(
            "lender.d25.guidance_adoption_date",
            unit="none",
            selector="origination_date",
            value_type="text",
            as_of=implementation_day,
        )
        if (
            isinstance(definition.value, dict)
            and definition.value.get("origination_exclusion_before") == "2025-01-01"
            and future_guidance is not None
            and future_adoption is not None
            and future_guidance.bundle_id == future_adoption.bundle_id == ctx.matched_release()
            and isinstance(future_guidance.value, dict)
            and future_guidance.value.get("implementation_date") == "2026-01-01"
            and future_adoption.value == "2026-01-01"
        ):
            return Result(
                INDETERMINATE,
                details={
                    "rule_effective_date": "2025-01-01",
                    "fca_implementation_date": "2026-01-01",
                    "applicability": "review_required",
                    "origination_date_basis": date_basis,
                    "setting_evidence": [
                        {
                            "key": row.key,
                            "row_id": row.row_id,
                            "bundle_id": row.bundle_id,
                            "as_of": row.as_of,
                            "source": row.source,
                        }
                        for row in (definition, future_guidance, future_adoption)
                    ],
                },
                rationale="The verified rule and later implementation dates do not establish this exposure's status.",
                cites=CITES,
                missing_facts=("setting:hvcre:verified_dated_guidance_and_definition",),
            )
    if (
        not adoption
        or not guidance
        or not definition
        or ctx.binding_status() != "matched"
        or any(x.bundle_id != ctx.matched_release() for x in (adoption, guidance, definition))
    ):
        raise MissingFact("setting", "hvcre", "verified_dated_guidance_and_definition")
    try:
        adoption_date = date.fromisoformat(adoption.value)
        if guidance.value["implementation_date"] != adoption.value or selection_date < adoption_date:
            raise ValueError("pre-implementation date needs review")
        values = definition.value
        if (
            values["small_loan_operator"] != "lt"
            or values["dwelling_share_operator"] != "ge"
            or values["contributed_capital_operator"] != "ge"
        ):
            raise ValueError("unsupported definition")
    except (KeyError, TypeError, ValueError):
        raise MissingFact("setting", "hvcre", "scope_and_implementation_date") from None
    result = _hvcre_assessment(ctx, credit_request_id, definition=values, transaction_date=selection_date)
    if transaction is None and not (
        result.outcome == NOT_HVCRE and result.details.get("exclusion") == CONTRIBUTED_CAPITAL
    ):
        raise MissingFact("credit_request", credit_request_id, "origination_date")
    details = {**result.details, "setting_evidence": [], "origination_date_basis": date_basis}
    if transaction is None:
        details.pop("transaction_date", None)
        details["origination_date_review"] = "review_required"
        details["origination_date_missing"] = f"credit_request:{credit_request_id}:origination_date"
        details["candidate_terms_relationship"] = "review_required"
        details["ltv_evidence_basis"] = "documented_candidate_not_final_origination"
    evidence = [
        {"key": x.key, "row_id": x.row_id, "bundle_id": x.bundle_id, "as_of": x.as_of, "source": x.source}
        for x in ctx.setting_reads
    ]
    return Result(
        result.outcome,
        details={**details, "setting_evidence": evidence},
        rationale=result.rationale,
        cites=result.cites,
        missing_facts=result.missing_facts,
    )


def _d25_policy(ctx: RuleContext, suffix: str, expected: str, day: date) -> None:
    key = "lender.d25." + suffix
    adoption = ctx.policy_adoption(key, unit="none", selector="origination_date", value_type="text", as_of=day)
    if adoption.bundle_id != ctx.matched_release():
        raise MissingFact("setting", key, "verified_dated_policy")
    if adoption.status == "before_adoption":
        return
    row = adoption.selected
    if adoption.status != "active" or row is None or row.bundle_id != adoption.bundle_id or row.value != expected:
        raise MissingFact("setting", key, "verified_dated_policy")


def _transaction_date(ctx: RuleContext, request: str) -> tuple[date | None, str]:
    loans = ctx.children("credit_request", request, "loan")
    actual_dates = set()
    missing_actual = False
    for loan in loans:
        actual = ctx.fact("loan", loan, "consummated_at", default=None)
        if actual is None:
            missing_actual = True
            continue
        if not isinstance(actual, datetime) or actual.tzinfo is None or actual.utcoffset() is None:
            raise MissingFact("loan", loan, "consummated_at")
        actual_dates.add(actual.astimezone(ZoneInfo(INSTITUTION_ZONE)).date())
    if len(actual_dates) > 1 or (actual_dates and any(day > ctx.as_of for day in actual_dates)):
        raise MissingFact("credit_request", request, "consistent_origination_date")
    if actual_dates:
        if missing_actual:
            raise MissingFact("credit_request", request, "consistent_origination_date")
        return actual_dates.pop(), "actual_consummation"
    if len(loans) > 1:
        raise MissingFact("credit_request", request, "consistent_origination_date")
    planned = ctx.fact("credit_request", request, "expected_closing_date", default=None)
    if planned is not None:
        if type(planned) is not date:
            raise MissingFact("credit_request", request, "expected_closing_date")
        return planned, "expected_closing_provisional"
    return None, "unverified_evaluation_proxy"


def _hvcre_assessment(ctx: RuleContext, credit_request_id: str, *, definition=None, transaction_date=None) -> Result:
    transaction_date = (
        transaction_date
        or ctx.fact("credit_request", credit_request_id, "expected_closing_date", default=None)
        or ctx.as_of
    )
    try:
        start_date = (
            date.fromisoformat(definition["origination_exclusion_before"])
            if definition
            else ctx.param("hvcre_start_date")
        )
        small_loan_limit = (
            Decimal(definition["small_loan_usd"]) if definition else ctx.param("hvcre_small_loan_exclusion")
        )
        if not small_loan_limit.is_finite() or small_loan_limit < 0:
            raise ValueError("invalid small loan threshold")
    except (KeyError, TypeError, ValueError, ArithmeticError):
        raise MissingFact("setting", "hvcre.definition.conditions", "validated_value") from None
    if transaction_date < start_date:
        return _not_hvcre(
            BEFORE_START_DATE,
            transaction_date,
            f"The loan is made on {transaction_date.isoformat()}, before {start_date.isoformat()}. "
            "Loans made before that date are not HVCRE.",
        )

    amount = _loan_amount(ctx, credit_request_id)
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

    # An independently proved exclusion can decide the classification when
    # a different branch is unknown. Keep the first missing fact if none does.
    missing = []
    try:
        if ctx.fact("credit_request", credit_request_id, "adc_for_income_producing_property") == "N":
            return _not_hvcre(
                NOT_ADC,
                transaction_date,
                "The loan does not finance acquisition, development or construction of income-producing property.",
            )
    except MissingFact as exc:
        missing.append(exc)

    try:
        if not _repayment_depends_on_property(ctx, credit_request_id):
            return _not_hvcre(
                REPAYMENT_NOT_DEPENDENT,
                transaction_date,
                "No source of repayment depends on future income, sale or refinancing of the property.",
            )
    except MissingFact as exc:
        missing.append(exc)

    exclusions = (
        (
            _one_to_four_family,
            ONE_TO_FOUR_FAMILY,
            "The loan is for 1-4 family residential property, and the dwelling is at least half "
            "of the collateral value.",
        ),
        (
            _agricultural_land,
            AGRICULTURAL_LAND,
            "The loan finances agricultural land for agricultural needs, not construction or land development.",
        ),
        (
            _existing_income_producing,
            EXISTING_INCOME_PRODUCING,
            "The property already produces income, and its cash flow supports permanent financing.",
        ),
    )
    for check, exclusion, rationale in exclusions:
        try:
            if (
                check(ctx, credit_request_id, real_estate_ids, transaction_date)
                if check is _one_to_four_family
                else check(ctx, credit_request_id, real_estate_ids)
            ):
                return _not_hvcre(exclusion, transaction_date, rationale)
        except MissingFact as exc:
            missing.append(exc)

    capital_pct = _contributed_capital_pct(ctx, credit_request_id)
    try:
        capital_evidence = _contributed_capital_exclusion(
            ctx, credit_request_id, capital_pct, real_estate_ids, transaction_date
        )
        if capital_evidence:
            result = _not_hvcre(
                CONTRIBUTED_CAPITAL,
                transaction_date,
                f"The LTV is within the limit, and the borrower contributed {capital_pct} percent of the "
                "as-completed value before the first advance and must keep it in the project. "
                "The LTV is compared with the dated 12 CFR 628 Appendix A Table A category limit.",
                capital_pct=capital_pct,
            )
            return Result(
                result.outcome,
                details={**result.details, **capital_evidence},
                rationale=result.rationale,
                cites=result.cites,
            )
    except MissingFact as exc:
        missing.append(exc)
    if missing:
        raise missing[0]

    if definition:
        selected_weight = ctx.setting(
            "hvcre.exposure.risk_weight",
            unit="percent",
            selector="event_date",
            value_type="decimal",
            as_of=transaction_date,
        )
        if not selected_weight or selected_weight.bundle_id != ctx.matched_release():
            raise MissingFact("setting", "hvcre.exposure.risk_weight", "verified_dated_row")
        risk_weight = selected_weight.value
    else:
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


def has_observed_cash_flow(evidence: dict, observed_at: datetime) -> bool:
    """Projected income alone is not cash flow generated by the financed property."""
    try:
        start = date.fromisoformat(evidence["period_start"])
        end = date.fromisoformat(evidence["period_end"])
        observed_day = observed_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        return evidence.get("basis") == "observed_property_cash_flow" and start <= end <= observed_day
    except (KeyError, ValueError, TypeError):
        return False


def _reclassification(ctx: RuleContext, request_id: str) -> Result | None:
    """Apply only an event-backed, property-scoped authorized reclassification."""
    for rid in ctx.children("credit_request", request_id, "hvcre_reclassification"):
        event = ctx.reclassification_event(request_id, rid)
        if not event:
            continue
        property_id = ctx.fact("hvcre_reclassification", rid, "collateral_id", default=None)
        prior = ctx.fact("hvcre_reclassification", rid, "prior_determination_id", default=None)
        actor = ctx.fact("hvcre_reclassification", rid, "approved_by", default=None)
        decided_at = ctx.fact("hvcre_reclassification", rid, "decided_at", default=None)
        completion = ctx.fact("hvcre_reclassification", rid, "completion_finding", default=None)
        cash = ctx.fact("hvcre_reclassification", rid, "cash_flow_finding", default=None)
        criterion = ctx.fact("hvcre_reclassification", rid, "underwriting_criterion", default=None)
        evidence = [
            ctx.fact("hvcre_reclassification", rid, "completion_evidence", default=None),
            ctx.fact("hvcre_reclassification", rid, "cash_flow_evidence", default=None),
        ]
        links = ctx.children("credit_request", request_id, "collateral_link")
        properties = {ctx.parent("collateral_link", link, "collateral") for link in links}
        try:
            occurred_at = datetime.fromisoformat(event["occurred_at"])
            recorded_at = datetime.fromisoformat(event["recorded_at"])
            observed = [datetime.fromisoformat(item["observed_at"]) for item in evidence]
            times_valid = (
                occurred_at.tzinfo is not None
                and recorded_at.tzinfo is not None
                and decided_at.tzinfo is not None
                and occurred_at == decided_at
                and occurred_at <= recorded_at
                and recorded_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() <= ctx.as_of
                and all(instant.tzinfo is not None and instant <= occurred_at for instant in observed)
                and has_observed_cash_flow(evidence[1], observed[1])
            )
        except (KeyError, TypeError, ValueError, AttributeError):
            times_valid = False
        # A verified EV-20 identifies the prior HVCRE decision. Keep the
        # operative hold when an evidenced condition fails or contradicts it.
        identity_valid = (
            times_valid
            and event.get("recorded_by") == actor
            and ctx.parent("hvcre_reclassification", rid, "credit_request") == request_id
            and property_id in properties
            and str(prior) == event.get("prior_determination_id")
            and isinstance(actor, str)
            and bool(actor.strip())
            and isinstance(decided_at, datetime)
            and isinstance(criterion, dict)
            and bool(criterion.get("reference"))
            and bool(criterion.get("version"))
            and all(
                isinstance(item, dict)
                and item.get("document_id")
                and item.get("credit_request_id") == request_id
                and item.get("collateral_id") == property_id
                for item in evidence
            )
        )
        if identity_valid:
            failed = []
            if completion == "N" or evidence[0].get("substantially_complete") is False:
                failed.append("completion_finding")
            if (
                cash == "N"
                or evidence[1].get("supports_debt_service") is False
                or evidence[1].get("supports_expenses") is False
            ):
                failed.append("cash_flow_finding")
            if failed:
                return Result(
                    INDETERMINATE,
                    details={
                        "prior_outcome": HVCRE,
                        "reclassification_id": rid,
                        "invalid_reclassification_conditions": failed,
                    },
                    rationale="The recorded reclassification has failed or contradictory conditions: "
                    + ", ".join(failed)
                    + ". The prior HVCRE result remains on file; review the act.",
                    cites=CITES,
                )
            for field, value in (("completion_finding", completion), ("cash_flow_finding", cash)):
                if value not in ("Y", "N"):
                    raise MissingFact("hvcre_reclassification", rid, field)
        if (
            not times_valid
            or event.get("recorded_by") != actor
            or ctx.parent("hvcre_reclassification", rid, "credit_request") != request_id
            or property_id not in properties
            or str(prior) != event["prior_determination_id"]
            or not isinstance(actor, str)
            or not actor.strip()
            or not isinstance(decided_at, datetime)
            or completion != "Y"
            or cash != "Y"
            or not isinstance(criterion, dict)
            or not criterion.get("reference")
            or not criterion.get("version")
            or not all(isinstance(item, dict) for item in evidence)
            or evidence[0].get("substantially_complete") is not True
            or evidence[1].get("supports_debt_service") is not True
            or evidence[1].get("supports_expenses") is not True
            or evidence[1].get("criterion_reference") != criterion.get("reference")
            or evidence[1].get("criterion_version") != criterion.get("version")
            or not all(
                isinstance(item, dict)
                and item.get("document_id")
                and item.get("credit_request_id") == request_id
                and item.get("collateral_id") == property_id
                for item in evidence
            )
        ):
            raise MissingFact("hvcre_reclassification", rid, "evidence")
        basis = ctx.fact("hvcre_reclassification", rid, "post_reclassification_weight_basis", default=None)
        weight = None
        if (
            isinstance(basis, dict)
            and basis.get("exposure_class") == "ordinary_corporate"
            and basis.get("other_subpart_d_treatment") is False
            and isinstance(basis.get("source"), str)
            and basis["source"].strip()
            and basis.get("as_of") == ctx.as_of.isoformat()
        ):
            weight = Decimal("100")
        transaction_date = ctx.fact("credit_request", request_id, "expected_closing_date", default=None) or ctx.as_of
        return Result(
            NOT_HVCRE,
            details={
                **_details("reclassified", transaction_date, risk_weight=weight),
                "risk_weight_pct": str(weight) if weight is not None else None,
            },
            rationale="The authorized act reclassified the facility. "
            + (
                "The documented corporate risk weight is 100 percent."
                if weight is not None
                else "The applicable post-reclassification risk weight is unresolved."
            ),
            cites=(*CITES, "12 CFR 628.32(f)(1)(i)"),
        )
    return None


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
            "depends_on_real_estate_rental": ctx.fact(
                "repayment_source", source_id, "depends_on_real_estate_rental", default=None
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


def _definition_threshold(ctx: RuleContext, field: str, native: str, on: date | None = None) -> Decimal:
    if ctx.binding_status() == "legacy":
        if native == "hvcre_dwelling_share_min_pct":
            return ctx.param("hvcre_dwelling_share_min_pct")
        if native == "hvcre_contributed_capital_pct":
            return ctx.param("hvcre_contributed_capital_pct")
        raise MissingFact("setting", "hvcre.definition.conditions", "supported_threshold")
    selected = ctx.setting(
        "hvcre.definition.conditions", unit="none", selector="event_date", value_type="object", as_of=on
    )
    try:
        if selected is None or selected.bundle_id != ctx.matched_release():
            raise ValueError("unavailable definition")
        value = Decimal(selected.value[field])
        if not value.is_finite() or value < 0 or value > 100:
            raise ValueError("invalid percentage")
        return value
    except (KeyError, TypeError, ValueError, ArithmeticError):
        raise MissingFact("setting", "hvcre.definition.conditions", field) from None


def _one_to_four_family(
    ctx: RuleContext, credit_request_id: str, collateral_ids: list[str], transaction_date: date | None = None
) -> bool:
    uses = _uses_of_proceeds(ctx, credit_request_id)
    if uses and set(uses) <= {"develop_land", "closing_costs"}:
        return False
    has_small_residential = False
    missing_units = None
    for collateral_id in collateral_ids:
        units = ctx.fact("collateral", collateral_id, "residential_units", default=None)
        if units is None:
            missing_units = missing_units or MissingFact("collateral", collateral_id, "residential_units")
            continue
        if units is not None and MIN_RESIDENTIAL_UNITS <= units <= MAX_RESIDENTIAL_UNITS:
            has_small_residential = True
            break
    if not has_small_residential:
        if missing_units is not None:
            raise missing_units
        return False
    share = ctx.fact("credit_request", credit_request_id, "dwelling_share_of_collateral_value")
    if share * 100 < _definition_threshold(
        ctx, "dwelling_share_percent", "hvcre_dwelling_share_min_pct", transaction_date
    ):
        return False
    if set(uses) - {None, "develop_land", "closing_costs"}:
        return True
    raise MissingFact("credit_request", credit_request_id, "use_of_proceeds")


def _agricultural_land(ctx: RuleContext, credit_request_id: str, collateral_ids: list[str]) -> bool:
    # An undecided AR-01 does not claim the exclusion. That is the more restrictive reading.
    if ctx.outcome("AR-01", credit_request_id).outcome != "agricultural":
        return False
    uses = _uses_of_proceeds(ctx, credit_request_id)
    if set(uses) & LAND_DEVELOPMENT_USES or not _any_collateral_yes(ctx, collateral_ids, "agricultural_land"):
        return False
    if not uses or None in uses:
        raise MissingFact("credit_request", credit_request_id, "use_of_proceeds")
    evidence = ctx.fact("credit_request", credit_request_id, "hvcre_agricultural_evidence", default=None)
    if (
        not isinstance(evidence, dict)
        or not ctx.documented_request_fact(credit_request_id, "hvcre_agricultural_evidence", evidence)
        or not ctx.request_document_linked(
            credit_request_id, evidence.get("document_id"), "hvcre_agricultural_evidence"
        )
    ):
        raise MissingFact("credit_request", credit_request_id, "hvcre_agricultural_evidence")
    if evidence.get("credit_request_id") != credit_request_id or evidence.get("collateral_id") not in collateral_ids:
        raise MissingFact("credit_request", credit_request_id, "hvcre_agricultural_evidence")
    if ctx.fact("collateral", evidence["collateral_id"], "agricultural_land", default=None) != "Y":
        raise MissingFact("credit_request", credit_request_id, "hvcre_agricultural_evidence")
    for name in ("bona_fide_farmer", "agricultural_or_aquatic_needs"):
        if evidence.get(name) is False:
            return False
        if evidence.get(name) is not True:
            raise MissingFact("credit_request", credit_request_id, "hvcre_agricultural_evidence")
    return True


def _existing_income_producing(ctx: RuleContext, credit_request_id: str, collateral_ids: list[str]) -> bool:
    return _any_collateral_yes(ctx, collateral_ids, "income_producing") and (
        ctx.fact("credit_request", credit_request_id, "cash_flow_supports_permanent_financing") == "Y"
    )


def _any_collateral_yes(ctx: RuleContext, collateral_ids: list[str], attribute: str) -> bool:
    missing = None
    for collateral_id in collateral_ids:
        value = ctx.fact("collateral", collateral_id, attribute, default=None)  # check_rule_reads: ignore (flag)
        if value == "Y":
            return True
        if value != "N" and missing is None:
            missing = MissingFact("collateral", collateral_id, attribute)
    if missing is not None:
        raise missing
    return False


@implements("040", "146")
def _contributed_capital_pct(ctx: RuleContext, credit_request_id: str) -> Decimal | None:
    """The contributed capital as a percent of the as-completed value, or None when it can not be computed."""
    capital = ctx.fact("credit_request", credit_request_id, "borrower_contributed_capital", default=None)
    value = ctx.fact("credit_request", credit_request_id, "as_completed_value", default=None)
    if capital is None or value is None or value <= 0:
        return None
    return capital * 100 / value


def _contributed_capital_exclusion(
    ctx: RuleContext,
    credit_request_id: str,
    capital_pct: Decimal | None,
    collateral_ids: list[str],
    transaction_date: date,
) -> bool | dict[str, str]:
    if ctx.fact("credit_request", credit_request_id, "ltv_within_supervisory_limit", default=None) == "N":
        return False
    if capital_pct is not None and capital_pct < _definition_threshold(
        ctx, "contributed_capital_percent", "hvcre_contributed_capital_pct", transaction_date
    ):
        return False
    if ctx.binding_status() == "matched":
        _d25_policy(ctx, "property_ltv_evidence", "require dated property-specific LTV table", transaction_date)
    timing = ctx.fact("credit_request", credit_request_id, "contribution_before_first_advance", default=None)
    retention = ctx.fact("credit_request", credit_request_id, "capital_retention_required_by_contract", default=None)
    if timing == "N" or retention == "N":
        return False
    if capital_pct is None:
        ctx.fact("credit_request", credit_request_id, "borrower_contributed_capital")
        raise MissingFact("credit_request", credit_request_id, "as_completed_value")
    if not (
        ctx.fact("credit_request", credit_request_id, "ltv_within_supervisory_limit") == "Y"
        and ctx.fact("credit_request", credit_request_id, "contribution_before_first_advance") == "Y"
        and ctx.fact("credit_request", credit_request_id, "capital_retention_required_by_contract") == "Y"
    ):
        return False
    evidence = ctx.fact("credit_request", credit_request_id, "hvcre_capital_evidence", default=None)
    if (
        not isinstance(evidence, dict)
        or not ctx.documented_request_fact(credit_request_id, "hvcre_capital_evidence", evidence)
        or not ctx.request_document_linked(credit_request_id, evidence.get("document_id"), "hvcre_capital_evidence")
    ):
        raise MissingFact("credit_request", credit_request_id, "hvcre_capital_evidence")
    category_params = {
        "raw_land": "hvcre_ltv_raw_land_pct",
        "land_development": "hvcre_ltv_land_development_pct",
        "commercial_construction": "hvcre_ltv_commercial_construction_pct",
        "residential_construction": "hvcre_ltv_residential_construction_pct",
        "improved_property": "hvcre_ltv_improved_property_pct",
    }
    parameter = category_params.get(evidence.get("project_category"))
    try:
        review_date = date.fromisoformat(evidence["as_of_date"])
    except (KeyError, TypeError, ValueError):
        raise MissingFact("credit_request", credit_request_id, "hvcre_capital_evidence") from None
    if (
        review_date > ctx.as_of
        or len(collateral_ids) != 1
        or evidence.get("collateral_id") != collateral_ids[0]
        or evidence.get("credit_request_id") != credit_request_id
        or evidence.get("appraisal_for_extension") is not True
        or not parameter
        or evidence.get("lien_basis") != "all_senior_and_subject_liens"
        or not isinstance(evidence.get("valuation_id"), str)
    ):
        raise MissingFact("credit_request", credit_request_id, "hvcre_capital_evidence")
    valuation = evidence["valuation_id"]
    if valuation not in ctx.children("collateral", collateral_ids[0], "valuation"):
        raise MissingFact("credit_request", credit_request_id, "hvcre_capital_evidence")
    completed = ctx.fact("valuation", valuation, "completed_at", default=None)
    if (
        not isinstance(completed, datetime)
        or completed.tzinfo is None
        or completed.date() > ctx.as_of
        or ctx.fact("valuation", valuation, "valuation_kind", default=None) != "appraisal"
        or ctx.fact("valuation", valuation, "value_basis", default=None) != "as_completed"
        or ctx.fact("valuation", valuation, "relied_on_for_decision", default=None) is not True
        or ctx.fact("valuation", valuation, "credential", default=None) not in ("state_certified", "state_licensed")
        or ctx.fact("valuation", valuation, "value", default=None)
        != ctx.fact("credit_request", credit_request_id, "as_completed_value")
    ):
        raise MissingFact("valuation", valuation, "as_completed_appraisal")
    try:
        total_liens = Decimal(str(evidence["total_liens"]))
        reviewed_amount = Decimal(str(evidence["loan_amount"]))
        reviewed_value = Decimal(str(evidence["appraised_value"]))
        if (
            not total_liens.is_finite()
            or not reviewed_amount.is_finite()
            or not reviewed_value.is_finite()
            or reviewed_value != ctx.fact("credit_request", credit_request_id, "as_completed_value")
            or reviewed_amount != _loan_amount(ctx, credit_request_id)
            or total_liens < reviewed_amount
        ):
            raise ValueError
    except (KeyError, ValueError, TypeError, ArithmeticError):
        raise MissingFact("credit_request", credit_request_id, "hvcre_capital_evidence") from None
    if ctx.binding_status() == "legacy":
        limit = ctx.param(parameter)  # check_rule_reads: ignore (Appendix A category)
    else:
        categories = {
            "raw_land": "raw_land",
            "land_development": "land_development",
            "commercial_construction": "commercial_multifamily_other_nonresidential_construction",
            "residential_construction": "one_to_four_family_residential_construction",
            "improved_property": "improved_property",
        }
        selected = ctx.setting(
            "hvcre.appendix_a.ltv_limits",
            unit="none",
            selector="origination_date",
            value_type="table",
            as_of=transaction_date,
        )
        if selected is None or ctx.binding_status() != "matched" or selected.bundle_id != ctx.matched_release():
            raise MissingFact("setting", "hvcre.appendix_a.ltv_limits", "verified_dated_row")
        try:
            rows = [row for row in selected.value if row.get("category") == categories[evidence["project_category"]]]
            if len(rows) != 1:
                raise ValueError("missing or duplicate LTV category")
            limit = Decimal(rows[0]["percent"])
            if not limit.is_finite() or not 0 < limit <= 100:
                raise ValueError("invalid LTV limit")
        except (KeyError, TypeError, ValueError, ArithmeticError, AttributeError):
            raise MissingFact("setting", "hvcre.appendix_a.ltv_limits", "validated_category") from None
    value = ctx.fact("credit_request", credit_request_id, "as_completed_value")
    if total_liens * 100 > value * limit:
        return False
    return {
        "ltv_category": evidence["project_category"],
        "ltv_limit_pct": str(limit),
        "ltv_ratio_pct": str(total_liens * 100 / value),
        "ltv_source": "12 CFR 628 Appendix A Table A",
    }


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
