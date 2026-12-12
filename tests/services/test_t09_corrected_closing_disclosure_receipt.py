"""A genuine corrected Closing Disclosure receipt can start the new waiting period."""

import hashlib
import json
from datetime import date

import pytest

from los.deadlines.trid import CORRECTED_CD_RECEIVED, corrected_disclosure_wait
from los.errors import FactError
from los.notices.send import record_receipt, register_notice_event_types
from los.workflow.events import events_of, record_event
from tests.services.test_disclosures import APP, CR, USER, app_rt, at  # noqa: F401


def store_sent_disclosure(rt, identifier, when, correction=None, *, include_correction_in_event=True):
    text = f"Fictional issued Closing Disclosure {identifier}."
    snapshot = {"credit_request_id": CR}
    if correction is not None:
        snapshot["correction"] = correction
    rt.conn.execute(
        "INSERT INTO communication (communication_id, application_id, template_id, template_version,"
        " recipient_party_id, is_copy, method, sent_at, content, content_sha256, data_snapshot, created_at, created_by)"
        " VALUES (?, ?, 'N-08-CD', 'test', 'P1', 0, 'in_person', ?, ?, ?, ?, ?, ?)",
        (
            identifier,
            APP,
            when.isoformat(),
            text,
            hashlib.sha256(text.encode()).hexdigest(),
            json.dumps(snapshot),
            rt.clock.now().isoformat(),
            USER,
        ),
    )
    register_notice_event_types(rt)
    details = {"credit_request_id": CR, "communication_ids": [identifier], "method": "in_person"}
    if correction is not None and include_correction_in_event:
        details["correction"] = correction
    record_event(rt, APP, "notice_sent:N-08-CD", by=USER, occurred_at=when, payload=details)


@pytest.mark.spec("N-08", "DL-06")
@pytest.mark.parametrize("required", [True, False])
def test_corrected_closing_disclosure_receipt_opens_a_wait_only_for_the_verified_decision(app_rt, required):  # noqa: F811
    store_sent_disclosure(app_rt, "CD-ORIGINAL", at(2027, 2, 22))
    correction = {"previous_communication_id": "CD-ORIGINAL", "new_wait_required": required}
    store_sent_disclosure(app_rt, "CD-CORRECTED", at(2027, 2, 24), correction)
    received_at = at(2027, 2, 26)
    record_receipt(app_rt, "CD-CORRECTED", received_at, "actual", by=USER, note="Fictional receipt")
    (usual_receipt,) = events_of(app_rt, APP, "EV-14")
    assert usual_receipt.payload["communication_id"] == "CD-CORRECTED"
    correct = events_of(app_rt, APP, CORRECTED_CD_RECEIVED)
    if required:
        (receipt,) = correct
        assert receipt.payload["credit_request_id"] == CR
        assert receipt.payload["previous_communication_id"] == "CD-ORIGINAL"
        assert corrected_disclosure_wait(app_rt, APP, None, receipt).due_at == date(2027, 3, 2)
    else:
        assert correct == []


@pytest.mark.spec("N-08", "DL-06")
def test_corrected_closing_disclosure_receipt_rejects_a_wait_flag_without_send_evidence(app_rt):  # noqa: F811
    correction = {"previous_communication_id": "CD-ORIGINAL", "new_wait_required": True}
    store_sent_disclosure(app_rt, "CD-ORIGINAL", at(2027, 2, 22))
    store_sent_disclosure(app_rt, "CD-CORRECTED", at(2027, 2, 24), correction, include_correction_in_event=False)
    with pytest.raises(FactError, match="send evidence"):
        record_receipt(app_rt, "CD-CORRECTED", at(2027, 2, 26), "actual", by=USER, note="Fictional receipt")
    assert events_of(app_rt, APP, CORRECTED_CD_RECEIVED) == []
    assert events_of(app_rt, APP, "EV-14") == []


@pytest.mark.spec("N-08", "DL-06", "G-05")
def test_corrected_closing_disclosure_holds_consumation_until_receipt_and_wait(app_rt):  # noqa: F811
    from los.workflow.gates import check

    app_rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-04', '1', 'credit_request', ?, 'covered', '{}', ?)",
        (CR, app_rt.clock.now().isoformat()),
    )
    store_sent_disclosure(app_rt, "CD-ORIGINAL", at(2027, 2, 22))
    record_receipt(app_rt, "CD-ORIGINAL", at(2027, 2, 22), "actual", by=USER, note="Fictional original receipt")
    correction = {"previous_communication_id": "CD-ORIGINAL", "new_wait_required": True}
    store_sent_disclosure(app_rt, "CD-CORRECTED", at(2027, 2, 24), correction)

    def blockers(day):
        return {blocker.code for blocker in check(app_rt, "G-05", APP, consummation_date=day).blockers}

    assert "DL-06_NOT_MET" in blockers(date(2027, 2, 26))
    record_receipt(app_rt, "CD-CORRECTED", at(2027, 2, 26), "actual", by=USER, note="Fictional corrected receipt")
    assert "DL-06_NOT_MET" not in blockers(date(2027, 2, 26))
    assert "G05_BEFORE_EARLIEST_CONSUMMATION_DATE" in blockers(date(2027, 3, 1))
    assert "G05_BEFORE_EARLIEST_CONSUMMATION_DATE" not in blockers(date(2027, 3, 2))


@pytest.mark.spec("N-08", "DL-06")
def test_corrected_closing_disclosure_receipt_after_consummation_does_not_start_wait(app_rt):  # noqa: F811
    store_sent_disclosure(app_rt, "CD-ORIGINAL", at(2027, 2, 22))
    correction = {"previous_communication_id": "CD-ORIGINAL", "new_wait_required": True}
    store_sent_disclosure(app_rt, "CD-CORRECTED", at(2027, 2, 24), correction)
    record_event(app_rt, APP, "EV-16", by=USER, occurred_at=at(2027, 2, 25), payload={"credit_request_id": CR})
    record_receipt(app_rt, "CD-CORRECTED", at(2027, 3, 2), "actual", by=USER, note="Fictional receipt")
    assert not events_of(app_rt, APP, CORRECTED_CD_RECEIVED)
    assert len(events_of(app_rt, APP, "EV-14")) == 1


@pytest.mark.spec("N-08", "DL-06")
def test_corrected_closing_disclosure_late_recorded_receipt_uses_known_consummation(app_rt):  # noqa: F811
    store_sent_disclosure(app_rt, "CD-ORIGINAL", at(2027, 2, 22))
    correction = {"previous_communication_id": "CD-ORIGINAL", "new_wait_required": True}
    store_sent_disclosure(app_rt, "CD-CORRECTED", at(2027, 2, 24), correction)
    record_event(app_rt, APP, "EV-16", by=USER, occurred_at=at(2027, 2, 25), payload={"credit_request_id": CR})
    record_receipt(app_rt, "CD-CORRECTED", at(2027, 2, 26), "actual", by=USER, note="Fictional receipt")
    assert not events_of(app_rt, APP, CORRECTED_CD_RECEIVED)
