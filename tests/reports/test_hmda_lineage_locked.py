"""A locked HMDA value retains the version that produced it."""

import pytest

from los.reports import hmda
from los.reports.lineage import lineage_of_report_value
from los.workflow.gates.g08 import lock_quarter
from tests.reports.test_reports import COL, COMPLIANCE, CR, QUARTER, _fact, hrt  # noqa: F401


@pytest.mark.spec("IC-4")
def test_lineage_locked_row_preserves_fact_version_after_change(hrt):
    original = hrt.store.get("collateral", COL, "census_tract")
    hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
    lock_quarter(hrt, QUARTER, by="u-compliance")
    _fact(hrt, "collateral", COL, "census_tract", "98765432109")
    actual = lineage_of_report_value(hrt, "hmda", CR, "census_tract")
    assert actual.value == original.value
    assert actual.fact.fact_id == original.fact_id
