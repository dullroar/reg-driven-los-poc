"""Joint-intent evidence is an offer condition, not a denial condition."""

from datetime import UTC, datetime

import pytest

from los.workflow.gates import check
from tests.workflow.test_gates_g01_g04 import APP, PARTY, _fact, _row, full, grt  # noqa: F401


def _applicants(rt, *, joint):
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
