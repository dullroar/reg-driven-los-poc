"""Versioned inputs for the separate flood escrow exceptions."""

import json
from datetime import date

import pytest

from los.errors import ControlError, FactError


@pytest.fixture
def case(rt):
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', ?, 'u')", (now,))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R', 'A', ?, 'u')", (now,)
    )
    rt.conn.execute("INSERT INTO collateral (id, created_at, created_by) VALUES ('C', ?, 'u')", (now,))
    rt.conn.execute(
        "INSERT INTO insurance_policy (id, collateral_id, created_at, created_by) VALUES ('P', 'C', ?, 'u')", (now,)
    )
    return rt


def put(rt, entity, row, attribute, value, **kwargs):
    return rt.store.set(entity, row, attribute, value, source="document", collected_by="u", **kwargs)


@pytest.mark.spec("AR-16")
def test_flood_escrow_policy_inputs_and_history(case):
    for name in ("flood_escrow_association_provider", "flood_escrow_common_expense"):
        put(case, "insurance_policy", "P", name, "Y", verification_status="documented")
        put(case, "insurance_policy", "P", name, "Unknown", change_reason="new evidence")
        assert [item.value for item in case.store.history("insurance_policy", "P", name)] == ["Y", "Unknown"]
    partial = {"days_past_due": 20}
    assert put(case, "credit_request", "R", "flood_escrow_payment_status", partial).value == partial
    assert put(case, "credit_request", "R", "flood_escrow_transaction_date", date(2027, 3, 1)).value == date(2027, 3, 1)
    assert json.loads(case.params.get("flood_escrow_lender_profile", case.clock.today())[0]) == {"claim": False}


@pytest.mark.spec("AR-16")
@pytest.mark.parametrize(
    "value",
    [
        [1],
        {"days_past_due": -1},
        {"days_past_due": True},
        {"prior_nonperforming": "false"},
        {"fully_cured": 1},
        {"other": True},
    ],
)
def test_flood_escrow_rejects_malformed_payment_status(case, value):
    with pytest.raises(FactError):
        put(case, "credit_request", "R", "flood_escrow_payment_status", value)
    assert case.store.get("credit_request", "R", "flood_escrow_payment_status") is None


def test_flood_escrow_exception_codes_match_the_specification(case):
    assert {item.code for item in case.catalog.codes("flood_determination.escrow_exception_basis")} == {
        "none",
        "business_agricultural",
        "subordinate_senior_coverage",
        "association_policy",
        "home_equity_line",
        "nonperforming",
        "short_term",
        "small_lender",
    }


@pytest.mark.spec("AR-16")
def test_flood_escrow_policy_basis_is_derived_and_request_scoped(case):
    case.conn.execute(
        "INSERT INTO flood_determination (id, collateral_id, created_at, created_by) VALUES ('F', 'C', ?, 'u')",
        (case.clock.now().isoformat(),),
    )
    entries = [{"credit_request_id": "R", "policy_id": "P", "exception_bases": ["association_policy"]}]
    with pytest.raises(FactError):
        put(case, "flood_determination", "F", "escrow_exception_bases", entries)
    written = case.store.set(
        "flood_determination", "F", "escrow_exception_bases", entries, source="system_derived", collected_by="u"
    )
    assert written.value == entries


@pytest.mark.spec("IC-7", "AR-16")
def test_flood_escrow_lender_profile_changes_use_two_user_control(case):
    profile = {
        "claim": True,
        "assets_by_year": {"2025": "900000000.00", "2026": "950000000.00"},
        "prior_law_required_escrow": False,
        "prior_consistent_escrow_policy": False,
    }
    change = case.params.propose_change(
        "flood_escrow_lender_profile", json.dumps(profile), "2027-01-01", "u1", source="Institution evidence"
    )
    with pytest.raises(ControlError):
        case.params.approve_change(change, "u1")
    case.params.approve_change(change, "u2")
    assert json.loads(case.params.get("flood_escrow_lender_profile", case.clock.today())[0]) == profile
