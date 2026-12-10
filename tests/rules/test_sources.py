"""Tests of `DatabaseSource` (MI-2 and the reads of a rule context)."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from los.errors import RestrictedError
from los.facts import FactStore
from los.params import Params, load_parameters
from los.rules import determinations
from los.rules.ar01_primary_purpose import primary_purpose
from los.rules.ar03_reg_z_coverage import COVERED, reg_z_coverage
from los.rules.base import Result, RuleContext
from los.rules.sources import DatabaseSource

REFERENCE_DIR = Path(__file__).resolve().parents[2] / "data" / "reference"


def _key(conn, table, row_id, **parents):
    columns = ["id", "created_at", "created_by", *parents]
    values = [row_id, "2027-03-01T09:00:00-06:00", "u-test", *parents.values()]
    conn.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})", values)


@pytest.fixture
def source(conn, catalog, clock):
    load_parameters(conn, REFERENCE_DIR)
    for table, row_id, parents in [
        ("party", "P1", {}),
        ("party", "P2", {}),
        ("application", "A1", {}),
        ("application_party", "AP2", {"application_id": "A1", "party_id": "P2"}),
        ("application_party", "AP1", {"application_id": "A1", "party_id": "P1"}),
        ("credit_request", "CR1", {"application_id": "A1"}),
        ("purpose_allocation", "PA1", {"credit_request_id": "CR1"}),
        ("purpose_allocation", "PA2", {"credit_request_id": "CR1"}),
        ("party_relationship", "R1", {"from_party_id": "P1", "to_party_id": "P2"}),
        ("monitoring_information", "M1", {"application_id": "A1", "party_id": "P1"}),
    ]:
        _key(conn, table, row_id, **parents)
    facts = FactStore(conn, catalog, clock)
    allocation_versions = {}
    for allocation, purpose_class, amount in [
        ("PA1", "personal_family_household", "70"),
        ("PA2", "agricultural", "30"),
    ]:
        category_fact = facts.set(
            "purpose_allocation", allocation, "purpose_class", purpose_class, source="seed", collected_by="u"
        )
        amount_fact = facts.set("purpose_allocation", allocation, "amount", amount, source="seed", collected_by="u")
        allocation_versions[allocation] = {
            "purpose_class": str(category_fact.fact_id),
            "amount": str(amount_fact.fact_id),
            "use_of_proceeds": None,
        }
    facts.set(
        "credit_request",
        "CR1",
        "primary_purpose_analysis",
        {
            "conclusion": "consumer",
            "reasons": "The applicants describe the primary use as personal household expenses.",
            "analyst_user_id": "u",
            "allocation_versions": allocation_versions,
        },
        source="seed",
        collected_by="u",
    )
    for link, role, party in [("AP1", "applicant", "P1"), ("AP2", "guarantor", "P2")]:
        facts.set("application_party", link, "role", role, source="seed", collected_by="u")
        facts.set("party", party, "party_kind", "individual", source="seed", collected_by="u")
    return DatabaseSource(conn, catalog, Params(conn, clock))


def test_fact_returns_value_and_version(source):
    value, version = source.fact("purpose_allocation", "PA1", "amount")
    assert value == Decimal("70.00")
    assert version.isdigit()
    assert source.fact("purpose_allocation", "PA1", "payoff_of_existing_debt") is None


def test_children_come_in_id_order(source):
    assert source.children("application", "A1", "application_party") == ["AP1", "AP2"]
    assert source.children("credit_request", "CR1", "purpose_allocation") == ["PA1", "PA2"]
    assert source.children("application", "A1", "party") == []


def test_children_of_a_party_relationship_use_both_sides(source):
    assert source.children("party", "P1", "party_relationship") == ["R1"]
    assert source.children("party", "P2", "party_relationship") == ["R1"]


def test_parent(source):
    assert source.parent("credit_request", "CR1", "application") == "A1"
    assert source.parent("application_party", "AP1", "party") == "P1"
    assert source.parent("party_relationship", "R1", "from_party") == "P1"
    assert source.parent("party_relationship", "R1", "to_party") == "P2"
    assert source.parent("credit_request", "CR1", "party") is None
    assert source.parent("credit_request", "NONE", "application") is None


@pytest.mark.spec("MI-2")
def test_a_restricted_entity_cannot_be_read(source):
    with pytest.raises(RestrictedError):
        source.fact("monitoring_information", "M1", "voluntary_notice_given_at")
    with pytest.raises(RestrictedError):
        source.children("application", "A1", "monitoring_information")
    with pytest.raises(RestrictedError):
        source.parent("monitoring_information", "M1", "application")


def test_param(source):
    assert source.param("no_such_parameter", date(2027, 3, 1)) is None


def test_two_rules_run_over_the_database(source, conn, clock):
    ctx = RuleContext(source, date(2027, 3, 1))
    first = primary_purpose(ctx, "CR1")
    assert first.outcome == "consumer"
    assert first.details["method"] == "documented_analysis"
    assert first.details["analysis_status"] == "current"
    assert ctx.facts_read["purpose_allocation:PA1:amount"] == source.fact("purpose_allocation", "PA1", "amount")[1]
    determinations.store(conn, "AR-01", "CR1", first, ctx, clock)
    ctx3 = RuleContext(source, date(2027, 3, 1))
    assert reg_z_coverage(ctx3, "CR1").outcome == COVERED
    assert ctx3.outcomes_read == {"AR-01:CR1": "consumer"}


def test_outcome_gives_the_override_when_approved(source, conn, clock):
    ctx = RuleContext(source, date(2027, 3, 1))
    determination_id = determinations.store(conn, "AR-01", "CR1", Result("consumer"), ctx, clock)
    override_id = determinations.request_override(conn, determination_id, "agricultural", "Reason.", "u-1")
    assert source.outcome("AR-01", "CR1").outcome == "consumer"
    determinations.approve_override(conn, override_id, "u-2", "officer", clock)
    assert source.outcome("AR-01", "CR1").outcome == "agricultural"
    assert source.outcome("AR-01", "CR9") is None
