"""Joint-intent evidence is an offer condition, not a denial condition."""

from datetime import UTC, datetime

import pytest

import los.workflow.gates.g05_g07  # noqa: F401 - registers the closing gate
from los.errors import ControlError
from los.rules import determinations
from los.rules.ar_joint_intent import assess_joint_intent
from los.rules.base import RuleContext
from los.rules.sources import DatabaseSource
from los.workflow.gates import check
from tests.organization_support import assign_office
from tests.workflow.test_gates_g01_g04 import APP, PARTY, _fact, _row, full, grt  # noqa: F401


def _applicants(rt, *, joint):
    assign_office(rt, APP)
    _fact(rt, "application", APP, "received_at", datetime(2027, 2, 1, 12, tzinfo=UTC))
    _fact(rt, "application_party", "AP1", "role", "applicant")
    if joint:
        _row(rt, "party", "P2")
        _row(rt, "application_party", "AP2", application_id=APP, party_id="P2")
        _fact(rt, "application_party", "AP2", "role", "co_applicant")
        _fact(rt, "application_party", "AP2", "liability", "primary")
        _fact(rt, "party", "P2", "identity_verification", {"method": "id", "result": "verified"})
        _fact(rt, "party", "P2", "alert_status", "none")


def _codes(rt, decision="approve"):
    return {b.code for b in check(rt, "G-03", APP, decision=decision).blockers}


@pytest.mark.spec("G-03", "055")
def test_joint_offer_missing_evidence_blocks(full):  # noqa: F811
    _applicants(full, joint=True)
    assert "G03_JOINT_INTENT_MISSING" in _codes(full)


@pytest.mark.spec("G-03", "055")
def test_joint_offer_late_statement_blocks(full):  # noqa: F811
    _applicants(full, joint=True)
    _fact(
        full,
        "application",
        APP,
        "joint_intent_evidence",
        {
            "method": "signed_joint_application_form",
            "date": "2027-02-02",
            "applicant_party_ids": [PARTY, "P2"],
            "reference": "DOC-JOINT",
        },
    )
    assert "G03_JOINT_INTENT_LATE" in _codes(full)


@pytest.mark.spec("G-03", "055")
def test_joint_single_applicant_offer_is_unaffected(full):  # noqa: F811
    _applicants(full, joint=False)
    assert check(full, "G-03", APP, decision="approve").passed


@pytest.mark.spec("G-03", "055")
def test_joint_denial_not_blocked_by_missing_offer_evidence(full):  # noqa: F811
    _applicants(full, joint=True)
    assert check(full, "G-03", APP, decision="deny").passed


@pytest.mark.spec("G-03", "055")
def test_joint_offer_contemporaneous_evidence_passes(full):  # noqa: F811
    _applicants(full, joint=True)
    _fact(
        full,
        "application",
        APP,
        "joint_intent_evidence",
        {
            "method": "signed_joint_application_form",
            "date": "2027-02-01",
            "applicant_party_ids": [PARTY, "P2"],
            "reference": "DOC-JOINT",
        },
    )
    assert check(full, "G-03", APP, decision="approve").passed


@pytest.mark.spec("G-03", "G-05", "IC-2")
def test_joint_late_approved_exception_is_bound_and_does_not_cure_closing(full):  # noqa: F811
    _applicants(full, joint=True)
    evidence = {
        "method": "signed_joint_application_form",
        "date": "2027-02-02",
        "applicant_party_ids": [PARTY, "P2"],
        "reference": "DOC-JOINT",
    }
    _fact(full, "application", APP, "joint_intent_evidence", evidence)
    ctx = RuleContext(DatabaseSource(full.conn, full.catalog, full.params), full.clock.today())
    result = assess_joint_intent(ctx, APP)
    determination = determinations.store(full.conn, "G-03", APP, result, ctx, full.clock)
    override = determinations.request_override(full.conn, determination, "late_demo_exception", "Demo review", "one")
    determinations.approve_override(full.conn, override, "two", "reviewer", full.clock)
    assert "G03_JOINT_INTENT_LATE" not in _codes(full)
    assert "G05_JOINT_INTENT_EVIDENCE_MISSING" in {b.code for b in check(full, "G-05", APP).blockers}
    _fact(full, "application", APP, "joint_intent_evidence", {**evidence, "reference": "DOC-CHANGED"})
    assert "G03_JOINT_INTENT_LATE" in _codes(full)


@pytest.mark.spec("G-03", "IC-2")
def test_joint_override_request_cannot_promote_missing_or_non_exception_outcome(full):  # noqa: F811
    _applicants(full, joint=True)
    ctx = RuleContext(DatabaseSource(full.conn, full.catalog, full.params), full.clock.today())
    result = assess_joint_intent(ctx, APP)
    determination = determinations.store(full.conn, "G-03", APP, result, ctx, full.clock)
    with pytest.raises(ControlError):
        determinations.request_override(full.conn, determination, "late_demo_exception", "Demo review", "one")


@pytest.mark.spec("G-03", "IC-2")
def test_joint_approved_exception_does_not_follow_changed_roster(full):  # noqa: F811
    _applicants(full, joint=True)
    _fact(
        full,
        "application",
        APP,
        "joint_intent_evidence",
        {
            "method": "signed_joint_application_form",
            "date": "2027-02-02",
            "applicant_party_ids": [PARTY, "P2"],
            "reference": "DOC-JOINT",
        },
    )
    ctx = RuleContext(DatabaseSource(full.conn, full.catalog, full.params), full.clock.today())
    determination = determinations.store(full.conn, "G-03", APP, assess_joint_intent(ctx, APP), ctx, full.clock)
    override = determinations.request_override(full.conn, determination, "late_demo_exception", "Demo review", "one")
    determinations.approve_override(full.conn, override, "two", "reviewer", full.clock)
    _row(full, "party", "P3")
    _row(full, "application_party", "AP3", application_id=APP, party_id="P3")
    _fact(full, "application_party", "AP3", "role", "co_applicant")
    assert "G03_JOINT_INTENT_MISSING" in _codes(full)
