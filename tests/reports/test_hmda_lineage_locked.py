"""A locked HMDA value retains the version that produced it."""

import json

import pytest

from los.errors import FactError, RestrictedError
from los.reports import hmda
from los.reports.lineage import lineage_of_report_value
from los.workflow.gates.g08 import lock_quarter
from tests.reports.test_reports import COL, COMPLIANCE, CR, QUARTER, _fact, hrt  # noqa: F401


@pytest.mark.spec("IC-4")
def test_lineage_locked_row_preserves_fact_version_after_change(hrt):  # noqa: F811
    original = hrt.store.get("collateral", COL, "census_tract")
    hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
    lock_quarter(hrt, QUARTER, by="u-compliance")
    _fact(hrt, "collateral", COL, "census_tract", "98765432109")
    actual = lineage_of_report_value(hrt, "hmda", CR, "census_tract")
    assert actual.value == original.value
    assert actual.fact.fact_id == original.fact_id


def _legacy_row(rt, quarter, *, sources=None, value=None):
    rt.conn.execute(
        'INSERT INTO hmda_register_row (application_id, credit_request_id, quarter, "row", validated, built_at) '
        "VALUES (?, ?, ?, ?, 1, ?)",
        ("APP1", CR, quarter, json.dumps(value or {"census_tract": "12345678901"}), rt.clock.now().isoformat()),
    )
    if sources is not None:
        rt.conn.execute(
            "INSERT INTO hmda_register_lineage (credit_request_id, quarter, sources) VALUES (?, ?, ?)",
            (CR, quarter, json.dumps(sources)),
        )
    rt.conn.execute("INSERT INTO hmda_quarter_lock VALUES (?, ?, ?)", (quarter, rt.clock.now().isoformat(), "test"))


@pytest.mark.spec("IC-4")
def test_lineage_legacy_locked_row_has_no_invented_sources(hrt):  # noqa: F811
    _legacy_row(hrt, "2026Q1")
    with pytest.raises(FactError, match="not captured"):
        lineage_of_report_value(hrt, "hmda", CR, "census_tract")


@pytest.mark.spec("IC-4")
def test_lineage_multiple_locked_rows_need_explicit_quarter(hrt):  # noqa: F811
    fact = hrt.store.get("collateral", COL, "census_tract")
    sources = {"census_tract": [{"kind": "fact", "id": fact.fact_id}]}
    _legacy_row(hrt, "2026Q1", sources=sources)
    _legacy_row(hrt, "2026Q2", sources=sources)
    with pytest.raises(FactError, match="specify the quarter"):
        lineage_of_report_value(hrt, "hmda", CR, "census_tract")
    assert lineage_of_report_value(hrt, "hmda", CR, "census_tract", quarter="2026Q1").fact.fact_id == fact.fact_id


@pytest.mark.spec("IC-4", "MI-2")
def test_lineage_monitoring_needs_party_authorization(hrt):  # noqa: F811
    fact = hrt.conn.execute(
        "SELECT fact_id FROM fact WHERE entity = 'monitoring_information' AND attribute = 'sex' "
        "AND superseded_at IS NULL"
    ).fetchone()["fact_id"]
    sources = {"monitoring:P1:sex": [{"kind": "fact", "id": fact}], "census_tract": [{"kind": "fact", "id": fact}]}
    _legacy_row(hrt, "2026Q1", sources=sources, value={"monitoring": {"P1": {"sex": "female"}}, "census_tract": "x"})
    with pytest.raises(RestrictedError):
        lineage_of_report_value(hrt, "hmda", CR, "monitoring:P1:sex", by="u-exam", user_roles=("examiner",))
    assert (
        lineage_of_report_value(
            hrt, "hmda", CR, "monitoring:P1:sex", by="u-compliance", user_roles=("compliance",)
        ).value
        == "female"
    )
    with pytest.raises(FactError, match="Restricted monitoring"):
        lineage_of_report_value(hrt, "hmda", CR, "census_tract")
