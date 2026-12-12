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
holds only the share of the party, so the rule adds the facts as they are. The loan transaction date is
`expected_closing_date`, else the evaluation date. The booking snapshot freezes the result (103).

Subject: a credit request. Reads: reporting scope evidence and `expected_closing_date` of the credit request;
`role`, `liability` and `signs_note` of each `application_party` row; `party_kind`, `closely_held`, `date_of_birth` and
`year_began_farming` of the parties; `relationship_type` and `material_influence` of the `party_relationship`
rows of a closely held entity; `period_end` and `gross_cash_farm_income` of the newest `financial_statement`
of each primary obligor. AR-10 is a dependency for the order of the engine only.
"""

from datetime import date
from decimal import Decimal

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.rules.relationships import is_effective
from los.spec import implements

YBS = "ybs"
NOT_YBS = "not_ybs"
NOT_APPLICABLE = "not_applicable"
OUTCOMES = (YBS, NOT_YBS, NOT_APPLICABLE, INDETERMINATE)

CITES = ("FCA YBS reporting guidance", "12 CFR 614.4165")


@rule("AR-14", subject="credit_request", depends_on=("AR-01", "AR-10"), version="3", outcomes=OUTCOMES)
@implements("AR-14", "095", "096", "097", "098", "099", "100", "101", "102")
def ybs(ctx: RuleContext, credit_request_id: str) -> Result:
    try:
        application_id = ctx.parent("credit_request", credit_request_id, "application")
        transaction_date = _transaction_date(ctx, credit_request_id)
        obligors = _primary_obligors(ctx, application_id)
        if not obligors:
            raise MissingFact("application", application_id, "primary_obligor")
        scope, farmer_obligors = _scope(ctx, credit_request_id, obligors, transaction_date)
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
        return _flags(ctx, obligors, farmer_obligors, transaction_date)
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


def _flags(ctx: RuleContext, obligors: list[str], farmer_obligors: list[str], transaction_date: date) -> Result:
    tested = _individuals_to_test(ctx, farmer_obligors, transaction_date)
    ages = [_age(ctx.fact("party", party_id, "date_of_birth"), transaction_date) for party_id in tested]
    years_farming = [transaction_date.year - ctx.fact("party", party_id, "year_began_farming") for party_id in tested]
    young = bool(ages) and min(ages) <= ctx.param("ybs_young_max_age")
    beginning = bool(years_farming) and min(years_farming) <= ctx.param("ybs_beginning_max_years")

    # Do not deduct receipts without a common source ID (f02-review-rules-fca-shared-farm-income).
    aggregate = sum((_gross_cash_farm_income(ctx, party_id) for party_id in obligors), Decimal(0))
    income_limit = ctx.param("ybs_small_max_income")
    small = bool(tested) and aggregate < income_limit

    outcome = YBS if (young or beginning or small) else NOT_YBS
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


def _gross_cash_farm_income(ctx: RuleContext, party_id: str) -> Decimal:
    """Return the income from the newest statement that can carry income."""
    statements = [
        statement_id
        for statement_id in ctx.children("party", party_id, "financial_statement")
        if ctx.fact("financial_statement", statement_id, "statement_type", default=None) != "balance_sheet"
    ]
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
    return ctx.fact("financial_statement", newest, "gross_cash_farm_income")


def _age(born: date, on: date) -> int:
    """Return the age in whole years. The birthday on the day counts as reached."""
    before_birthday = (on.month, on.day) < (born.month, born.day)
    return on.year - born.year - int(before_birthday)


def _yes(flag: bool) -> str:
    return "yes" if flag else "no"
