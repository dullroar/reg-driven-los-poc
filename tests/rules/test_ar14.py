"""AR-14 young, beginning and small farmer flags. Each test changes one thing in the usual context.

The usual context: one application APP1 with one credit request CR1. The transaction date is 2027-03-01.
It is the fact `expected_closing_date` and also the evaluation date. The default party makes no flag
true: age 57, 37 years of farming, and a gross cash farm income of 500000.00.
"""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.base import RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-14")

DATE = date(2027, 3, 1)
OLD = date(1970, 1, 1)
PARAMS = {
    "ybs_young_max_age": 35,
    "ybs_beginning_max_years": 10,
    "ybs_small_max_income": Decimal("350000.00"),
}
DETAIL_KEYS = {
    "young",
    "beginning",
    "small",
    "qualifying_party_ids",
    "primary_obligor_party_ids",
    "aggregate_income",
    "transaction_date",
    "scope_status",
}


def person(
    party_id, *, role="borrower", liability="primary", signs_note=True, born=OLD, began=1990, income="500000.00"
):
    """An individual on the application. `income` is a text, None (no statement) or [(period_end, text)]."""
    facts = {
        "party_kind": "individual",
        "date_of_birth": born,
        "year_began_farming": began,
        "owns_agricultural_land": "Y",
        "produces_agricultural_products": "N",
    }
    return {
        "id": party_id,
        "link": {"role": role, "liability": liability, "signs_note": signs_note},
        "facts": {name: value for name, value in facts.items() if value is not None},
        "income": income,
    }


def entity(party_id, *, closely_held="Y", income="500000.00", role="borrower"):
    """A legal entity on the application that signs the note with primary liability."""
    return {
        "id": party_id,
        "link": {"role": role, "liability": "primary", "signs_note": True},
        "facts": {
            "party_kind": "legal_entity",
            "closely_held": closely_held,
            "owns_agricultural_land": "Y",
            "produces_agricultural_products": "N",
        },
        "income": income,
    }


def owner(party_id, entity_id, *, born=OLD, began=1990, influence="Y", relationship_type="owns"):
    """An individual that is not on the application and that has a relationship to an entity."""
    return {
        "id": party_id,
        "entity": entity_id,
        "facts": {
            "party_kind": "individual",
            "date_of_birth": born,
            "year_began_farming": began,
            "owns_agricultural_land": "Y",
            "produces_agricultural_products": "N",
        },
        "relationship": {"relationship_type": relationship_type, "material_influence": influence},
    }


def statements(income):
    if income is None:
        return []
    if isinstance(income, str):
        return [(date(2026, 12, 31), income)]
    return list(income)


def context(*parties, owners=(), on=DATE, as_of=None, closing=True, purpose="agricultural", request_facts=None):
    """Build the context. `on` is the transaction date; `closing=False` leaves out `expected_closing_date`.

    `purpose` is the AR-01 outcome of the credit request.
    """
    facts = {("credit_request", "CR1"): {"expected_closing_date": on} if closing else {}}
    facts[("credit_request", "CR1")].update(
        scoped_request(basis=ybs_scope(filing_year=(as_of or on).year)) if request_facts is None else request_facts
    )
    links = []
    children = {("application", "APP1", "application_party"): links}
    parents = {("credit_request", "CR1", "application"): "APP1"}
    for party in parties:
        party_id = party["id"]
        link_id = f"AP-{party_id}"
        links.append(link_id)
        facts[("application_party", link_id)] = dict(party["link"])
        parents[("application_party", link_id, "party")] = party_id
        parents[("application_party", link_id, "application")] = "APP1"
        facts[("party", party_id)] = dict(party["facts"])
        statement_ids = []
        for number, (period_end, amount, *statement_type) in enumerate(statements(party["income"]), start=1):
            statement_id = f"FS-{party_id}-{number}"
            statement_ids.append(statement_id)
            facts[("financial_statement", statement_id)] = {
                "period_end": period_end,
                "statement_type": statement_type[0] if statement_type else "income_statement",
            }
            if amount is not None:
                facts[("financial_statement", statement_id)]["gross_cash_farm_income"] = Decimal(amount)
            parents[("financial_statement", statement_id, "party")] = party_id
        children[("party", party_id, "financial_statement")] = statement_ids
    for item in owners:
        relationship_id = f"R-{item['id']}-{item['entity']}"
        facts[("party", item["id"])] = dict(item["facts"])
        facts[("party_relationship", relationship_id)] = dict(item["relationship"])
        parents[("party_relationship", relationship_id, "from_party")] = item["id"]
        parents[("party_relationship", relationship_id, "to_party")] = item["entity"]
        for side in (item["id"], item["entity"]):
            children.setdefault(("party", side, "party_relationship"), []).append(relationship_id)
    return RuleContext.for_test(
        as_of=as_of or on,
        facts=facts,
        children=children,
        parents=parents,
        params=PARAMS,
        outcomes={("AR-01", "CR1"): purpose},
    )


def run(ctx):
    return evaluate("AR-14", ctx, "CR1")


def ybs_scope(**changes):
    return {
        "filing_year": 2027,
        "lending_title": "title_i",
        "loan_type": "real_estate_mortgage",
        "record_type": "loan",
        "filing_treatment": "included",
        "supporting_document": "DEMO-YBS-2027",
        **changes,
    }


def farmer(party_id, *, owns="N", produces="N", **kwargs):
    item = person(party_id, **kwargs)
    item["facts"].update(owns_agricultural_land=owns, produces_agricultural_products=produces)
    return item


def scoped_request(*, authority="producer", basis=None):
    result = {"fca_lending_authority": authority}
    if basis is not None:
        result["ybs_reporting_basis"] = basis
    return result


@pytest.mark.parametrize(("owns", "produces"), [("Y", "N"), ("N", "Y")])
def test_ybs_consumer_farmer_scope_accepts_each_qualified_branch(owns, produces):
    party = farmer("P1", owns=owns, produces=produces, born=date(2000, 1, 1))
    result = run(context(party, purpose="consumer", request_facts=scoped_request(basis=ybs_scope())))
    assert result.outcome == "ybs" and result.details["young"] is True


@pytest.mark.spec("AT-32")
def test_ybs_documented_nonfarmer_rural_home_requires_actual_borrower_facts():
    party = farmer("P1", born=None, began=None, income=None)
    basis = ybs_scope(loan_type="rural_home", filing_treatment="excluded")
    ctx = context(party, purpose="consumer", request_facts=scoped_request(authority="rural_home_613_3030", basis=basis))
    assert run(ctx).outcome == "not_applicable"
    assert "party:P1:owns_agricultural_land" in ctx.facts_read
    assert "party:P1:produces_agricultural_products" in ctx.facts_read
    assert "credit_request:CR1:ybs_reporting_basis" in ctx.facts_read


@pytest.mark.parametrize(
    "basis",
    [
        None,
        ybs_scope(filing_year=2026),
        ybs_scope(lending_title="title_iii"),
        ybs_scope(loan_type="unsupported"),
        ybs_scope(record_type="unsupported"),
        ybs_scope(supporting_document=""),
    ],
)
@pytest.mark.spec("AT-32")
def test_ybs_consumer_farmer_missing_or_unverified_filing_scope_is_indeterminate(basis):
    party = farmer("P1", produces="Y")
    assert run(context(party, purpose="consumer", request_facts=scoped_request(basis=basis))).outcome == "indeterminate"


@pytest.mark.spec("AT-32")
def test_ybs_unknown_farming_status_is_not_proved_nonfarmer():
    party = farmer("P1", owns="Unknown")
    basis = ybs_scope(loan_type="rural_home", filing_treatment="excluded")
    result = run(
        context(party, purpose="consumer", request_facts=scoped_request(authority="rural_home_613_3030", basis=basis))
    )
    assert result.outcome == "indeterminate"


def test_ybs_consumer_joint_nonfarmer_does_not_make_farmer_loan_young():
    producer = farmer("P1", produces="Y", began=1990, income="500000.00")
    nonfarmer = farmer("P2", born=date(2000, 1, 1), began=1990, income="500000.00")
    result = run(context(producer, nonfarmer, purpose="consumer", request_facts=scoped_request(basis=ybs_scope())))
    assert result.outcome == "not_ybs" and result.details["young"] is False


def test_ybs_proved_scope_does_not_depend_on_reg_z_purpose_outcome():
    party = farmer("P1", produces="Y", born=date(2000, 1, 1))
    result = run(context(party, purpose="indeterminate", request_facts=scoped_request(basis=ybs_scope())))
    assert result.outcome == "ybs" and result.details["young"] is True


def test_ybs_scope_included_is_distinct_from_missing_flag_input():
    party = farmer("P1", produces="Y", born=None)
    result = run(context(party, purpose="consumer", request_facts=scoped_request(basis=ybs_scope())))
    assert result.outcome == "indeterminate"
    assert result.details["scope_status"] == "included"
    assert "party:P1:date_of_birth" in result.missing_facts


def test_ybs_scope_missing_filing_basis_names_first_missing_input():
    party = farmer("P1", produces="Y")
    result = run(context(party, purpose="consumer", request_facts=scoped_request()))
    assert result.outcome == "indeterminate"
    assert result.details["scope_status"] == "unresolved"
    assert result.missing_facts == ("credit_request:CR1:ybs_reporting_basis",)


def test_documented_nonfarmer_consumer_loan_is_not_applicable():
    party = farmer("P1", born=None, began=None, income=None)
    basis = ybs_scope(loan_type="rural_home", filing_treatment="excluded")
    ctx = context(party, purpose="consumer", request_facts=scoped_request(authority="rural_home_613_3030", basis=basis))
    result = run(ctx)
    assert result.outcome == "not_applicable"
    assert result.details["scope_status"] == "excluded"
    assert result.missing_facts == ()


def test_an_undecided_primary_purpose_does_not_override_ybs_scope():
    result = run(context(person("P1"), purpose="indeterminate"))
    assert result.outcome == "not_ybs"


def test_a_business_loan_is_tested_as_before():
    assert run(context(person("P1"), purpose="business_commercial")).outcome == "not_ybs"


def test_a_newer_balance_sheet_does_not_replace_an_income_statement():
    income = [(date(2026, 12, 31), "200000", "tax_return"), (date(2027, 2, 28), None, "balance_sheet")]
    assert run(context(person("P1", income=income))).details["small"] is True


@pytest.mark.parametrize("bounds", [{"effective_to": date(2027, 2, 28)}, {"effective_from": date(2027, 3, 2)}])
def test_an_inactive_owner_does_not_count_at_closing(bounds):
    item = owner("P1", "E1", born=date(1995, 1, 1))
    item["relationship"].update(bounds)
    result = run(context(entity("E1"), owners=[item], as_of=date(2027, 2, 1)))
    assert result.details["young"] is False


def test_a_party_with_no_flag_is_not_ybs_and_the_details_have_the_fixed_keys():
    result = run(context(person("P1")))
    assert result.outcome == "not_ybs"
    assert set(result.details) == DETAIL_KEYS
    assert result.details["young"] is False
    assert result.details["beginning"] is False
    assert result.details["small"] is False
    assert result.details["qualifying_party_ids"] == ["P1"]
    assert result.details["primary_obligor_party_ids"] == ["P1"]
    assert result.details["aggregate_income"] == "500000.00"
    assert result.details["transaction_date"] == "2027-03-01"


@pytest.mark.parametrize(("on", "young"), [(date(2027, 6, 14), True), (date(2027, 6, 15), False)])
def test_age_35_is_young_and_age_36_on_the_birthday_is_not(on, young):
    result = run(context(person("P1", born=date(1991, 6, 15)), on=on))
    assert result.details["young"] is young
    assert result.outcome == ("ybs" if young else "not_ybs")


@pytest.mark.parametrize(("born", "young"), [(date(1992, 6, 15), True), (date(1991, 6, 15), False)])
def test_the_birthday_on_the_transaction_date_counts_as_reached(born, young):
    result = run(context(person("P1", born=born), on=date(2027, 6, 15)))
    assert result.details["young"] is young


@pytest.mark.parametrize(
    ("first", "second", "small", "aggregate"),
    [
        ("200000.00", "160000.00", False, "360000.00"),
        ("189999.99", "160000.00", True, "349999.99"),
        ("190000.00", "160000.00", False, "350000.00"),
    ],
)
def test_small_sums_the_primary_obligors_and_ignores_the_guarantor(first, second, small, aggregate):
    ctx = context(
        person("P1", income=first),
        person("P2", role="co_borrower", income=second),
        person("G1", role="guarantor", liability="secondary", income="900000.00"),
    )
    result = run(ctx)
    assert result.details["small"] is small
    assert result.details["aggregate_income"] == aggregate
    assert result.details["primary_obligor_party_ids"] == ["P1", "P2"]
    assert result.outcome == ("ybs" if small else "not_ybs")


@pytest.mark.parametrize(("began", "beginning"), [(2017, True), (2016, False)])
def test_ten_years_of_farming_is_beginning_and_eleven_is_not(began, beginning):
    result = run(context(person("P1", began=began)))
    assert result.details["beginning"] is beginning
    assert result.outcome == ("ybs" if beginning else "not_ybs")


def test_a_closely_held_llc_looks_through_to_an_owner_with_material_influence():
    result = run(context(entity("E1"), owners=[owner("O1", "E1", born=date(1996, 7, 1))]))
    assert result.details["young"] is True
    assert result.details["qualifying_party_ids"] == ["O1"]
    assert result.details["primary_obligor_party_ids"] == ["E1"]
    assert result.outcome == "ybs"


def test_an_owner_without_material_influence_does_not_count():
    result = run(context(entity("E1"), owners=[owner("O1", "E1", born=date(1996, 7, 1), influence="N")]))
    assert result.details["young"] is False
    assert result.details["qualifying_party_ids"] == []
    assert result.outcome == "not_ybs"


def test_a_relationship_other_than_ownership_does_not_count():
    young_officer = owner("O1", "E1", born=date(1996, 7, 1), relationship_type="officer_of")
    result = run(context(entity("E1"), owners=[young_officer]))
    assert result.details["young"] is False
    assert result.details["qualifying_party_ids"] == []


def test_the_owner_of_a_closely_held_entity_can_make_the_loan_beginning():
    result = run(context(entity("E1"), owners=[owner("O1", "E1", began=2020)]))
    assert result.details["beginning"] is True
    assert result.outcome == "ybs"


def test_an_entity_that_is_not_closely_held_adds_nobody():
    young_new_owner = owner("O1", "E1", born=date(1996, 7, 1), began=2020)
    result = run(context(entity("E1", closely_held="N"), owners=[young_new_owner]))
    assert result.details["young"] is False
    assert result.details["beginning"] is False
    assert result.details["qualifying_party_ids"] == []
    assert result.outcome == "not_ybs"


def test_an_entity_that_signs_alone_gives_its_own_income():
    result = run(context(entity("E1", income="300000.00"), owners=[owner("O1", "E1")]))
    assert result.details["small"] is True
    assert result.details["aggregate_income"] == "300000.00"
    assert result.outcome == "ybs"


def test_closely_held_entity_small_income_does_not_require_a_material_owner():
    result = run(context(entity("E1", income="100000.00"), owners=[owner("O1", "E1", influence="N")]))
    assert result.details["young"] is False
    assert result.details["beginning"] is False
    assert result.details["small"] is True


def test_actual_loan_date_supersedes_planned_date():
    ctx = context(person("P1", born=date(1991, 3, 2)), on=date(2027, 3, 1), as_of=date(2027, 3, 2))
    ctx._source._children[("credit_request", "CR1", "loan")] = ["L1"]
    ctx._source._facts[("loan", "L1")] = {"consummated_at": datetime(2027, 3, 2, 18, tzinfo=UTC)}
    result = run(ctx)
    assert result.details["transaction_date"] == "2027-03-02"
    assert result.details["young"] is False


def test_historical_loan_date_requires_effective_parameter_rows():
    ctx = context(
        person("P1"),
        on=date(2025, 12, 31),
        as_of=date(2027, 3, 1),
        request_facts=scoped_request(basis=ybs_scope(filing_year=2025)),
    )
    ctx._source.param = lambda name, day: (PARAMS[name], f"2026:{name}") if day >= date(2026, 1, 1) else None
    result = run(ctx)
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("parameter:ybs_young_max_age:value",)


def test_bookletter_parameter_rows_start_in_2024(rt):
    for year, expected in ((2023, "indeterminate"), (2024, "not_ybs")):
        ctx = context(
            person("P1"),
            on=date(year, 6, 1),
            as_of=date(2027, 3, 1),
            request_facts=scoped_request(basis=ybs_scope(filing_year=year)),
        )
        ctx._source.param = rt.params.get
        result = run(ctx)
        assert result.outcome == expected
        if year == 2024:
            assert all(ctx.params_read[name] for name in PARAMS)


def test_pre_2026_new_entity_small_interpretation_needs_policy_review():
    ctx = context(
        entity("E1", income="100000"),
        owners=[owner("O1", "E1", influence="N")],
        on=date(2025, 6, 1),
        as_of=date(2027, 3, 1),
        request_facts=scoped_request(basis=ybs_scope(filing_year=2025)),
    )
    result = run(ctx)
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ()
    assert "policy review" in result.rationale


def test_experience_uses_recorded_year_when_anniversary_day_is_unavailable():
    result = run(context(person("P1", began=2017), on=date(2027, 3, 1)))
    assert result.details["beginning"] is True


@pytest.mark.parametrize(
    ("changes", "attribute"),
    [
        ({"born": date(2027, 3, 2)}, "date_of_birth"),
        ({"began": 2028}, "year_began_farming"),
    ],
)
def test_impossible_borrower_chronology_needs_review(changes, attribute):
    result = run(context(person("P1", **changes)))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ()
    assert result.details["invalid_fact"] == f"party:P1:{attribute}"


def test_ybs_public_entity_does_not_qualify_even_with_low_income():
    result = run(context(entity("E1", closely_held="N", income="100000.00")))
    assert result.outcome == "not_ybs"
    assert not any(result.details[flag] for flag in ("young", "beginning", "small"))


def test_ybs_nonfarmer_influential_owner_does_not_qualify_entity():
    item = owner("O1", "E1", born=date(2000, 1, 1))
    item["facts"].update(owns_agricultural_land="N", produces_agricultural_products="N")
    result = run(context(entity("E1", income="100000.00"), owners=[item]))
    assert result.outcome == "ybs" and result.details["young"] is False
    assert result.details["beginning"] is False and result.details["small"] is True


def test_ybs_unknown_influential_owner_farmer_status_is_unresolved():
    item = owner("O1", "E1", born=date(2000, 1, 1))
    item["facts"].pop("owns_agricultural_land")
    item["facts"]["produces_agricultural_products"] = "N"
    result = run(context(entity("E1", income="100000.00"), owners=[item]))
    assert result.outcome == "indeterminate" and result.details["scope_status"] == "included"


def test_ybs_closely_held_entity_with_no_owner_records_is_unresolved():
    result = run(context(entity("E1", income="100000.00")))
    assert result.outcome == "indeterminate" and result.details["scope_status"] == "included"
    assert "party:E1:child:party_relationship" in result.missing_facts


@pytest.mark.parametrize("loan_type", [[], {}])
def test_ybs_malformed_loan_type_is_unresolved(loan_type):
    party = farmer("P1", produces="Y")
    result = run(context(party, request_facts=scoped_request(basis=ybs_scope(loan_type=loan_type))))
    assert result.outcome == "indeterminate" and result.details["scope_status"] == "unresolved"


@pytest.mark.parametrize("liability", ["primary", "secondary"])
def test_a_young_guarantor_does_not_make_the_loan_young_even_when_it_signs(liability):
    guarantor = person("G1", role="guarantor", liability=liability, born=date(2002, 1, 1), began=2025)
    result = run(context(person("P1"), guarantor))
    assert result.details["young"] is False
    assert result.details["beginning"] is False
    assert result.details["primary_obligor_party_ids"] == ["P1"]
    assert "G1" not in result.details["qualifying_party_ids"]
    assert result.outcome == "not_ybs"


@pytest.mark.parametrize("change", [{"signs_note": False}, {"liability": "secondary"}])
def test_a_party_that_is_not_a_primary_note_signer_does_not_count(change):
    young_party = person("P2", role="co_borrower", born=date(2002, 1, 1), began=2025, **change)
    result = run(context(person("P1"), young_party))
    assert result.details["young"] is False
    assert result.details["beginning"] is False
    assert result.details["primary_obligor_party_ids"] == ["P1"]


def test_no_primary_obligor_is_indeterminate():
    assert run(context(person("P1", signs_note=False))).outcome == "indeterminate"


def test_no_statement_for_a_primary_obligor_is_indeterminate():
    assert run(context(person("P1", income=None))).outcome == "indeterminate"


def test_the_newest_statement_by_period_end_gives_the_income():
    income = [(date(2026, 12, 31), "200000.00"), (date(2025, 12, 31), "900000.00")]
    result = run(context(person("P1", income=income)))
    assert result.details["aggregate_income"] == "200000.00"
    assert result.details["small"] is True


def test_a_missing_date_of_birth_is_indeterminate_and_names_the_fact():
    result = run(context(person("P1", born=None)))
    assert result.outcome == "indeterminate"
    assert "party:P1:date_of_birth" in result.missing_facts


def test_the_expected_closing_date_is_the_transaction_date():
    result = run(context(person("P1", born=date(1991, 6, 15)), on=date(2027, 6, 14), as_of=date(2027, 3, 1)))
    assert result.details["transaction_date"] == "2027-06-14"
    assert result.details["young"] is True


def test_without_an_expected_closing_date_the_evaluation_date_is_the_transaction_date():
    result = run(context(person("P1"), on=date(2027, 3, 1), closing=False))
    assert result.details["transaction_date"] == "2027-03-01"
    assert result.outcome == "not_ybs"
