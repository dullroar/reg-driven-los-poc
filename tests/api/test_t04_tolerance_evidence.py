# ruff: noqa: F811
"""Request-scoped settlement evidence must be backed by a document."""

import pytest

from tests.api.test_a12_trid_completion import APP, CR, OFFICER, trid_completion_setup  # noqa: F401


@pytest.mark.operation("trid.record_tolerance_evidence")
def test_tolerance_settlement_evidence_requires_document_and_request(api, trid_completion_setup):
    body = {
        "credit_request_id": CR,
        "evidence_document_id": "DOC-SETTLEMENT",
        "charges": [],
        "estimated_specific_credits": "0.00",
        "estimated_general_credits": "0.00",
        "actual_specific_credits": "0.00",
        "actual_general_credits": "0.00",
        "prior_refund": "0.00",
        "settlement_final": True,
    }
    path = f"/applications/{APP}/trid/tolerance-evidence"
    assert api.post(path, {**body, "evidence_document_id": "missing"}, OFFICER).status_code in (400, 422)
    assert api.post(path, {**body, "credit_request_id": "missing"}, OFFICER).status_code in (400, 422)
    result = api.post(path, body, OFFICER)
    assert result.status_code == 200, result.text
    assert result.json()["event_id"]


def test_tolerance_computed_cure_requires_locked_amount(api, trid_completion_setup):
    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from los.workflow.closing import TOLERANCE_OCCURRENCE
    from los.workflow.events import record_event
    from tests.api.test_a12_trid_completion import REFERENCE_DIR, when

    rt = open_runtime(api.db, clock=FixedClock(when(6, 10)), reference_dir=REFERENCE_DIR)
    close = record_event(
        rt, APP, "EV-16", by=OFFICER, occurred_at=when(3, 20), payload={"tolerance_results": {CR: {"refund": "75.00"}}}
    )
    child = record_event(
        rt,
        APP,
        TOLERANCE_OCCURRENCE,
        by=OFFICER,
        occurred_at=when(3, 20),
        payload={"credit_request_id": CR, "subject_id": CR, "consummation_event_id": close.event_id, "refund": "75.00"},
    )
    close_runtime(rt)
    body = {
        "credit_request_id": CR,
        "consummation_event_id": close.event_id,
        "excess_evidence_document_id": "DOC-EXCESS",
        "refund_amount": "74.00",
        "refund_occurred_at": when(5, 18).isoformat(),
        "refund_evidence_document_id": "DOC-REFUND",
        "corrected_cd_communication_id": "CD-ON",
    }
    path = f"/applications/{APP}/trid/tolerance-cure"
    assert api.post(path, body, OFFICER).status_code in (400, 422)
    result = api.post(path, {**body, "refund_amount": "75.00"}, OFFICER)
    assert result.status_code == 200, result.text
    legal = api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
    assert (
        next(row for row in legal if row["trigger_event_id"] == child.event_id and row["deadline_rule_id"] == "DL-07a")[
            "status"
        ]
        == "met"
    )


@pytest.mark.operation("trid.tolerance_preview", "trid.record_tolerance_revision")
def test_tolerance_preview_and_revision_require_scoped_disclosure(api, trid_completion_setup):
    from tests.api.test_a12_trid_completion import when

    preview = api.get(f"/applications/{APP}/trid/tolerance/{CR}", OFFICER)
    assert preview.status_code == 200, preview.text
    assert preview.json()["status"] == "review"
    revision = api.post(
        f"/applications/{APP}/trid/tolerance-revision",
        {
            "credit_request_id": CR,
            "communication_id": "missing",
            "evidence_document_id": "DOC-SETTLEMENT",
            "reason": "changed_settlement",
            "circumstance_kind": "new_information",
            "change_description": "New documented information",
            "information_received_at": when(3, 1).isoformat(),
            "affected_charges": {"fee": "50"},
        },
        OFFICER,
    )
    assert revision.status_code in (400, 422)
