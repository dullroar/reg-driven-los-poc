"""HPML closing must resolve the second appraisal for each credit request."""

from datetime import UTC, datetime

import pytest

from los.deadlines.engine import _rules, applies
from los.workflow.events import record_event
from tests.workflow.test_gates_g05_g07 import (
    APP,
    COLLATERAL,
    REQUEST,
    _codes,
    _determine,
    _fact,
    _g05,
    _row,
    grt,  # noqa: F401
)


def _hpml(rt, request=REQUEST, collateral=COLLATERAL, *, status="pending"):
    _determine(
        rt,
        "AR-05",
        request,
        "hpml",
        escrow_required=True,
        appraisal_required=True,
        principal_dwelling_collateral_id=collateral,
        second_appraisal_status=status,
        second_appraisal_required=None if status == "pending" else status == "required",
    )


def _valuation(rt, valuation, appraiser, *, collateral=COLLATERAL, completed=datetime(2027, 2, 15, tzinfo=UTC)):
    _row(rt, "valuation", valuation, collateral_id=collateral)
    for attr, value in {
        "valuation_kind": "appraisal",
        "evaluator_party_id": appraiser,
        "credential": "state_licensed",
        "interior_inspection": "Y",
        "completed_at": completed,
    }.items():
        _fact(rt, "valuation", valuation, attr, value)
    record_event(rt, APP, "EV-08", by="setup", occurred_at=completed, payload={"valuation_id": valuation})


@pytest.mark.spec("AR-05", "G-05", "DL-17")
def test_hpml_pending_blocks_closing_even_after_non_hpml_override(grt):  # noqa: F811
    _hpml(grt)
    determination = grt.conn.execute(
        "SELECT determination_id FROM determination WHERE rule_id = 'AR-05' AND subject_id = ? "
        "AND superseded_at IS NULL",
        (REQUEST,),
    ).fetchone()["determination_id"]
    grt.conn.execute(
        "INSERT INTO determination_override (determination_id, outcome, reason, requested_by, "
        "approved_by, approved_at) "
        "VALUES (?, 'not_hpml', 'review', 'requester', 'reviewer', ?)",
        (determination, grt.clock.now().isoformat()),
    )
    result = _g05(grt)
    assert any(b.code == "G05_HPML_SECOND_APPRAISAL_PENDING" and REQUEST in b.text for b in result.blockers)
    rules = _rules(grt)
    assert applies(grt, APP, next(rule for rule in rules if rule.spec_id == "DL-17"))
    assert applies(grt, APP, next(rule for rule in rules if rule.spec_id == "DL-16"))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_required_two_distinct_qualified_appraisals_for_request_collateral(grt):  # noqa: F811
    _hpml(grt, status="required")
    _valuation(grt, "V1", "APPRAISER1")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _valuation(grt, "V2", "APPRAISER1")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _fact(grt, "valuation", "V2", "evaluator_party_id", "APPRAISER2")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" not in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_second_appraisal_other_collateral_or_future_does_not_clear(grt):  # noqa: F811
    _hpml(grt, status="required")
    _valuation(grt, "V1", "APPRAISER1")
    _row(grt, "collateral", "OTHER")
    _valuation(grt, "V2", "APPRAISER2", collateral="OTHER")
    _valuation(grt, "V3", "APPRAISER3", completed=datetime(2027, 3, 2, tzinfo=UTC))
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
