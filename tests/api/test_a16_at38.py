"""AT-38: the later refund controls the cure completion time."""

import pytest

from tests.api.test_a12_trid_completion import APP, CR, OFFICER, deadline_row, trid_completion_setup  # noqa: F401


@pytest.mark.operation("trid.tolerance_cure")
@pytest.mark.spec("AT-38", "DL-07a")
def test_at38_corrected_disclosure_before_later_refund_stays_missed(api, trid_completion_setup):  # noqa: F811
    response = api.post(
        f"/applications/{APP}/trid/tolerance-cure",
        {
            "credit_request_id": CR,
            "consummation_event_id": trid_completion_setup["close"],
            "excess_evidence_document_id": "DOC-EXCESS",
            "refund_amount": "75.00",
            "refund_occurred_at": "2027-05-20T10:00:00-05:00",
            "refund_evidence_document_id": "DOC-REFUND",
            "corrected_cd_communication_id": "CD-ON",
        },
        OFFICER,
    )
    assert response.status_code == 200, response.text
    found = deadline_row(api, "DL-07a", trid_completion_setup["close"])
    assert (found["status"], found["due_at"], found["satisfied_by_event_id"]) == (
        "missed",
        "2027-05-19",
        response.json()["event_id"],
    )
    events = api.get(f"/applications/{APP}/events", OFFICER).json()["items"]
    stop = next(event for event in events if event["event_id"] == response.json()["event_id"])
    assert stop["occurred_at"] == "2027-05-20T10:00:00-05:00"
