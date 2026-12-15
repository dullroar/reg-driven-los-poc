"""AR-14 Young, beginning and small farmers and ranchers (specification Part II, section 5).

| Flag      | Test                                                                                         |
| young     | a tested individual is `ybs_young_max_age` years old or younger at the loan transaction date |
| beginning | a tested individual began farming `ybs_beginning_max_years` years or less before that year    |
| small     | the gross cash farm income of all primary obligors is under `ybs_small_max_income`            |

The three flags are independent. The outcome is `ybs` when one flag or more is true. Else it is `not_ybs`.

YBS scope depends on the obligors, lending authority and documented filing-year loan and record types.
Regulation Z purpose alone does not decide YBS scope.

Primary obligors are the application parties that sign the note with primary liability. A guarantor never
counts, also when it signs. No primary obligor gives `indeterminate`.

The individuals to test are each primary obligor that is an individual. For a closely held entity obligor,
they are also each individual that owns the entity and has material influence. An entity that is not
closely held adds nobody.

Age is in whole years: the birthday on the transaction date counts as reached. Each income fact already
holds only the share of the party, so the rule adds the facts as they are. The actual loan consummation
date takes priority over `expected_closing_date`; without either, use the evaluation date. The booking
snapshot freezes the result (103).

Subject: a credit request. Reads: reporting scope evidence and `expected_closing_date` of the credit request;
`consummated_at` of each loan of the request;
`role`, `liability` and `signs_note` of each `application_party` row; `party_kind`, `closely_held`, `date_of_birth` and
`year_began_farming` of the parties; `relationship_type` and `material_influence` of the `party_relationship`
rows of a closely held entity; `period_end` and `gross_cash_farm_income` of the newest `financial_statement`
of each primary obligor. AR-10 is a dependency for the order of the engine only.
"""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.rules.relationships import is_effective
from los.spec import implements

YBS = "ybs"
NOT_YBS = "not_ybs"
NOT_APPLICABLE = "not_applicable"
OUTCOMES = (YBS, NOT_YBS, NOT_APPLICABLE, INDETERMINATE)

CITES = ("FCA YBS reporting guidance", "12 CFR 614.4165")


class HistoricEntityPolicyReview(Exception):
    """The forward-looking entity interpretation needs a historical decision."""


class InvalidChronology(Exception):
    """A recorded date conflicts with the loan date."""


class InvalidLoanDate(Exception):
    """Recorded loan dates do not establish one valid origination day."""


@rule("AR-14", subject="credit_request", depends_on=("AR-01", "AR-10"), version="4", outcomes=OUTCOMES)
@implements("AR-14", "095", "096", "097", "098", "099", "100", "101", "102")
def ybs(ctx: RuleContext, credit_request_id: str) -> Result:
    if ctx.binding_status() == "review":
        raise MissingFact("setting", "binding", "matched_release")
    try:
        application_id = ctx.parent("credit_request", credit_request_id, "application")
        transaction_date = _transaction_date(ctx, credit_request_id)
        obligors = _primary_obligors(ctx, application_id)
        if not obligors:
            raise MissingFact("application", application_id, "primary_obligor")
        scope, farmer_obligors = _scope(ctx, credit_request_id, obligors, transaction_date)
    except InvalidLoanDate as error:
        return Result(
            INDETERMINATE,
            details={"scope_status": "unresolved", "invalid_fact": str(error)},
            rationale="The recorded loan dates need review before YBS classification.",
            cites=CITES,
        )
    except MissingFact as error:
        return Result(
            INDETERMINATE,
            details={"scope_status": "unresolved"},
            rationale="The borrower or filing scope is not established for YBS reporting.",
            cites=CITES,
            missing_facts=(error.reference,),
        )
    if scope == "excluded":
        return Result(
            NOT_APPLICABLE,
            details={"scope_status": "excluded"},
            rationale="The documented non-farmer rural-home record is outside the modeled YBS scope.",
            cites=CITES,
        )
    try:
        return _flags(ctx, credit_request_id, obligors, farmer_obligors, transaction_date)
    except InvalidChronology as error:
        return Result(
            INDETERMINATE,
            details={"scope_status": "included", "invalid_fact": str(error)},
            rationale="The recorded borrower chronology conflicts with the loan date and needs review.",
            cites=CITES,
        )
    except HistoricEntityPolicyReview:
        return Result(
            INDETERMINATE,
            details={"scope_status": "included"},
            rationale="The pre-2026 entity Small classification needs policy review.",
            cites=CITES,
        )
    except MissingFact as error:
        return Result(
            INDETERMINATE,
            details={"scope_status": "included"},
            rationale="The YBS scope is included, but a flag input is missing.",
            cites=CITES,
            missing_facts=(error.reference,),
        )


def _scope(ctx: RuleContext, credit_request_id: str, obligors: list[str], on: date) -> tuple[str, list[str]]:
    authority = ctx.fact("credit_request", credit_request_id, "fca_lending_authority")
    basis = ctx.fact("credit_request", credit_request_id, "ybs_reporting_basis")
    key = ("credit_request", credit_request_id, "ybs_reporting_basis")
    if not isinstance(basis, dict) or type(basis.get("filing_year")) is not int or basis["filing_year"] != on.year:
        raise MissingFact(*key)
    if basis.get("lending_title") not in ("title_i", "title_ii") or basis.get("record_type") != "loan":
        raise MissingFact(*key)
    if not isinstance(basis.get("supporting_document"), str) or not basis["supporting_document"].strip():
        raise MissingFact(*key)
    farmers = []
    for party_id in obligors:
        ctx.fact("party", party_id, "party_kind")
        if _is_farmer(ctx, party_id):
            farmers.append(party_id)
    if (
        authority == "rural_home_613_3030"
        and basis.get("loan_type") == "rural_home"
        and basis.get("filing_treatment") == "excluded"
        and not farmers
    ):
        return "excluded", []
    if (
        authority == "producer"
        and basis.get("loan_type") in ("real_estate_mortgage", "production_intermediate_term", "processing_marketing")
        and basis.get("filing_treatment") == "included"
        and farmers
    ):
        return "included", farmers
    raise MissingFact(*key)


def _is_farmer(ctx: RuleContext, party_id: str) -> bool:
    owns = ctx.fact("party", party_id, "owns_agricultural_land", default=None)
    produces = ctx.fact("party", party_id, "produces_agricultural_products", default=None)
    if owns == "Y" or produces == "Y":
        return True
    if owns != "N":
        raise MissingFact("party", party_id, "owns_agricultural_land")
    if produces != "N":
        raise MissingFact("party", party_id, "produces_agricultural_products")
    return False


def _flags(
    ctx: RuleContext, request_id: str, obligors: list[str], farmer_obligors: list[str], transaction_date: date
) -> Result:
    dated = ctx.dated(transaction_date)
    try:
        result = _dated_flags(ctx, dated, obligors, farmer_obligors, transaction_date)
        if ctx.binding_status() == "matched":
            result.details["d06_review"] = _d06_review(dated)
        if ctx.binding_status() == "matched" and any(
            ctx.fact("party", party_id, "party_kind") != "individual" for party_id in obligors
        ):
            result.details["d07_review"] = _d07_review(dated, obligors, request_id)
        return result
    finally:
        ctx.params_read.update(dated.params_read)


_D06_POLICIES = {
    "exception_review": "review exceptional year and missing evidence",
    "new_operation_projection": "Require a documented projection and independent approval for new or abnormal operations.",
    "normal_year_assessment": "Require signed normal-year assessment using completed-year records available at origination.",
    "origination_measurement": "Use the actual origination date and retain booked classification.",
    "unique_normal_income": "deduplicate normal annual gross cash farm income",
}


def _d06_review(ctx: RuleContext) -> dict:
    """Hold external normal-year evidence without changing YBS flags."""
    bundle = ctx.matched_release()
    missing = []
    before = 0
    for name, expected in _D06_POLICIES.items():
        key = f"lender.d06.{name}"
        adoption = ctx.policy_adoption(key, unit="none", selector="origination_date", value_type="text")
        if adoption.status == "before_adoption" and bundle and adoption.bundle_id == bundle:
            before += 1
            continue
        row = adoption.selected
        if not (
            adoption.status == "active"
            and bundle
            and adoption.bundle_id == bundle
            and row is not None
            and row.bundle_id == bundle
            and row.value == expected
        ):
            missing.append(f"setting:{key}:verified_dated_row")
    if before == len(_D06_POLICIES):
        return {"status": "before_adoption", "missing_facts": []}
    missing.extend(
        (
            "ybs:signed_normal_year_assessment",
            "ybs:unique_income_reconciliation",
            "ybs:new_or_abnormal_operation_projection_review",
        )
    )
    return {"status": "review_required", "missing_facts": missing}


_D07_POLICIES = {
    "natural_person_limit": ("count", "integer", None),
    "control_votes": ("percent", "decimal", None),
    "material_owner": ("percent", "decimal", None),
    "one_owner_method": ("none", "text", "one material owner for Young and Beginning"),
    "entity_income": ("none", "text", "sole entity income"),
    "complete_owners": ("none", "text", "complete inventory and beneficial ownership evidence"),
    "active_producer": ("none", "text", "The qualifying material owner is an active producer."),
    "complex_structure_review": (
        "none",
        "text",
        "Refer trusts successors ambiguous control overlap and mixed structures for specialist review.",
    ),
    "no_credit_denial": ("none", "text", "This routing screen does not deny credit or decide Part 613 eligibility."),
}


def _d07_review(ctx: RuleContext, obligors: list[str], request_id: str) -> dict:
    """Report dated entity policy and evidence needs without granting clearance."""
    bundle = ctx.matched_release()
    missing = []
    values = {}
    before = 0
    for name, (unit, value_type, expected) in _D07_POLICIES.items():
        key = f"lender.d07.{name}"
        adoption = ctx.policy_adoption(key, unit=unit, selector="origination_date", value_type=value_type)
        if adoption.status == "before_adoption" and bundle and adoption.bundle_id == bundle:
            before += 1
            continue
        row = ctx.setting(key, unit=unit, selector="origination_date", value_type=value_type)
        if (
            adoption.status != "active"
            or adoption.bundle_id != bundle
            or row is None
            or not bundle
            or row.bundle_id != bundle
            or (expected is not None and row.value != expected)
        ):
            missing.append(f"setting:{key}:verified_dated_row")
        else:
            values[name] = row.value
    if before == len(_D07_POLICIES):
        return {"status": "before_adoption", "missing_facts": []}
    missing.extend(
        f"party:{party}:complete_owner_inventory_and_complex_structure_review"
        for party in obligors
        if ctx.fact("party", party, "party_kind") != "individual"
    )
    inventory = ctx.verified_ybs_owner_inventory(request_id) if len(values) == len(_D07_POLICIES) else None
    candidate = None
    if inventory is not None:
        subject, fact, owners, _, _, _ = inventory
        flags = fact.value
        if (
            subject in obligors
            and flags.get("complete") is True
            and all(flags.get(key) is False for key in ("ambiguous_control", "overlap", "mixed_structure"))
        ):
            candidate = _d07_numeric_candidate(owners, values)
    return {
        "status": "review_required",
        "missing_facts": missing,
        "candidate": candidate,
        "selected_thresholds": {
            key: str(values[key])
            for key in ("natural_person_limit", "control_votes", "material_owner")
            if key in values
        },
    }


def _d07_numeric_candidate(owners: dict, values: dict) -> dict | None:
    """Calculate only a provisional routing candidate from verified direct owners."""
    try:
        limit = values["natural_person_limit"]
        votes = Decimal(values["control_votes"])
        material = Decimal(values["material_owner"])
        if (
            type(limit) is not int
            or limit < 1
            or not (votes.is_finite() and material.is_finite())
            or not (0 <= votes <= 100 and 0 <= material <= 100)
        ):
            return None
        qualifying = [item for item in owners.values() if item[3] and item[2] * 100 >= material]
        return {
            "within_person_limit": len(owners) <= limit,
            "producer_control": sum((item[1] * 100 for item in qualifying), Decimal(0)) > votes,
            "material_active_producer": bool(qualifying),
        }
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None


def _dated_flags(
    ctx: RuleContext,
    dated: RuleContext,
    obligors: list[str],
    farmer_obligors: list[str],
    transaction_date: date,
) -> Result:
    tested = _individuals_to_test(ctx, farmer_obligors, transaction_date)
    ages = []
    years_farming = []
    for party_id in tested:
        born = ctx.fact("party", party_id, "date_of_birth")
        if not isinstance(born, date) or born > transaction_date:
            raise InvalidChronology(f"party:{party_id}:date_of_birth")
        began = ctx.fact("party", party_id, "year_began_farming")
        if type(began) is not int or began > transaction_date.year:
            raise InvalidChronology(f"party:{party_id}:year_began_farming")
        ages.append(_age(born, transaction_date))
        years_farming.append(transaction_date.year - began)
    binding = dated.binding_status()
    if binding == "review":
        raise MissingFact("setting", "binding", "matched_release")
    if binding == "legacy":
        young_limit = dated.param("ybs_young_max_age")
        beginning_limit = dated.param("ybs_beginning_max_years")
        income_limit = dated.param("ybs_small_max_income")
    else:
        selected = []
        for key, unit, kind in (
            ("policy.native.ybs_young_max_age", "year", "integer"),
            ("policy.native.ybs_beginning_max_years", "year", "integer"),
            ("policy.native.ybs_small_max_income", "USD", "decimal"),
        ):
            row = dated.setting(key, unit=unit, selector="origination_date", value_type=kind)
            if row is None:
                raise MissingFact("setting", key, "verified_dated_row")
            selected.append(row)
        young_limit, beginning_limit, income_limit = (row.value for row in selected)
        if young_limit < 0 or beginning_limit < 0 or income_limit <= 0:
            raise MissingFact("setting", "ybs.thresholds", "supported_values")
    young = bool(ages) and min(ages) <= young_limit
    beginning = bool(years_farming) and min(years_farming) <= beginning_limit

    # Do not deduct receipts without a common source ID (f02-review-rules-fca-shared-farm-income).
    income_values = [
        _gross_cash_farm_income(ctx, party_id, transaction_date if binding == "matched" else None)
        for party_id in obligors
    ]
    aggregate = sum((value for value, _ in income_values), Decimal(0))
    undated_proxy = any(proxy for _, proxy in income_values)
    eligible_small = any(
        ctx.fact("party", party_id, "party_kind") == "individual" or ctx.fact("party", party_id, "closely_held") == "Y"
        for party_id in farmer_obligors
    )
    small = eligible_small and aggregate < income_limit
    if small and not tested and transaction_date < date(2026, 1, 1):
        raise HistoricEntityPolicyReview

    outcome = YBS if (young or beginning or small) else NOT_YBS
    if binding == "matched":
        guidance = dated.setting(
            "ybs.fca.small_income_guidance", unit="none", selector="origination_date", value_type="object"
        )
        guidance_amount = None
        if guidance is not None and isinstance(guidance.value, dict):
            value = guidance.value
            if value.get("measure") == "gross_cash_farm_income" and value.get("operator") == "lt":
                try:
                    amount = Decimal(value["amount_usd"])
                    if amount.is_finite() and amount > 0:
                        guidance_amount = amount
                except (KeyError, TypeError, ValueError, InvalidOperation):
                    pass
        guidance_matches = guidance_amount is not None
        return Result(
            outcome,
            details={
                "scope_status": "included",
                "small_income_guidance": "matched" if guidance_matches else "review_required",
                "small_income_guidance_row": guidance.row_id if guidance is not None else None,
                "local_threshold_matches_guidance": guidance_matches and income_limit == guidance_amount,
                "transaction_date": transaction_date.isoformat(),
                "young": young,
                "beginning": beginning,
                "small": small,
                "aggregate_income": str(aggregate),
                "qualifying_party_ids": sorted(tested),
                "primary_obligor_party_ids": sorted(obligors),
                "joined_evidence_status": "review_required",
                "joined_evidence_missing": [
                    "ybs:normal_year_and_source_identity:verified",
                    "ybs:experience_start_date:verified",
                    *(["ybs:completed_year_period:verified"] if undated_proxy else []),
                ],
                "candidate_young": young,
                "candidate_beginning": beginning,
                "candidate_small": small,
                "candidate_income": str(aggregate),
                "experience_basis": "calendar_year_approximation",
                "income_basis": (
                    "sole_undated_statement_unverified_proxy"
                    if undated_proxy
                    else "latest_period_end_not_after_origination_unverified_normal_year"
                ),
                "income_completed_year_evidence": "review_required" if undated_proxy else "selected_dated_statement",
                "settings": [
                    {
                        key: getattr(row, key)
                        for key in ("bundle_id", "key", "row_id", "source", "as_of", "start", "end", "unit", "selector")
                    }
                    for row in selected + ([guidance] if guidance is not None else [])
                ],
            },
            rationale=(
                "The candidate flags are a local screen. Precise experience and signed normal-year "
                "source evidence need review."
            ),
            cites=CITES,
        )
    return Result(
        outcome,
        details={
            "scope_status": "included",
            "young": young,
            "beginning": beginning,
            "small": small,
            "qualifying_party_ids": sorted(tested),
            "primary_obligor_party_ids": sorted(obligors),
            "aggregate_income": str(aggregate),
            "transaction_date": transaction_date.isoformat(),
        },
        rationale=(
            f"On {transaction_date.isoformat()} the loan is young: {_yes(young)}, beginning: {_yes(beginning)}, "
            f"small: {_yes(small)} (gross cash farm income {aggregate} against the limit {income_limit}). "
            f"The loan is {'a YBS loan' if outcome == YBS else 'not a YBS loan'}."
        ),
        cites=CITES,
    )


def _transaction_date(ctx: RuleContext, credit_request_id: str) -> date:
    loans = ctx.children("credit_request", credit_request_id, "loan")
    if loans:
        dates = set()
        for loan in loans:
            actual = ctx.fact("loan", loan, "consummated_at")
            if not isinstance(actual, datetime) or actual.tzinfo is None:
                raise InvalidLoanDate(f"loan:{loan}:consummated_at")
            actual_day = actual.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
            if actual_day > ctx.as_of:
                raise InvalidLoanDate(f"loan:{loan}:consummated_at")
            dates.add(actual_day)
        if len(dates) != 1:
            raise InvalidLoanDate(f"credit_request:{credit_request_id}:loan_made_date")
        return dates.pop()
    expected = ctx.fact("credit_request", credit_request_id, "expected_closing_date", default=None)
    if expected is None:
        return ctx.as_of
    if type(expected) is not date:
        raise MissingFact("credit_request", credit_request_id, "expected_closing_date")
    return expected


def _primary_obligors(ctx: RuleContext, application_id: str) -> list[str]:
    """Return the parties that sign the note with primary liability, in the order of the rows."""
    obligors: list[str] = []
    for link_id in ctx.children("application", application_id, "application_party"):
        # A guarantor never counts, also when it signs with primary liability.
        if ctx.fact("application_party", link_id, "role") == "guarantor":
            continue
        if not ctx.fact("application_party", link_id, "signs_note"):
            continue
        if ctx.fact("application_party", link_id, "liability") != "primary":
            continue
        party_id = ctx.parent("application_party", link_id, "party")
        if party_id not in obligors:
            obligors.append(party_id)
    return obligors


def _individuals_to_test(ctx: RuleContext, obligors: list[str], on: date) -> list[str]:
    """Return the individuals whose age and experience count for the young and beginning flags."""
    tested: list[str] = []
    for party_id in obligors:
        if ctx.fact("party", party_id, "party_kind") == "individual":
            candidates = [party_id]
        elif ctx.fact("party", party_id, "closely_held") == "Y":
            candidates = _influential_owners(ctx, party_id, on)
        else:
            # An entity that is not closely held never qualifies through its owners.
            candidates = []
        for candidate in candidates:
            if candidate not in tested:
                tested.append(candidate)
    return tested


def _influential_owners(ctx: RuleContext, entity_id: str, on: date) -> list[str]:
    """Return the individuals that own the entity and have material influence on it."""
    owners: list[str] = []
    relationships = ctx.children("party", entity_id, "party_relationship")
    if not relationships:
        raise MissingFact("party", entity_id, "child:party_relationship")
    for relationship_id in relationships:
        if not is_effective(ctx, relationship_id, on):
            continue
        if ctx.fact("party_relationship", relationship_id, "relationship_type") != "owns":
            continue
        # The list also holds the rows in which the entity owns another party. Those do not count.
        if ctx.parent("party_relationship", relationship_id, "to_party") != entity_id:
            continue
        if ctx.fact("party_relationship", relationship_id, "material_influence") != "Y":
            continue
        owner_id = ctx.parent("party_relationship", relationship_id, "from_party")
        # Only one level of look-through: an owner that is an entity adds nobody (more restrictive reading).
        if ctx.fact("party", owner_id, "party_kind") == "individual" and _is_farmer(ctx, owner_id):
            owners.append(owner_id)
    return owners


def _gross_cash_farm_income(ctx: RuleContext, party_id: str, on: date | None = None) -> tuple[Decimal, bool]:
    """Return income and whether it is a sole undated local proxy."""
    statements = [
        statement_id
        for statement_id in ctx.children("party", party_id, "financial_statement")
        if ctx.fact("financial_statement", statement_id, "statement_type", default=None) != "balance_sheet"
    ]
    undated_proxy = False
    if on is not None:
        all_statements = statements
        statements = [
            statement_id
            for statement_id in all_statements
            if (end := ctx.fact("financial_statement", statement_id, "period_end", default=None)) is not None
            and isinstance(end, date)
            and end <= on
        ]
        if not statements and len(all_statements) == 1:
            only = all_statements[0]
            if ctx.fact("financial_statement", only, "period_end", default=None) is None:
                statements = [only]
                undated_proxy = True
    if not statements:
        raise MissingFact("party", party_id, "financial_statement")
    newest = statements[0]
    if len(statements) > 1:
        # The period end decides only when there is a choice. On a tie, the first statement stays.
        newest_end = ctx.fact("financial_statement", newest, "period_end")
        for statement_id in statements[1:]:
            period_end = ctx.fact("financial_statement", statement_id, "period_end")
            if period_end > newest_end:
                newest, newest_end = statement_id, period_end
    return ctx.fact("financial_statement", newest, "gross_cash_farm_income"), undated_proxy


def _age(born: date, on: date) -> int:
    """Return the age in whole years. The birthday on the day counts as reached."""
    before_birthday = (on.month, on.day) < (born.month, born.day)
    return on.year - born.year - int(before_birthday)


def _yes(flag: bool) -> str:
    return "yes" if flag else "no"
