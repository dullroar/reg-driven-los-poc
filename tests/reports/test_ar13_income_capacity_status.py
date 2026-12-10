"""A decided evaluation type does not decide the separate income-capacity duty."""

import json

import pytest

from los.reports import regimes
from tests.reports.test_regimes import LINK, home, marks  # noqa: F401


@pytest.mark.spec("AR-13", "016")
@pytest.mark.parametrize("duty", [None, True])
def test_ar13_income_capacity_unverified_keeps_regime_in_attention(home, duty):  # noqa: F811
    home.conn.execute(
        "UPDATE determination SET details = ? WHERE rule_id = 'AR-13' AND subject_id = ? AND superseded_at IS NULL",
        (json.dumps({"income_capacity_documentation_required": duty}), LINK),
    )
    status = marks(home)["collateral_evaluation"]
    assert status.mark == regimes.ATTENTION
    assert any("income" in reason.text.lower() and "capacity" in reason.text.lower() for reason in status.reasons)


@pytest.mark.spec("AR-13", "016")
def test_ar13_income_capacity_known_not_required_keeps_type_result(home):  # noqa: F811
    home.conn.execute(
        "UPDATE determination SET details = ? WHERE rule_id = 'AR-13' AND subject_id = ? AND superseded_at IS NULL",
        (json.dumps({"income_capacity_documentation_required": False}), LINK),
    )
    assert marks(home)["collateral_evaluation"].mark == regimes.IN_COMPLIANCE
