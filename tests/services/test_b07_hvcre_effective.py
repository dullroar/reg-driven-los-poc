"""Checkpoint evidence for interplay between the existing override and EV-20 workflows."""

import pytest

from los.errors import FactError
from los.rules import determinations
from los.services.hvcre_reclassification import reclassifications, reclassify
from tests.services.test_b05_hvcre_reclassification import evidence, ready
from tests.workflow.test_gates_g01_g04 import REQUEST, grt  # noqa: F401


def override(rt, outcome):
    current = determinations.current(rt.conn, "AR-19", REQUEST)
    key = determinations.request_override(
        rt.conn, current.determination_id, outcome, "Documented correction", "u-officer"
    )
    determinations.approve_override(rt.conn, key, "u-comp", "Fictional credit policy", rt.clock)
    assert determinations.effective_outcome(rt.conn, "AR-19", REQUEST) == outcome


@pytest.mark.spec("150", "EV-20", "F-3")
def test_reclass_does_not_treat_overridden_raw_hvcre_as_current(grt):  # noqa: F811
    ready(grt)
    override(grt, "not_hvcre")
    assert determinations.current(grt.conn, "AR-19", REQUEST).outcome == "hvcre"
    with pytest.raises(FactError, match="An existing HVCRE determination is required"):
        reclassify(grt, REQUEST, by="u-appr1", **evidence())
    assert not grt.conn.execute("SELECT 1 FROM event WHERE event_type='EV-20'").fetchone()


@pytest.mark.spec("150", "EV-20", "F-3")
def test_reclass_history_does_not_claim_current_weight_after_approved_override(grt):  # noqa: F811
    ready(grt)
    result = reclassify(grt, REQUEST, by="u-appr1", **evidence())
    assert result["risk_weight_pct"] == "100"
    override(grt, "indeterminate")
    items = reclassifications(grt, REQUEST)["items"]
    assert len(items) == 1 and items[0]["reclassification_id"] == result["reclassification_id"]
    assert items[0]["prior_outcome"] == "hvcre"
    assert items[0]["current_result_available"] is False
    assert items[0]["current_outcome"] is items[0]["current_risk_weight_pct"] is None
