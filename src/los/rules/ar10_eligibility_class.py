"""AR-10 Eligibility class (specification Part II, section 5; Part I 083 to 089).

| Test (in this order)                                                                  | Outcome                  |
| The principal applicant is not a "person" (12 CFR 613.3000(a))                         | ineligible               |
| Owns agricultural land, or produces agricultural products                              | farmer_rancher_aquatic   |
| Processing or marketing: direct extension; eligible owners over 50 percent; 50 percent  | processing_marketing     |
| or less with control; 25 percent or more with 20 percent of throughput and a seat      |                          |
| Furnishes farm-related services (scope from the share of income)                       | farm_related_service     |
| Individual; single-unit principal residence in a rural area, moderately priced;        | rural_home               |
| no other Farm Credit System rural home loan                                            |                          |
| No test passes                                                                         | ineligible               |

The first class whose test passes is the outcome. The rule reads the facts of a class only when the
classes before it failed. A required fact that is absent or `Unknown` gives `indeterminate`: the rule does
not skip to the next class, because a skip can turn an eligible applicant into an ineligible one.

Subject: an application. Reads: the principal applicant (architecture section 9) and its `party` facts
(`party_kind`, `citizenship_status` or `formation_jurisdiction`, the farmer facts, the `pm_` facts, the
farm-related service facts, `other_fcs_rural_home_loan`); for the rural home test, the `collateral` facts
`residential_units`, `occupancy`, `population_of_place`, `moderately_priced` of each collateral of each
credit request. Parameters: `pm_majority_ownership_pct`, `pm_minority_ownership_pct`,
`pm_minority_throughput_pct`, `farm_related_service_income_pct`, `rural_area_max_population`.
AR-01 is a dependency only for the order of the engine.
"""

from decimal import Decimal

from los.rules.base import INDETERMINATE, UNKNOWN, MissingFact, Result, RuleContext, rule
from los.spec import implements

FARMER_RANCHER_AQUATIC = "farmer_rancher_aquatic"
PROCESSING_MARKETING = "processing_marketing"
FARM_RELATED_SERVICE = "farm_related_service"
RURAL_HOME = "rural_home"
INELIGIBLE = "ineligible"
# AR-10 has no similar entity test (f02-review-rules-fca-similar-entity).
OUTCOMES = (FARMER_RANCHER_AQUATIC, PROCESSING_MARKETING, FARM_RELATED_SERVICE, RURAL_HOME, INELIGIBLE, INDETERMINATE)

PATH_OWNS_LAND = "owns_agricultural_land"
PATH_PRODUCES = "produces_agricultural_products"
PATH_PM_DIRECT = "pm_direct_extension"
PATH_PM_MAJORITY = "pm_majority_owned"
PATH_PM_MINORITY_CONTROL = "pm_minority_with_control"
PATH_PM_25_20 = "pm_25_20_representation"
PATH_FARM_RELATED_SERVICE = "furnishes_farm_related_services"
PATH_RURAL_HOME = "rural_home_principal_residence"

SCOPE_ALL = "all_farm_related_activities"
SCOPE_SERVICE_ONLY = "service_activities_only"
DENIAL_REASON = "ineligible_borrower_part_613"

YES = "Y"
NO = "N"
PRINCIPAL_ROLES = ("applicant", "borrower")
PERSON_CITIZENSHIP = frozenset({"us_citizen", "permanent_resident", "qualifying_visa"})
PERSON_FORMATION = frozenset({"us_federal", "us_state", "tribal"})
CITES = ("12 CFR 613.3000", "12 CFR 613.3010", "12 CFR 613.3020", "12 CFR 613.3030")

PM_RATIONALE = {
    PATH_PM_DIRECT: "the operation is a direct extension of the operation of an eligible borrower",
    PATH_PM_MAJORITY: "eligible borrowers own more than half of the operation",
    PATH_PM_MINORITY_CONTROL: "eligible borrowers own half or less but hold voting or management control",
    PATH_PM_25_20: "eligible owners hold the minimum share, supply the minimum throughput and have a seat",
}


@rule("AR-10", subject="application", depends_on=("AR-01",), version="2", outcomes=OUTCOMES)
@implements("AR-10", "083", "084", "088", "089")
def eligibility_class(ctx: RuleContext, application_id: str) -> Result:
    if ctx.binding_status() == "review":
        raise MissingFact("setting", "binding", "matched_release")
    party_id = _principal_applicant(ctx, application_id)
    party_kind = ctx.fact("party", party_id, "party_kind")

    if not _passes_person_test(ctx, party_id, party_kind):
        return _ineligible(
            party_id,
            f"The applicant {party_id} is not a person under 12 CFR 613.3000(a): the citizenship or the place "
            "of formation does not qualify.",
        )

    farmer_path = _farmer_path(ctx, party_id)
    if farmer_path is not None:
        if ctx.binding_status() == "matched":
            raise MissingFact("setting", "elig.farmer_scope", "verified_dated_authority")
        activity = "owns agricultural land" if farmer_path == PATH_OWNS_LAND else "produces agricultural products"
        return Result(
            FARMER_RANCHER_AQUATIC,
            details=_details(party_id, path=farmer_path),
            rationale=f"The applicant {party_id} {activity}, so it is an eligible farmer, rancher or aquatic producer.",
            cites=CITES,
        )

    pm_path = _processing_marketing_path(ctx, party_id) if party_kind != "individual" else None
    if pm_path is not None:
        return Result(
            PROCESSING_MARKETING,
            details={**_details(party_id, path=pm_path), **_setting_details(ctx)},
            rationale=(
                f"The applicant {party_id} is an eligible processing or marketing operation: {PM_RATIONALE[pm_path]}."
            ),
            cites=CITES,
        )

    scope = _farm_related_service_scope(ctx, party_id)
    if scope is not None:
        what = "all its farm-related activities" if scope == SCOPE_ALL else "only its service activities"
        return Result(
            FARM_RELATED_SERVICE,
            details={
                **_details(party_id, path=PATH_FARM_RELATED_SERVICE, finance_scope=scope),
                **_setting_details(ctx),
            },
            rationale=f"The applicant {party_id} furnishes farm-related services. The institution can finance {what}.",
            cites=CITES,
        )

    # 12 CFR 613.3030: only an individual can get a rural home loan. "Not a farmer" holds here,
    # because the farmer test failed above.
    if party_kind == "individual":
        collateral_id = _rural_home_collateral(ctx, application_id)
        if collateral_id is not None and ctx.fact("party", party_id, "other_fcs_rural_home_loan") == NO:
            return Result(
                RURAL_HOME,
                details={**_details(party_id, path=PATH_RURAL_HOME), **_setting_details(ctx)},
                rationale=(
                    f"The applicant {party_id} buys or keeps a moderately priced single-family principal residence "
                    f"({collateral_id}) in a rural area and has no other Farm Credit System rural home loan."
                ),
                cites=CITES,
            )

    if ctx.binding_status() == "matched":
        return Result(
            INDETERMINATE,
            details=_setting_details(ctx),
            rationale="Other borrower classes need dated authority before an ineligibility conclusion.",
            missing_facts=("setting:elig.other_class_scope:verified_dated_authority",),
        )
    return _ineligible(party_id, f"No eligibility test of 12 CFR part 613 passes for the applicant {party_id}.")


def _principal_applicant(ctx: RuleContext, application_id: str) -> str:
    """Return the notice recipient, else the first applicant or borrower row in ID order (architecture 9)."""
    party_id = ctx.fact("application", application_id, "notice_recipient_party_id", default=None)
    if party_id:
        return party_id
    for link_id in sorted(ctx.children("application", application_id, "application_party")):
        if ctx.fact("application_party", link_id, "role") in PRINCIPAL_ROLES:
            return ctx.parent("application_party", link_id, "party")
    raise MissingFact("application", application_id, "notice_recipient_party_id")


def _passes_person_test(ctx: RuleContext, party_id: str, party_kind: str) -> bool:
    """12 CFR 613.3000(a): a citizen, a permanent resident, a visa holder, or a U.S., state or tribal entity."""
    if party_kind == "individual":
        return ctx.fact("party", party_id, "citizenship_status") in PERSON_CITIZENSHIP
    return ctx.fact("party", party_id, "formation_jurisdiction") in PERSON_FORMATION


def _farmer_path(ctx: RuleContext, party_id: str) -> str | None:
    """One `Y` passes. The test fails only when both facts are a known `N`."""
    owns = ctx.fact("party", party_id, "owns_agricultural_land", default=None)
    if owns == YES:
        return PATH_OWNS_LAND
    produces = ctx.fact("party", party_id, "produces_agricultural_products", default=None)
    if produces == YES:
        return PATH_PRODUCES
    if owns != NO:
        raise MissingFact("party", party_id, "owns_agricultural_land")
    if produces != NO:
        raise MissingFact("party", party_id, "produces_agricultural_products")
    return None


def _processing_marketing_path(ctx: RuleContext, party_id: str) -> str | None:
    """Try the paths of 12 CFR 613.3010(a). A passed path wins even when a fact of another path is absent."""
    direct = ctx.fact("party", party_id, "pm_direct_extension_of_eligible_operation", default=None)
    ownership = ctx.fact("party", party_id, "pm_eligible_ownership_pct", default=None)
    control = ctx.fact("party", party_id, "pm_eligible_voting_or_management_control", default=None)
    throughput = ctx.fact("party", party_id, "pm_throughput_supplied_pct", default=None)
    representation = ctx.fact("party", party_id, "pm_board_or_management_representation", default=None)
    # With no processing or marketing fact at all, the applicant is not such an operation.
    if all(value is None for value in (direct, ownership, control, throughput, representation)):
        return None

    legal = None
    if ctx.binding_status() == "matched" and ownership is not None:
        selected = ctx.setting(
            "elig.processing_marketing.ownership", unit="none", selector="event_date", value_type="object"
        )
        if selected is None:
            raise MissingFact("setting", "elig.processing_marketing.ownership", "verified_dated_row")
        legal = selected.value
        try:
            for field in ("majority_percent", "minority_min_percent", "minority_throughput_percent"):
                number = Decimal(str(legal[field]))
                if not number.is_finite() or not 0 <= number <= 100:
                    raise ValueError
        except (KeyError, ValueError, ArithmeticError, TypeError):
            raise MissingFact("setting", "elig.processing_marketing.ownership", "supported_values") from None
        if (legal.get("majority_operator"), legal.get("minority_operator"), legal.get("throughput_operator")) != (
            "gt",
            "ge",
            "ge",
        ):
            raise MissingFact("setting", "elig.processing_marketing.ownership", "supported_operators")
    missing: list[str] = []
    if direct not in (YES, NO):
        missing.append("pm_direct_extension_of_eligible_operation")

    if ownership is None:
        missing.append("pm_eligible_ownership_pct")
    else:
        majority = ownership > _share(
            legal["majority_percent"] if legal is not None else ctx.param("pm_majority_ownership_pct")
        )
        controlled = not majority and control == YES
        if majority or controlled:
            if throughput is None:
                missing.append("pm_throughput_supplied_pct")
            elif throughput > 0:
                return PATH_PM_MAJORITY if majority else PATH_PM_MINORITY_CONTROL
        if not majority and control != YES and control != NO:
            missing.append("pm_eligible_voting_or_management_control")
        if ownership >= _share(
            legal["minority_min_percent"] if legal is not None else ctx.param("pm_minority_ownership_pct")
        ):
            if throughput is None:
                missing.append("pm_throughput_supplied_pct")
            elif throughput >= _share(
                legal["minority_throughput_percent"] if legal is not None else ctx.param("pm_minority_throughput_pct")
            ):
                if representation == YES:
                    return PATH_PM_25_20
                if representation != NO:
                    missing.append("pm_board_or_management_representation")

    if direct == YES:
        proof = ctx.fact("party", party_id, "pm_direct_extension_assessment", default=None)
        status = _direct_extension_status(proof, ctx)
        if status == "established":
            return PATH_PM_DIRECT
        if status == "unknown":
            missing.append("pm_direct_extension_assessment")
    if missing:
        raise MissingFact("party", party_id, missing[0])
    return None


def _direct_extension_status(proof: object, ctx: RuleContext) -> str:
    """Assess the documented path-5 conclusions and the two independent share tests."""
    if not isinstance(proof, dict):
        return "unknown"
    keys = (
        "created_for_borrower_and_would_not_exist_without",
        "supports_borrower_through_value_added",
        "functionally_integrated",
        "regular_receipt",
    )
    if any(proof.get(key) is False for key in keys):
        return "failed"
    identity = ("reference", "eligible_borrower_id", "borrower_operation_id")
    if any(not isinstance(proof.get(key), str) or not proof[key].strip() for key in identity):
        return "unknown"
    if any(proof.get(key) is not True for key in keys):
        return "unknown"
    shares = []
    for key in ("borrower_share_of_operation_throughput", "operation_share_of_borrower_output"):
        value = proof.get(key)
        try:
            share = Decimal(str(value)) if value is not None and not isinstance(value, bool) else None
            if share is not None and (not share.is_finite() or not 0 <= share <= 1):
                share = None
        except (ValueError, ArithmeticError):
            share = None
        shares.append(share)
    throughput, output = shares
    if ctx.binding_status() == "matched":
        row = ctx.setting(
            "elig.processing_marketing.direct_extension", unit="none", selector="event_date", value_type="object"
        )
        if row is None or row.value.get("operator") != "ge":
            raise MissingFact("setting", "elig.processing_marketing.direct_extension", "verified_dated_row")
        try:
            throughput_limit = _share(row.value["entity_throughput_percent"])
            output_limit = _share(row.value["borrower_output_percent"])
            if not all(x.is_finite() and 0 <= x <= 1 for x in (throughput_limit, output_limit)):
                raise ValueError
        except (KeyError, ValueError, ArithmeticError, TypeError):
            raise MissingFact("setting", "elig.processing_marketing.direct_extension", "supported_values") from None
    else:
        throughput_limit, output_limit = Decimal("0.20"), Decimal("0.50")
    if (throughput is not None and throughput >= throughput_limit) or (output is not None and output >= output_limit):
        return "established"
    return "unknown" if None in shares else "failed"


def _farm_related_service_scope(ctx: RuleContext, party_id: str) -> str | None:
    """12 CFR 613.3020: over the income share, all farm-related activities; else the services only."""
    furnishes = ctx.fact("party", party_id, "furnishes_farm_related_services", default=None)
    if furnishes == UNKNOWN:
        # An absent fact means "not this class" (step file). A recorded `Unknown` is not known, so DT-1 applies.
        raise MissingFact("party", party_id, "furnishes_farm_related_services")
    if furnishes != YES:
        return None
    share = ctx.fact("party", party_id, "farm_related_service_income_share")
    if ctx.binding_status() == "matched":
        row = ctx.setting(
            "elig.farm_related_service.income_share", unit="percent", selector="event_date", value_type="decimal"
        )
        if row is None:
            raise MissingFact("setting", "elig.farm_related_service.income_share", "verified_dated_row")
        threshold = row.value
    else:
        threshold = ctx.param("farm_related_service_income_pct")
    if share > _share(threshold):
        return SCOPE_ALL
    return SCOPE_SERVICE_ONLY


def _rural_home_collateral(ctx: RuleContext, application_id: str) -> str | None:
    """Return the first collateral that meets the dwelling tests of 12 CFR 613.3030, or None.

    Another collateral can still pass when one collateral lacks a fact. So the rule keeps the first
    missing fact and raises it only when no collateral passes.
    """
    first_missing: MissingFact | None = None
    for collateral_id in _collateral_of(ctx, application_id):
        try:
            if ctx.fact("collateral", collateral_id, "residential_units") == 1 and _dwelling_qualifies(
                ctx, collateral_id
            ):
                return collateral_id
        except MissingFact as missing:
            first_missing = first_missing or missing
    if first_missing is not None:
        raise first_missing
    return None


def _dwelling_qualifies(ctx: RuleContext, collateral_id: str) -> bool:
    if ctx.fact("collateral", collateral_id, "occupancy") != "principal_residence":
        return False
    if ctx.binding_status() == "matched":
        row = ctx.setting("elig.rural_area.population", unit="count", selector="event_date", value_type="integer")
        if row is None:
            raise MissingFact("setting", "elig.rural_area.population", "verified_dated_row")
        maximum = row.value
    else:
        maximum = ctx.param("rural_area_max_population")
    if ctx.fact("collateral", collateral_id, "population_of_place") > maximum:
        return False
    return ctx.fact("collateral", collateral_id, "moderately_priced") == YES


def _collateral_of(ctx: RuleContext, application_id: str) -> list[str]:
    """Each collateral of each credit request of the application, once, in a stable order."""
    found: list[str] = []
    for credit_request_id in ctx.children("application", application_id, "credit_request"):
        for link_id in ctx.children("credit_request", credit_request_id, "collateral_link"):
            collateral_id = ctx.parent("collateral_link", link_id, "collateral")
            if collateral_id not in found:
                found.append(collateral_id)
    return found


def _share(percent: object) -> Decimal:
    """Parameters hold percents (50); the facts hold ratios (0.5)."""
    return Decimal(str(percent)) / 100


def _details(party_id: str, *, path: str = "", finance_scope: str = "", denial_reason: str = "") -> dict[str, str]:
    return {"party_id": party_id, "finance_scope": finance_scope, "path": path, "denial_reason": denial_reason}


def _ineligible(party_id: str, rationale: str) -> Result:
    return Result(
        INELIGIBLE,
        details=_details(party_id, denial_reason=DENIAL_REASON),
        rationale=rationale,
        cites=CITES,
    )


def _setting_details(ctx: RuleContext) -> dict:
    if not ctx.setting_reads:
        return {}
    return {
        "settings": [
            {
                key: getattr(row, key)
                for key in ("bundle_id", "key", "row_id", "source", "as_of", "start", "end", "unit", "selector")
            }
            for row in ctx.setting_reads
        ]
    }
