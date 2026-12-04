"""IC-4: every report attribute traces to fact versions through a determination.

Requirement: "Every attribute on a regulatory report traces to fact versions through a determination."
Test: "Pick any register or YBS value: lineage resolves to source documents."
"""

import pytest

from los.reports.lineage import lineage_of_report_value
from los.rules.engine import run_rules
from los.workflow.closing import book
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
