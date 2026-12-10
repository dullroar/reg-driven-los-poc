"""Joint intent at closing must reflect the actual applicants and application date."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from tests.workflow.test_gates_g05_g07 import APP, _codes, _fact, _g05, _row, grt  # noqa: F401


@pytest.mark.parametrize(
    "evidence",
    [
        {
            "method": "signed_joint_application_form",
            "date": "2027-01-06",
            "applicant_party_ids": ["P1", "P2"],
            "reference": "DOC-1",
        },
        {
            "method": "signed_joint_application_form",
            "date": "2027-01-05",
            "applicant_party_ids": ["P1", "OTHER"],
            "reference": "DOC-1",
        },
        {
            "method": "joint_financial_statement",
            "date": "2027-01-05",
            "applicant_party_ids": ["P1", "P2"],
            "reference": "DOC-1",
        },
        {"method": "note_signatures", "date": "2027-01-05", "applicant_party_ids": ["P1", "P2"], "reference": "DOC-1"},
    ],
)
def test_joint_intent_closing_rejects_late_or_unrelated_evidence(grt, evidence):  # noqa: F811
    _row(grt, "party", "P2")
    _row(grt, "application_party", "AP2", application_id=APP, party_id="P2")
    _fact(grt, "application_party", "AP2", "role", "co_applicant")
    _fact(grt, "application", APP, "received_at", datetime(2027, 1, 5, 10, tzinfo=ZoneInfo("America/Chicago")))
    _fact(grt, "application", APP, "joint_intent_evidence", evidence)
    assert "G05_JOINT_INTENT_EVIDENCE_MISSING" in _codes(_g05(grt))
