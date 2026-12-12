"""IC-4: every report attribute traces to fact versions through a determination.

Requirement: "Every attribute on a regulatory report traces to fact versions through a determination."
Test: "Pick any register or YBS value: lineage resolves to source documents."
"""

from decimal import Decimal

import pytest

from los import monitoring
from los.errors import RestrictedError
from los.reports import hmda
from los.reports.lineage import lineage_of_report_value
from los.rules import determinations
from los.rules.engine import run_rules
from los.workflow.closing import book
from los.workflow.gates.g08 import lock_quarter
from tests.controls.conftest import (
    CLASSIFICATION,
    EQUIPMENT_APP,
    EQUIPMENT_REQUEST,
    EQUIPMENT_TERMS,
    fund_loan,
)

pytestmark = pytest.mark.spec("IC-4")

HMDA_APP = "s09-app-1"
HMDA_REQUEST = "s09-cr-1"
DOCUMENT = "DOC-APPRAISAL-1"


def _all_have_an_origin(found):
    facts = found.lineage.all_facts()
    assert facts, "The determination read no fact version."
    for fact in facts:
        assert fact.source
        assert fact.collected_by
        assert fact.collected_at


def test_a_register_value_resolves_to_fact_versions_with_their_source(crt):
    run_rules(crt, HMDA_APP, by="u-uw1")
    for field, rule_id in (("loan_purpose", "AR-08"), ("rate_spread", "AR-05")):
        found = lineage_of_report_value(crt, "hmda", HMDA_REQUEST, field)
        assert found.lineage.determination.rule_id == rule_id
        _all_have_an_origin(found)


def test_a_register_fact_resolves_to_its_source_document(crt):
    link = crt.conn.execute("SELECT collateral_id FROM collateral_link WHERE credit_request_id = ?", (HMDA_REQUEST,))
    collateral_id = link.fetchone()["collateral_id"]
    crt.conn.execute(
        "INSERT INTO document (id, created_at, created_by) VALUES (?, ?, 'u-officer')",
        (DOCUMENT, crt.clock.now().isoformat()),
    )
    crt.store.set(
        "collateral",
        collateral_id,
        "census_tract",
        "19153001200",
        source="document",
        collected_by="u-officer",
        supporting_document_id=DOCUMENT,
        change_reason="The appraisal gives the census tract.",
    )
    found = lineage_of_report_value(crt, "hmda", HMDA_REQUEST, "census_tract")
    assert found.value == "19153001200"
    assert (found.fact.source, found.fact.collected_by) == ("document", "u-officer")
    assert found.fact.supporting_document_id == DOCUMENT


def test_hmda_locked_lineage_keeps_fact_parameter_determination_and_monitoring_versions(crt):
    run_rules(crt, HMDA_APP, by="u-uw1")
    roles = ("compliance",)
    user, party, quarter = "u-comp", "s09-party-1", "2027Q1"
    monitoring.record(crt, HMDA_APP, party, {"sex": "female"}, by=user, user_roles=roles)
    hmda.build_quarter(crt, quarter, by=user, user_roles=roles)
    lock_quarter(crt, quarter, by=user)
    stored_rows = hmda._stored_rows(crt, quarter)  # noqa: SLF001
    assert any(row["credit_request_id"] == HMDA_REQUEST for row in stored_rows)

    def read(field, user_roles=roles):
        return lineage_of_report_value(
            crt, "hmda", HMDA_REQUEST, field, quarter=quarter, by=user, user_roles=user_roles
        )

    before = {field: read(field) for field in ("census_tract", "uli", "loan_purpose", f"monitoring:{party}:sex")}
    old_lei_version = crt.params.get("hmda_lei", "2027-12-31")[1]
    assert before["uli"].parameters[0].version == str(old_lei_version)
    old_ar08 = before["loan_purpose"].lineage.determination.determination_id
    old_tract_fact = next(source for source in before["census_tract"].facts if source.key.endswith(":census_tract"))
    assert before["census_tract"].value == "19069950100"
    assert before[f"monitoring:{party}:sex"].value == "female"

    crt.store.set(
        "collateral",
        "s09-col-1",
        "census_tract",
        "19153001200",
        source="staff_observed",
        collected_by=user,
        change_reason="Correct the current tract.",
    )
    crt.store.set(
        "credit_request",
        HMDA_REQUEST,
        "requested_amount",
        Decimal("180000.01"),
        source="staff_observed",
        collected_by=user,
        change_reason="Correct the current requested amount.",
    )
    proposed = crt.params.propose_change(
        "hmda_lei", "TESTONLYLEIVERSION02", "2027-03-01", "u-admin", source="Simulated institution change"
    )
    assert crt.params.approve_change(proposed, "u-comp") != old_lei_version
    run_rules(crt, HMDA_APP, by="u-uw1")
    assert determinations.current(crt.conn, "AR-08", HMDA_REQUEST).determination_id != old_ar08
    assert crt.store.get("collateral", "s09-col-1", "census_tract").fact_id != old_tract_fact.fact_id
    monitoring.record(crt, HMDA_APP, party, {"sex": "male"}, by=user, user_roles=roles)

    assert {field: read(field) for field in before} == before
    assert hmda._stored_rows(crt, quarter) == stored_rows  # noqa: SLF001
    with pytest.raises(RestrictedError):
        read(f"monitoring:{party}:sex", ("examiner",))
    assert monitoring.access_log_of(crt, HMDA_APP)[-1].allowed is False


def test_a_ybs_flag_resolves_to_fact_versions(crt):
    loan_id = fund_loan(crt, EQUIPMENT_APP, EQUIPMENT_REQUEST, EQUIPMENT_TERMS)
    book(crt, loan_id, EQUIPMENT_TERMS, CLASSIFICATION, by="u-closer")
    for flag in ("young", "beginning", "small"):
        found = lineage_of_report_value(crt, "ybs", loan_id, flag)
        assert found.lineage.determination.rule_id == "AR-14"
        _all_have_an_origin(found)
    young = lineage_of_report_value(crt, "ybs", loan_id, "young")
    assert young.value is True
    assert any(fact.key.endswith(":date_of_birth") for fact in young.lineage.all_facts())
