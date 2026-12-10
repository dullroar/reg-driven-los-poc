"""Independent scenario oracles for the Regulation X coverage boundary."""

from copy import deepcopy
from datetime import date

import pytest

from los.rules.base import DictSource, RuleContext

pytestmark = pytest.mark.spec("AR-20", "226")

LENDER = {
    "kind": "regulated_or_insured",
    "source": "Documented charter and actual advance",
    "maker_id": "lender",
    "federal_agency": "Farm Credit Administration",
    "funds_this_loan": True,
    "regulated_by_federal_agency": True,
}
LIEN = {"collateral_link_id": "L", "collateral_id": "P", "mode": "present", "structure_type": "one_to_four"}
ORDINARY = {"kind": "ordinary", "integrated_disclosure_applicable": True, "assistance_3h": False}
VACANT = {
    "kind": "vacant",
    "collateral_link_id": "L",
    "using_loan_proceeds": True,
    "placement_plan_complete": True,
    "settlement_date_kind": "actual",
    "settlement_date": "2027-03-01",
    "placement_on": "2029-03-01",
    "structure_loan_secured_by_property": False,
}
CONSTRUCTION = {
    "kind": "construction",
    "residential_1_4_construction": True,
    "temporary_financing": True,
    "new_or_rehab_1_4": True,
    "used_as_same_lender_permanent": False,
    "convertible_same_lender": False,
    "same_lender_permanent_commitment": False,
    "first_user_title_transfer": False,
    "bona_fide_builder": False,
    "term_start": "2027-03-01",
    "term_end": "2029-03-01",
}


class _AttestedTestSource(DictSource):
    def respa_executed_amount(self, _request, _as_of):
        return {"term_set_id": 1, "amount": "100000.00", "rate": "0"}

    def documented_request_fact(self, _request, _attribute, _version, value):
        return value.get("document_id") == "test-document"


def decide(
    *,
    tx=ORDINARY,
    lender=None,
    lien=LIEN,
    collateral=None,
    position=1,
    purpose="consumer",
    trid="covered",
    attested=True,
    stale=False,
    second_property=None,
    second_request=None,
):
    from los.rules.ar20_respa_coverage import respa_coverage
    from los.rules.respa_property import current_scope
    from los.rules.respa_transaction import scope_versions

    records = {
        "respa_transaction_basis": deepcopy(tx),
        "respa_property_basis": {"liens": [deepcopy(lien)], "all_security_documented": True},
        "respa_lender_basis": deepcopy(lender if lender is not None else {"limbs": [LENDER]}),
    }
    for record in records.values():
        record.update(source="Fictional staff evidence", request_id="R", as_of_date="2027-03-01")
        if attested:
            record["document_id"] = "test-document"
    facts = {
        ("credit_request", "R"): records,
        ("collateral", "P"): {
            "state": "IA",
            "has_structure": "Y",
            "residential_units": 1,
            "collateral_type": "dwelling_1_4",
            **(collateral or {}),
        },
        ("collateral_link", "L"): {"lien_position": position},
    }
    children = {("credit_request", "R", "collateral_link"): ("L",)}
    parents = {("collateral_link", "L", "collateral"): "P"}
    if second_property is not None:
        facts["collateral", "P2"] = {"state": "ON", "has_structure": "Y", "residential_units": 1}
        facts["collateral_link", "L2"] = {"lien_position": 1}
        children["credit_request", "R", "collateral_link"] = ("L", "L2")
        parents["collateral_link", "L2", "collateral"] = "P2"
        if second_property == "omitted":
            records["respa_property_basis"]["all_security_documented"] = False
        else:
            second = {"collateral_link_id": "L2", "collateral_id": "P2"}
            if second_property == "negative":
                second.update(mode="no_qualifying_security", negative_reason="outside_defined_state", country_code="CA")
            records["respa_property_basis"]["liens"].append(second)
    outcomes = {("AR-01", "R"): purpose, ("AR-04", "R"): trid}
    if second_request is not None:
        outcomes.update({("AR-01", "R2"): "consumer", ("AR-04", "R2"): "covered"})
        facts["credit_request", "R2"] = {key: {**deepcopy(value), "request_id": "R2"} for key, value in records.items()}
        facts["credit_request", "R2"]["respa_property_basis"]["liens"][0]["collateral_link_id"] = "L2"
        facts["collateral_link", "L2"] = {} if second_request == "missing_lien" else {"lien_position": 1}
        children["credit_request", "R2", "collateral_link"] = ("L2",)
        parents["collateral_link", "L2", "collateral"] = "P"
        if second_request == "missing_lender":
            del facts["credit_request", "R2"]["respa_lender_basis"]
    source = _AttestedTestSource(facts, children, parents, {}, outcomes)
    records["respa_transaction_basis"]["scope_snapshot"] = scope_versions(
        RuleContext(source, date(2027, 3, 1)), "R", records["respa_transaction_basis"]
    )
    if isinstance(records["respa_transaction_basis"].get("assistance_3h"), dict):
        records["respa_transaction_basis"]["assistance_terms_snapshot"] = source.respa_executed_amount(
            "R", date(2027, 3, 1)
        )
    if not stale:
        records["respa_property_basis"]["scope_snapshot"] = current_scope(RuleContext(source, date(2027, 3, 1)), "R")
    ctx = RuleContext(source, date(2027, 3, 1))
    if second_request is not None:
        sibling = facts["credit_request", "R2"]
        sibling["respa_transaction_basis"]["scope_snapshot"] = scope_versions(
            ctx, "R2", sibling["respa_transaction_basis"]
        )
        sibling["respa_property_basis"]["scope_snapshot"] = current_scope(ctx, "R2")
        assert respa_coverage(RuleContext(source, ctx.as_of), "R2").outcome == "indeterminate"
        ctx = RuleContext(source, ctx.as_of)
    return respa_coverage(ctx, "R"), ctx


@pytest.mark.spec("AT-47")
def test_respa_scope_independent_of_acreage_purpose_and_trid():
    for acres in (10, 30):
        result, ctx = decide(collateral={"acreage": acres})
        assert result.outcome == "covered"
        assert result.details["disclosure_route"] == "partial_trid"
        assert "collateral:P:acreage" not in ctx.facts_read
        assert ctx.outcomes_read["AR-01:R"] == "consumer"
    for purpose in ("business_commercial", "agricultural"):
        assert decide(purpose=purpose, attested=False)[0].outcome == "exempt"
    assert decide(purpose="indeterminate")[0].outcome == "indeterminate"
    result, _ = decide(trid="not_covered", tx={**ORDINARY, "integrated_disclosure_applicable": False})
    assert result.outcome == "covered"
    assert result.details["disclosure_route"] == "other"


@pytest.mark.spec("AT-48")
def test_respa_current_state_lien_and_exact_attestation():
    assert decide(collateral={"state": "PR"})[0].outcome == "covered"
    for case in ({"state": "ON"}, {"state": None}, {"residential_units": 5}):
        assert decide(collateral=case)[0].outcome == "indeterminate"
    for case in ({"position": None}, {"stale": True}, {"attested": False}):
        assert decide(**case)[0].outcome == "indeterminate"
    foreign = {
        **LIEN,
        "mode": "no_qualifying_security",
        "negative_reason": "outside_defined_state",
        "country_code": "CA",
    }
    assert decide(collateral={"state": "ON"}, lien=foreign)[0].outcome == "exempt"
    assert decide(lien=foreign)[0].outcome == "indeterminate"
    for unknown_state in ("ZZ", "Unknown", "", "Iowa"):
        assert decide(collateral={"state": unknown_state}, lien=foreign)[0].outcome == "indeterminate"
    incomplete_negative = {
        **LIEN,
        "mode": "no_qualifying_security",
        "negative_reason": "no_eligible_residential_improvement",
        "residential_scope_complete": True,
    }
    assert decide(collateral={"has_structure": "N", "residential_units": 0}, lien=incomplete_negative)[0].outcome == (
        "indeterminate"
    )
    assert decide(collateral={"residential_units": 12}, lien=incomplete_negative)[0].outcome == "indeterminate"
    coop = {**LIEN, "structure_type": "individual_cooperative", "individual_occupancy_interest": True}
    assert decide(collateral={"residential_units": 12}, lien=coop)[0].outcome == "covered"
    manufactured = {**LIEN, "structure_type": "manufactured_home"}
    property_type = {"collateral_kind": "manufactured_home", "collateral_type": "manufactured_home"}
    assert (
        decide(collateral={**property_type, "attached_to_real_property": "Y"}, lien=manufactured)[0].outcome
        == "covered"
    )
    assert (
        decide(collateral={**property_type, "attached_to_real_property": "N"}, lien=manufactured)[0].outcome
        == "indeterminate"
    )


@pytest.mark.parametrize(
    ("amount", "outcome"),
    [
        ("999999.99", "indeterminate"),
        ("1000000", "indeterminate"),
        ("1000000.01", "covered"),
    ],
)
def test_respa_creditor_annual_limb_is_strict(amount, outcome):
    limb = {
        "kind": "creditor_volume",
        "source": "Dated residential loan schedule",
        "maker_id": "lender",
        "funds_this_loan": True,
        "is_creditor": True,
        "state_agency_or_instrumentality": False,
        "annual_residential_real_estate_loans": amount,
        "period_start": "2026-01-01",
        "period_end": "2026-12-31",
        "annual_period_applies_to_this_loan": True,
    }
    assert decide(lender={"limbs": [limb]})[0].outcome == outcome
    assert decide(lender={"limbs": [{**limb, "state_agency_or_instrumentality": True}]})[0].outcome == "indeterminate"


def test_respa_federal_and_assignment_lender_limbs_are_separate():
    federal = {
        "kind": "federal_assistance",
        "source": "Federal guarantee on this loan",
        "federal_party_id": "identified-federal-agency",
        "applies_to_this_loan": True,
        "activity": "guaranteed",
    }
    agency = {
        "kind": "agency_sale_intent",
        "source": "Documented specific intended buyer",
        "originating_lender_id": "lender",
        "intended_sale": True,
        "buyer": "freddie_mac",
    }
    dealer = {
        "kind": "dealer_origination",
        "source": "Dealer origination",
        "dealer_id": "dealer",
        "originated_this_loan": True,
    }
    broker = {
        "kind": "broker_origination",
        "source": "Broker assignment",
        "broker_id": "broker",
        "originated_this_loan": True,
        "assignment_to_maker": True,
        "maker": {"maker_id": "lender", "basis": LENDER},
    }
    reverse = {
        "kind": "reverse_mortgage",
        "source": "Actual HECM issuer",
        "reverse_mortgage": True,
        "issued_by_maker": True,
        "maker": {"maker_id": "lender", "basis": LENDER},
    }
    for limb in (federal, agency, dealer, broker, reverse):
        assert decide(lender={"limbs": [limb, {"kind": "unmodeled"}]})[0].outcome == "covered"
    for limb in (
        {**broker, "maker": None},
        {**reverse, "maker": {"maker_id": "other", "basis": LENDER}},
        {**agency, "buyer": "private_investor"},
        {"kind": "federal_assistance", "applies": True, "source": "x"},
    ):
        assert decide(lender={"limbs": [limb]})[0].outcome == "indeterminate"
    contract = {**LIEN, "mode": "contract_property", "identified_in_funded_contract": True}
    tx = {"kind": "funded_land_contract"}
    funding = {
        "source": "Specific financing",
        "funded_this_contract": True,
        "maker": {"maker_id": "lender", "basis": LENDER},
    }
    assert decide(tx=tx, lien=contract, position=None)[0].outcome == "indeterminate"
    assert decide(tx=tx, lien=contract, position=None, lender={"contract_funding": funding})[0].outcome == "covered"


@pytest.mark.spec("AT-48")
def test_respa_bridge_construction_boundaries():
    assert decide(tx={"kind": "bridge"})[0].outcome == "indeterminate"
    bridge = {"kind": "bridge", "bridge_or_swing": True, "temporary_financing": True, "construction_financing": False}
    assert decide(tx={"kind": "bridge", "bridge_or_swing": True})[0].outcome == "indeterminate"
    assert decide(tx=bridge)[0].outcome == "exempt"
    assert decide(tx=CONSTRUCTION)[0].outcome == "covered"
    assert decide(tx={**CONSTRUCTION, "term_end": "2029-02-28"})[0].outcome == "exempt"
    assert decide(tx={**CONSTRUCTION, "bona_fide_builder": True})[0].outcome == "exempt"
    assert decide(tx={**CONSTRUCTION, "bona_fide_builder": None})[0].outcome == "indeterminate"
    for condition in (
        "first_user_title_transfer",
        "used_as_same_lender_permanent",
        "convertible_same_lender",
        "same_lender_permanent_commitment",
    ):
        assert decide(tx={**CONSTRUCTION, "term_end": "2028-03-01", condition: True})[0].outcome == "covered"


@pytest.mark.spec("AT-53")
def test_respa_vacant_placement_does_not_require_a_fictitious_existing_home():
    collateral = {"collateral_type": "unimproved_land", "has_structure": "N", "residential_units": None}
    future = {**LIEN, "mode": "future_structure", "financed_by_loan": True}
    assert decide(tx=VACANT, collateral=collateral, lien=future)[0].outcome == "covered"
    assert (
        decide(tx={**VACANT, "placement_on": "2029-03-02"}, collateral=collateral, lien=future)[0].outcome == "exempt"
    )
    assert (
        decide(tx={**VACANT, "settlement_date": None}, collateral=collateral, lien=future)[0].outcome == "indeterminate"
    )
    assert (
        decide(tx={**VACANT, "collateral_link_id": "other"}, collateral=collateral, lien=future)[0].outcome
        == "indeterminate"
    )
    assert (
        decide(
            tx={**VACANT, "structure_loan_secured_by_property": True, "settlement_date": None},
            collateral=collateral,
            lien=future,
        )[0].outcome
        == "covered"
    )
    assert (
        decide(
            tx={**VACANT, "using_loan_proceeds": False}, collateral=collateral, lien={**LIEN, "mode": "vacant_land"}
        )[0].outcome
        == "exempt"
    )
    empty_land = {**LIEN, "mode": "vacant_land"}
    no_construction = {**VACANT, "using_loan_proceeds": False}
    for sibling in ("omitted", "unknown"):
        result, _ = decide(tx=no_construction, collateral=collateral, lien=empty_land, second_property=sibling)
        assert result.outcome == "indeterminate"
    result, _ = decide(tx=no_construction, collateral=collateral, lien=empty_land, second_property="negative")
    assert result.outcome == "exempt"


@pytest.mark.spec("AT-53")
def test_respa_assumption_conversion_and_secondary_market_are_distinct():
    assumption = {"kind": "assumption", "existing_federally_related_loan": True, "approval_right": False}
    assert decide(tx=assumption)[0].outcome == "exempt"
    required = {**assumption, "approval_right": True, "approval_required": True}
    assert decide(tx=required)[0].outcome == "indeterminate"
    assert decide(tx={**required, "approval_obtained": True})[0].outcome == "covered"
    conversion = {"kind": "conversion", "existing_federally_related_loan": True, "consistent_with_original": True}
    assert decide(tx={**conversion, "new_note": False})[0].outcome == "exempt"
    assert decide(tx={**conversion, "new_note": True})[0].outcome == "covered"
    transfer = {
        "kind": "secondary_transfer",
        "bona_fide_secondary": True,
        "table_funded": False,
        "first_dealer_assignment": False,
    }
    assert decide(tx=transfer)[0].outcome == "exempt"
    assert decide(tx={**transfer, "table_funded": True})[0].outcome == "covered"
    assert decide(tx={**transfer, "first_dealer_assignment": True})[0].outcome == "covered"


@pytest.mark.spec("AT-53")
@pytest.mark.parametrize("missing", ("missing_lien", "missing_lender"))
def test_respa_two_requests_share_a_property_not_each_others_evidence(missing):
    assert decide(second_request=missing)[0].outcome == "covered"


def test_respa_assistance_route_is_a_separate_strict_conjunction():
    proof = {
        "source": "Assistance terms and provided disclosure",
        "assistance_purpose": "home_buyer_assistance",
        "contract_no_interest": True,
        "repayment_condition": "deferred_20_years",
        "minimum_deferral_years": 20,
        "costs_only_permitted": True,
        "fees_bona_fide_reasonable": True,
        "credit_extended": "100000.00",
        "application_fee": "300.00",
        "counseling_fee": "699.99",
        "disclosure_provided": "1026.18",
        "disclosure_complies": True,
    }
    tx = {**ORDINARY, "integrated_disclosure_applicable": False, "assistance_3h": proof}
    result, _ = decide(tx=tx, position=2, trid="not_covered")
    assert result.outcome == "covered" and result.details["disclosure_route"] == "partial_3h"
    for field in proof:
        incomplete = dict(proof)
        incomplete.pop(field)
        assert (
            decide(tx={**tx, "assistance_3h": incomplete}, position=2, trid="not_covered")[0].details[
                "disclosure_route"
            ]
            == "unknown"
        )
    assert decide(tx=tx, position=1, trid="not_covered")[0].details["disclosure_route"] == "other"
    outside = {**proof, "counseling_fee": "700.00"}
    assert (
        decide(tx={**tx, "assistance_3h": outside}, position=2, trid="not_covered")[0].details["disclosure_route"]
        == "other"
    )
