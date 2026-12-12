"""A12 TRID API red tests. Synthetic evidence represents already performed acts."""

import hashlib
import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import FixedClock
from los.deadlines.engine import deadlines_of
from los.deadlines.notice_clocks import warnings
from los.runtime import close_runtime, open_runtime
from los.workflow.events import record_event
from tests.api.conftest import REFERENCE_DIR

APP = "s01-app-1"
CR = "s01-cr-1"
OFFICER = "u-officer"
ZONE = ZoneInfo("America/Chicago")


def when(month, day):
    return datetime(2027, month, day, 10, tzinfo=ZONE)


@pytest.fixture
def trid_completion_setup(api):
    rt = open_runtime(api.db, clock=FixedClock(when(6, 10)), reference_dir=REFERENCE_DIR)
    rt.conn.execute("UPDATE app_setting SET value = ? WHERE key = 'demo_now'", (when(6, 10).isoformat(),))
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-04' "
        "AND subject_id = ? AND superseded_at IS NULL",
        (when(6, 10).isoformat(), CR),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, evaluated_at) "
        "VALUES ('AR-04', '1', 'credit_request', ?, 'covered', ?)",
        (CR, when(3, 1).isoformat()),
    )
    recipient = rt.conn.execute(
        "SELECT party_id FROM application_party WHERE application_id = ? ORDER BY id LIMIT 1", (APP,)
    ).fetchone()[0]
    for document in ("DOC-EXCESS", "DOC-REFUND", "DOC-SETTLEMENT", "DOC-CORRECTED-CD"):
        rt.conn.execute(
            "INSERT INTO document (id, created_at, created_by) VALUES (?, ?, ?)",
            (document, when(3, 1).isoformat(), OFFICER),
        )
    close = record_event(
        rt, APP, "EV-16", by=OFFICER, occurred_at=when(3, 20), payload={"credit_request_id": CR, "subject_id": CR}
    )
    info = record_event(
        rt,
        APP,
        "post_consummation_event_info",
        by=OFFICER,
        occurred_at=when(5, 1),
        payload={
            "credit_request_id": CR,
            "subject_id": CR,
            "consummation_event_id": close.event_id,
            "settlement_event_on": "2027-04-19",
            "amount_change": "recording_fee",
            "consumer_amount_changed": True,
            "per_diem_interest_only": False,
        },
        evidence=("DOC-SETTLEMENT",),
    )
    info2 = record_event(
        rt,
        APP,
        "post_consummation_event_info",
        by=OFFICER,
        occurred_at=when(5, 2),
        payload={
            "credit_request_id": CR,
            "subject_id": CR,
            "consummation_event_id": close.event_id,
            "settlement_event_on": "2027-04-18",
            "amount_change": "recording_fee",
            "consumer_amount_changed": True,
            "per_diem_interest_only": False,
        },
        evidence=("DOC-SETTLEMENT",),
    )
    content = "Corrected closing disclosure with refund and settlement correction."
    for label, sent in (
        ("CD-ON", when(5, 19)),
        ("CD-LATE", when(5, 20)),
        ("CD-INFO-ON", when(5, 31)),
        ("CD-INFO-LATE", when(6, 1)),
    ):
        rt.conn.execute(
            "INSERT INTO communication (communication_id, application_id, template_id, template_version, "
            "recipient_party_id, method, sent_at, content, content_sha256, data_snapshot, created_at, created_by) "
            "VALUES (?, ?, 'N-08-CD', '1', ?, 'us_mail', ?, ?, ?, ?, ?, ?)",
            (
                label,
                APP,
                recipient,
                sent.isoformat(),
                content,
                hashlib.sha256(content.encode()).hexdigest(),
                json.dumps(
                    {
                        "credit_request_id": CR,
                        "refund_amount": "75.00",
                        "settlement_change": "recording_fee",
                        "information_event_id": info.event_id,
                    }
                ),
                sent.isoformat(),
                OFFICER,
            ),
        )
    for label, sent in (
        ("CD-ON", when(5, 19)),
        ("CD-LATE", when(5, 20)),
        ("CD-INFO-ON", when(5, 31)),
        ("CD-INFO-LATE", when(6, 1)),
    ):
        record_event(
            rt,
            APP,
            "notice_sent:N-08-CD",
            by=OFFICER,
            occurred_at=sent,
            payload={
                "notice_id": "N-08-CD",
                "communication_ids": [label],
                "credit_request_id": CR,
                "sent_at": sent.isoformat(),
                "method": "us_mail",
            },
        )
    warnings(rt, APP)
    rows = deadlines_of(rt, APP)
    assert any(r.deadline_rule_id == "DL-07a" and r.cls == "O" for r in rows)
    a = [r for r in rows if r.deadline_rule_id == "DL-07a" and r.trigger_event_id == close.event_id and r.cls == "M"]
    b = [r for r in rows if r.deadline_rule_id == "DL-07b" and r.trigger_event_id == info.event_id and r.cls == "M"]
    assert len(a) == len(b) == 1
    assert str(a[0].due_at) == "2027-05-19" and str(b[0].due_at) == "2027-05-31"
    close_runtime(rt)
    return {"close": close.event_id, "info": info.event_id, "info2": info2.event_id}


def deadline_row(api, rule, trigger):
    result = api.get(f"/applications/{APP}/deadlines", OFFICER)
    assert result.status_code == 200, result.text
    matches = [
        row for row in result.json()["legal"] if row["deadline_rule_id"] == rule and row["trigger_event_id"] == trigger
    ]
    assert len(matches) == 1
    return matches[0]


@pytest.mark.parametrize(
    ("refund", "cd", "status"),
    [("2027-05-18T10:00:00-05:00", "CD-ON", "met"), ("2027-05-19T10:00:00-05:00", "CD-LATE", "missed")],
)
@pytest.mark.operation("trid.tolerance_cure")
@pytest.mark.spec("AT-38", "AT-61")
def test_completion_dl07a_uses_later_actual_refund_and_corrected_cd(api, trid_completion_setup, refund, cd, status):
    body = {
        "credit_request_id": CR,
        "consummation_event_id": trid_completion_setup["close"],
        "excess_evidence_document_id": "DOC-EXCESS",
        "refund_amount": "75.00",
        "refund_occurred_at": refund,
        "refund_evidence_document_id": "DOC-REFUND",
        "corrected_cd_communication_id": cd,
    }
    open_duty = deadline_row(api, "DL-07a", trid_completion_setup["close"])
    assert open_duty["satisfied_by_event_id"] is None
    assert (
        api.post(
            f"/applications/{APP}/trid/tolerance-cure", {**body, "refund_evidence_document_id": "missing"}, OFFICER
        ).status_code
        == 422
    )
    assert (
        api.post(
            f"/applications/{APP}/trid/tolerance-cure", {**body, "corrected_cd_communication_id": "missing"}, OFFICER
        ).status_code
        == 422
    )
    assert deadline_row(api, "DL-07a", trid_completion_setup["close"]) == open_duty
    response = api.post(f"/applications/{APP}/trid/tolerance-cure", body, OFFICER)
    assert response.status_code == 200, response.text
    row = deadline_row(api, "DL-07a", trid_completion_setup["close"])
    assert row["status"] == status and row["due_at"] == "2027-05-19"
    assert row["satisfied_by_event_id"] == response.json()["event_id"]


@pytest.mark.parametrize(("cd", "status"), [("CD-INFO-ON", "met"), ("CD-INFO-LATE", "missed")])
@pytest.mark.operation("trid.post_consummation_correction")
@pytest.mark.spec("AT-38")
def test_completion_dl07b_uses_info_trigger_and_actual_corrected_cd(api, trid_completion_setup, cd, status):
    body = {
        "credit_request_id": CR,
        "information_event_id": trid_completion_setup["info"],
        "corrected_cd_communication_id": cd,
        "correction_evidence_document_id": "DOC-CORRECTED-CD",
    }
    response = api.post(f"/applications/{APP}/trid/post-consummation-correction", body, OFFICER)
    assert response.status_code == 200, response.text
    row = deadline_row(api, "DL-07b", trid_completion_setup["info"])
    assert row["status"] == status and row["due_at"] == "2027-05-31"
    assert row["satisfied_by_event_id"] == response.json()["event_id"]


@pytest.mark.operation("trid.post_consummation_info")
def test_completion_dl07b_records_settlement_date_separately_from_info_receipt(api, trid_completion_setup):
    body = {
        "credit_request_id": CR,
        "consummation_event_id": trid_completion_setup["close"],
        "settlement_event_on": "2027-04-19",
        "information_received_at": "2027-05-01T10:00:00-05:00",
        "amount_change_evidence_document_id": "DOC-SETTLEMENT",
        "description": "Recording fee paid by the consumer changed after settlement",
        "amount_change": "recording_fee",
        "consumer_amount_changed": True,
        "per_diem_interest_only": False,
    }
    response = api.post(f"/applications/{APP}/trid/post-consummation-info", body, OFFICER)
    assert response.status_code == 200, response.text
    row = deadline_row(api, "DL-07b", response.json()["information_event_id"])
    assert row["due_at"] == "2027-05-31" and row["status"] in ("open", "missed")


@pytest.mark.operation("trid.post_consummation_correction")
@pytest.mark.spec("AT-38")
def test_completion_dl07b_correction_does_not_complete_other_information_event(api, trid_completion_setup):
    body = {
        "credit_request_id": CR,
        "information_event_id": trid_completion_setup["info"],
        "corrected_cd_communication_id": "CD-INFO-ON",
        "correction_evidence_document_id": "DOC-CORRECTED-CD",
    }
    response = api.post(f"/applications/{APP}/trid/post-consummation-correction", body, OFFICER)
    assert response.status_code == 200, response.text
    first = deadline_row(api, "DL-07b", trid_completion_setup["info"])
    second = deadline_row(api, "DL-07b", trid_completion_setup["info2"])
    assert first["status"] == "met"
    assert second["status"] in ("open", "missed") and second["satisfied_by_event_id"] is None
    body["information_event_id"] = trid_completion_setup["info2"]
    assert api.post(f"/applications/{APP}/trid/post-consummation-correction", body, OFFICER).status_code != 200


@pytest.mark.operation("trid.record_corrected_disclosure", "trid.tolerance_cure")
def test_completion_external_corrected_disclosure_can_support_refund(api, trid_completion_setup):
    recipient_rt = open_runtime(api.db, clock=FixedClock(when(6, 10)), reference_dir=REFERENCE_DIR)
    recipient = recipient_rt.conn.execute(
        "SELECT party_id FROM application_party WHERE application_id = ? ORDER BY id LIMIT 1", (APP,)
    ).fetchone()[0]
    close_runtime(recipient_rt)
    recorded = api.post(
        f"/applications/{APP}/trid/corrected-disclosure",
        {
            "credit_request_id": CR,
            "recipient_party_id": recipient,
            "method": "us_mail",
            "delivered_at": when(5, 19).isoformat(),
            "evidence_document_id": "DOC-CORRECTED-CD",
            "version_reference": "corrected version 2",
            "change_kind": "refund_amount",
            "change_value": "75.00",
        },
        OFFICER,
    )
    assert recorded.status_code == 200, recorded.text
    response = api.post(
        f"/applications/{APP}/trid/tolerance-cure",
        {
            "credit_request_id": CR,
            "consummation_event_id": trid_completion_setup["close"],
            "excess_evidence_document_id": "DOC-EXCESS",
            "refund_amount": "75.00",
            "refund_occurred_at": when(5, 18).isoformat(),
            "refund_evidence_document_id": "DOC-REFUND",
            "corrected_cd_communication_id": recorded.json()["communication_id"],
        },
        OFFICER,
    )
    assert response.status_code == 200, response.text
    assert deadline_row(api, "DL-07a", trid_completion_setup["close"])["status"] == "met"


@pytest.mark.operation("trid.record_corrected_disclosure", "trid.tolerance_cure")
def test_completion_rejects_wrong_external_evidence_and_reuses_identical_cure(api, trid_completion_setup):
    bad = api.post(
        f"/applications/{APP}/trid/corrected-disclosure",
        {
            "credit_request_id": "OTHER",
            "recipient_party_id": "OTHER",
            "method": "us_mail",
            "delivered_at": when(5, 19).isoformat(),
            "evidence_document_id": "DOC-CORRECTED-CD",
            "version_reference": "version 2",
            "change_kind": "refund_amount",
            "change_value": "75.00",
        },
        OFFICER,
    )
    assert bad.status_code != 200
    body = {
        "credit_request_id": CR,
        "consummation_event_id": trid_completion_setup["close"],
        "excess_evidence_document_id": "DOC-EXCESS",
        "refund_amount": "75.00",
        "refund_occurred_at": when(5, 18).isoformat(),
        "refund_evidence_document_id": "DOC-REFUND",
        "corrected_cd_communication_id": "CD-ON",
    }
    first = api.post(f"/applications/{APP}/trid/tolerance-cure", body, OFFICER)
    second = api.post(f"/applications/{APP}/trid/tolerance-cure", body, OFFICER)
    assert first.status_code == second.status_code == 200
    assert first.json()["event_id"] == second.json()["event_id"]
