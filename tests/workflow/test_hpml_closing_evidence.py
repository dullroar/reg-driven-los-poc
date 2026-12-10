"""HPML closing must resolve the second appraisal for each credit request."""

from datetime import UTC, date, datetime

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
    if rt.conn.execute("SELECT 1 FROM party WHERE id = ?", (appraiser,)).fetchone() is None:
        _row(rt, "party", appraiser)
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


@pytest.mark.spec("AT-23", "AR-05", "G-05", "DL-17")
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
    record_event(
        grt, APP, "EV-08", by="setup", occurred_at=datetime(2027, 2, 16, tzinfo=UTC), payload={"valuation_id": "V1"}
    )
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _valuation(grt, "V2", "APPRAISER1")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _row(grt, "party", "APPRAISER2")
    _fact(grt, "valuation", "V2", "evaluator_party_id", "APPRAISER2")
    _fact(grt, "valuation", "V2", "credential", "qualified_internal")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _fact(grt, "valuation", "V2", "credential", "state_certified")
    _fact(grt, "valuation", "V2", "credential_expiry", date(2027, 1, 1))
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _fact(grt, "valuation", "V2", "credential_expiry", date(2028, 1, 1))
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" not in _codes(_g05(grt))
    record_event(
        grt, APP, "EV-08", by="setup", occurred_at=datetime(2027, 3, 2, 12, tzinfo=UTC), payload={"valuation_id": "V2"}
    )
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_second_appraisal_other_collateral_or_future_does_not_clear(grt):  # noqa: F811
    _hpml(grt, status="required")
    _valuation(grt, "V1", "APPRAISER1")
    _row(grt, "collateral", "OTHER")
    _valuation(grt, "V2", "APPRAISER2", collateral="OTHER")
    _valuation(grt, "V3", "APPRAISER3", completed=datetime(2027, 3, 2, 12, tzinfo=UTC))
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_shared_collateral_needs_request_scoped_appraisals(grt):  # noqa: F811
    _hpml(grt, status="required")
    _row(grt, "credit_request", "CR2", application_id=APP)
    _row(grt, "collateral_link", "CL2", credit_request_id="CR2", collateral_id=COLLATERAL)
    _valuation(grt, "V1", "APPRAISER1")
    _valuation(grt, "V2", "APPRAISER2")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_latest_appraisal_assigned_to_another_request_does_not_clear(grt):  # noqa: F811
    _hpml(grt, status="required")
    _row(grt, "credit_request", "CR2", application_id=APP)
    _valuation(grt, "V1", "APPRAISER1")
    _valuation(grt, "V2", "APPRAISER2")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" not in _codes(_g05(grt))
    record_event(
        grt,
        APP,
        "EV-08",
        by="setup",
        occurred_at=datetime(2027, 2, 16, tzinfo=UTC),
        payload={"valuation_id": "V2", "credit_request_id": "CR2"},
    )
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_unknown_first_appraisal_and_escrow_block_independently(grt):  # noqa: F811
    _determine(
        grt,
        "AR-05",
        REQUEST,
        "hpml",
        escrow_required=None,
        appraisal_required=None,
        principal_dwelling_collateral_id=COLLATERAL,
        second_appraisal_status="not_required",
    )
    blockers = [b for b in _g05(grt).blockers if b.code == "G05_HPML_DUTY_UNVERIFIED"]
    assert len(blockers) == 2
    assert any("escrow" in b.text for b in blockers)
    assert any("first appraisal" in b.text for b in blockers)
    assert "G05_HPML_SECOND_APPRAISAL_PENDING" not in _codes(_g05(grt))
