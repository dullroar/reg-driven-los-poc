"""send_notice and record_receipt: the record of each delivery (N-R2, N-R3, 3.10)."""

import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.errors import ControlError, FactError, WorkflowError
from los.notices.render import appraisal_notice_data
from los.notices.send import record_e_consent, record_electronic_evidence, record_receipt, send_notice
from los.workflow.events import events_of

APP = "APP1"
PARTIES = ("P1", "P2")


def at(year, month, day, hour=10):
    return datetime(year, month, day, hour, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


@pytest.fixture
def app_rt(rt):
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, now))
    for party in PARTIES:
        rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES (?, ?, 'u1')", (party, now))
        rt.conn.execute(
            "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
            " VALUES (?, ?, ?, ?, 'u1')",
            (f"AP-{party}", APP, party, now),
        )
    return rt


def send(rt, recipients=("P1",), method="us_mail", **extra):
    return send_notice(
        rt,
        APP,
        "N-03",
        recipient_party_ids=list(recipients),
        method=method,
        by="u1",
        data=appraisal_notice_data(rt),
        **extra,
    )


def evidence_for(rt, party, *, consumer=True):
    def add(kind, day, data):
        return record_electronic_evidence(
            rt, APP, party, kind, at(2027, 2, day), {"reference": "Synthetic", **data}, by="u1"
        )

    ids = [add("agreement", 20, {}), add("delivery", 21, {"notice_id": "N-03", "retainable": True, "form": "pdf"})]
    if consumer:
        ids.append(
            add(
                "consumer_consent",
                23,
                {
                    "disclosures_at": at(2027, 2, 21).isoformat(),
                    "hardware_statement_at": at(2027, 2, 22).isoformat(),
                    "confirmation_at": at(2027, 2, 24).isoformat(),
                    "affirmative": True,
                    "electronic_confirmation": True,
                    "access_demonstrated": True,
                    "required_statement_complete": True,
                    "hardware_statement_complete": True,
                    "notice_ids": ["N-03"],
                    "form": "pdf",
                },
            )
        )
    return ids


@pytest.mark.spec("N-R2")
def test_two_recipients_give_two_rows_original_first(app_rt):
    ids = send(app_rt, recipients=("P2", "P1"))
    rows = app_rt.conn.execute(
        "SELECT recipient_party_id, is_copy, content FROM communication ORDER BY is_copy"
    ).fetchall()
    assert len(ids) == 2
    assert [(r["recipient_party_id"], r["is_copy"]) for r in rows] == [("P2", 0), ("P1", 1)]
    assert rows[0]["content"] == rows[1]["content"]


@pytest.mark.spec("N-R2")
def test_the_send_event_is_recorded_once_with_the_communication_ids(app_rt):
    ids = send(app_rt, recipients=("P1", "P2"))
    events = events_of(app_rt, APP, "notice_sent:N-03")
    assert len(events) == 1
    assert events[0].payload["communication_ids"] == ids


@pytest.mark.spec("N-R2")
def test_a_party_outside_the_application_is_refused(app_rt):
    with pytest.raises(FactError):
        send(app_rt, recipients=("P9",))
    assert app_rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0] == 0


@pytest.mark.spec("N-R3")
def test_electronic_delivery_with_no_consent_is_refused(app_rt):
    with pytest.raises(ControlError) as error:
        send(app_rt, method="electronic")
    assert "N-R3" in error.value.spec_ids
    assert app_rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0] == 0


@pytest.mark.spec("N-R3")
def test_consent_after_the_send_time_does_not_count(app_rt):
    record_e_consent(app_rt, "P1", at(2027, 3, 5), "web form", by="u1")
    with pytest.raises(ControlError):
        send(app_rt, method="electronic", sent_at=at(2027, 3, 2))


@pytest.mark.spec("N-R3")
def test_electronic_delivery_with_earlier_consent_is_stored_with_the_consent(app_rt):
    ids = evidence_for(app_rt, "P1")
    (communication_id,) = send(app_rt, method="electronic")
    rows = app_rt.conn.execute(
        "SELECT evidence_id FROM communication_electronic_evidence WHERE communication_id = ?", (communication_id,)
    ).fetchall()
    assert {row[0] for row in rows} == set(ids)


@pytest.mark.spec("N-R3")
def test_paper_delivery_needs_no_consent(app_rt):
    assert len(send(app_rt, method="us_mail")) == 1


@pytest.mark.spec("N-01", "N-09")
@pytest.mark.parametrize("notice_id", ["N-01", "N-09"])
def test_decision_notices_require_written_delivery(app_rt, notice_id):
    data = dict(
        creditor_name="Sample lender",
        creditor_address="Sample address",
        action_statement="Denied",
        reasons=[{"rank": 1, "label": "Repayment capacity"}],
        ecoa_agency_name_address="FCA",
        review_request_days=30,
        consumer_report=None,
        decision="Denial upheld",
        decided_on="2027-03-01",
    )
    with pytest.raises(ControlError, match="written"):
        send_notice(app_rt, APP, notice_id, recipient_party_ids=["P1"], method="oral", by="u1", data=data)
    assert app_rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0] == 0


def determine(rt, rule_id, outcome):
    """Store one determination of a credit request of the application."""
    now = rt.clock.now().isoformat()
    rt.conn.execute(
        "INSERT OR IGNORE INTO credit_request (id, application_id, created_at, created_by) VALUES ('CR1', ?, ?, 'u1')",
        (APP, now),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES (?, '1', 'credit_request', 'CR1', ?, '{}', ?)",
        (rule_id, outcome, now),
    )


@pytest.mark.spec("N-04", "N-08", "AT-06")
@pytest.mark.parametrize(
    ("notice_id", "rule_id", "outcome"),
    [("N-08-LE", "AR-04", "not_covered"), ("N-08-CD", "AR-04", "not_covered"), ("N-04", "AR-09", "not_required")],
)
def test_a_notice_that_does_not_apply_is_refused(app_rt, notice_id, rule_id, outcome):
    determine(app_rt, rule_id, outcome)
    with pytest.raises(WorkflowError, match=rule_id):
        send_notice(app_rt, APP, notice_id, recipient_party_ids=["P1"], method="us_mail", by="u1", data={})
    assert app_rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0] == 0


@pytest.mark.spec("N-03")
def test_a_notice_with_no_such_condition_is_not_affected(app_rt):
    determine(app_rt, "AR-04", "not_covered")
    determine(app_rt, "AR-09", "not_required")
    assert len(send(app_rt)) == 1


@pytest.mark.spec("N-R3")
def test_a_legal_entity_needs_no_consent(app_rt):
    app_rt.store.set("party", "P1", "party_kind", "legal_entity", source="seed", collected_by="u1")
    evidence_for(app_rt, "P1", consumer=False)
    assert len(send(app_rt, method="electronic")) == 1


@pytest.mark.spec("N-03")
def test_stored_content_cannot_be_changed(app_rt):
    (communication_id,) = send(app_rt)
    for column, value in (("content", "x"), ("sent_at", "2020-01-01T00:00:00+00:00"), ("data_snapshot", "{}")):
        with pytest.raises(sqlite3.DatabaseError):
            app_rt.conn.execute(
                f"UPDATE communication SET {column} = ? WHERE communication_id = ?", (value, communication_id)
            )
    with pytest.raises(sqlite3.DatabaseError):
        app_rt.conn.execute("DELETE FROM communication WHERE communication_id = ?", (communication_id,))


@pytest.mark.spec("N-03")
def test_the_row_keeps_the_version_the_snapshot_and_the_hash(app_rt):
    import hashlib
    import json

    (communication_id,) = send(app_rt)
    row = app_rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (communication_id,)).fetchone()
    assert row["template_id"] == "N-03"
    assert row["template_version"] == "1"
    assert json.loads(row["data_snapshot"]) == {"creditor_name": "Demonstration Farm Credit, ACA"}
    assert row["content_sha256"] == hashlib.sha256(row["content"].encode()).hexdigest()


@pytest.mark.spec("N-01")
def test_receipt_is_recorded_once_and_the_event_carries_received_at(app_rt):
    (communication_id,) = send(app_rt)
    received = at(2027, 3, 4) + timedelta(hours=1)
    record_receipt(app_rt, communication_id, received, "actual", by="u1")
    row = app_rt.conn.execute(
        "SELECT received_at, receipt_basis FROM communication WHERE communication_id = ?", (communication_id,)
    ).fetchone()
    assert (row["received_at"], row["receipt_basis"]) == (received.isoformat(), "actual")
    (event,) = events_of(app_rt, APP, "notice_received:N-03")
    assert event.payload["received_at"] == received.isoformat()
    with pytest.raises(ControlError):
        record_receipt(app_rt, communication_id, received, "actual", by="u1")


@pytest.mark.spec("N-01")
def test_receipt_basis_must_be_actual_or_presumed(app_rt):
    (communication_id,) = send(app_rt)
    with pytest.raises(FactError):
        record_receipt(app_rt, communication_id, at(2027, 3, 4), "guess", by="u1")


def test_legacy_consent_does_not_prove_a_prospective_electronic_delivery(app_rt):
    record_e_consent(app_rt, "P1", at(2027, 2, 20), "web form", by="u1")
    with pytest.raises(ControlError):
        send(app_rt, method="electronic")
    assert app_rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0] == 0


def test_entity_electronic_delivery_needs_its_agreement(app_rt):
    app_rt.store.set("party", "P1", "party_kind", "legal_entity", source="seed", collected_by="u1")
    with pytest.raises(ControlError):
        send(app_rt, method="electronic")


def test_each_recipient_needs_evidence_and_send_is_atomic(app_rt):
    evidence_for(app_rt, "P1")
    with pytest.raises(ControlError):
        send(app_rt, recipients=("P1", "P2"), method="electronic")
    assert app_rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0] == 0
    assert not events_of(app_rt, APP, "notice_sent:N-03")
    evidence_for(app_rt, "P2")
    assert len(send(app_rt, recipients=("P1", "P2"), method="electronic")) == 2


@pytest.mark.parametrize("kind", ["withdrawal", "material_change"])
def test_withdrawal_and_material_change_stop_subsequent_send(app_rt, kind):
    evidence_for(app_rt, "P1")
    record_electronic_evidence(app_rt, APP, "P1", kind, at(2027, 2, 25), {"reference": "Synthetic"}, by="u1")
    with pytest.raises(ControlError):
        send(app_rt, method="electronic")
    assert len(send(app_rt, method="us_mail")) == 1


def test_reapplying_schema_preserves_legacy_communication_and_consent(app_rt):
    from los.db.schema import init_db

    consent = record_e_consent(app_rt, "P1", at(2027, 2, 20), "web form", by="u1")
    communication = send(app_rt)[0]
    before = tuple(
        app_rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (communication,)).fetchone()
    )
    app_rt.conn.execute("DROP TABLE communication_electronic_evidence")
    app_rt.conn.execute("DROP TABLE electronic_delivery_evidence")
    init_db(app_rt.conn, app_rt.catalog)
    after = tuple(
        app_rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (communication,)).fetchone()
    )
    assert after == before
    assert app_rt.conn.execute("SELECT 1 FROM e_consent WHERE e_consent_id = ?", (consent,)).fetchone()


@pytest.mark.parametrize(
    "field,bad",
    [
        ("disclosures_at", "2027-02-23T10:00:00-06:00"),
        ("hardware_statement_at", "2027-02-23T10:00:00-06:00"),
        ("confirmation_at", "2027-03-01T09:00:00-06:00"),
        ("electronic_confirmation", False),
        ("access_demonstrated", False),
        ("required_statement_complete", False),
        ("hardware_statement_complete", False),
        ("form", "html"),
    ],
)
def test_incomplete_or_late_consumer_proof_does_not_allow_send(app_rt, field, bad):
    evidence_for(app_rt, "P1", consumer=False)
    proof = {
        "reference": "Synthetic",
        "disclosures_at": at(2027, 2, 21).isoformat(),
        "hardware_statement_at": at(2027, 2, 22).isoformat(),
        "confirmation_at": at(2027, 2, 24).isoformat(),
        "affirmative": True,
        "electronic_confirmation": True,
        "access_demonstrated": True,
        "required_statement_complete": True,
        "hardware_statement_complete": True,
        "notice_ids": ["N-03"],
        "form": "pdf",
    }
    proof[field] = bad
    record_electronic_evidence(app_rt, APP, "P1", "consumer_consent", at(2027, 2, 23), proof, by="u1")
    with pytest.raises(ControlError):
        send(app_rt, method="electronic")


def test_material_change_needs_revised_statement_and_new_confirmation(app_rt):
    evidence_for(app_rt, "P1")
    record_electronic_evidence(
        app_rt, APP, "P1", "material_change", at(2027, 2, 25), {"reference": "Synthetic"}, by="u1"
    )
    proof = {
        "reference": "Synthetic",
        "disclosures_at": at(2027, 2, 21).isoformat(),
        "hardware_statement_at": at(2027, 2, 22).isoformat(),
        "confirmation_at": at(2027, 2, 27).isoformat(),
        "affirmative": True,
        "electronic_confirmation": True,
        "access_demonstrated": True,
        "required_statement_complete": True,
        "hardware_statement_complete": True,
        "revised_withdrawal_rights": True,
        "notice_ids": ["N-03"],
        "form": "pdf",
    }
    record_electronic_evidence(app_rt, APP, "P1", "consumer_consent", at(2027, 2, 26), proof, by="u1")
    with pytest.raises(ControlError):
        send(app_rt, method="electronic")
    proof["hardware_statement_at"] = at(2027, 2, 26, 9).isoformat()
    record_electronic_evidence(app_rt, APP, "P1", "consumer_consent", at(2027, 2, 26), proof, by="u1")
    assert len(send(app_rt, method="electronic")) == 1


def test_nonconsumer_individual_uses_agreement_and_not_consumer_proof(app_rt):
    app_rt.store.set("party", "P1", "party_kind", "individual", source="seed", collected_by="u1")
    determine(app_rt, "AR-01", "agricultural")
    now = app_rt.clock.now().isoformat()
    app_rt.conn.execute(
        "INSERT INTO purpose_allocation (id, credit_request_id, created_at, created_by) VALUES ('PA1', 'CR1', ?, 'u1')",
        (now,),
    )
    app_rt.store.set("purpose_allocation", "PA1", "purpose_class", "agricultural", source="seed", collected_by="u1")
    app_rt.store.set("purpose_allocation", "PA1", "amount", "50000.00", source="seed", collected_by="u1")
    evidence_for(app_rt, "P1", consumer=False)
    assert len(send(app_rt, method="electronic")) == 1


def test_newer_negative_retainability_does_not_use_older_positive(app_rt):
    evidence_for(app_rt, "P1")
    record_electronic_evidence(
        app_rt,
        APP,
        "P1",
        "delivery",
        at(2027, 2, 25),
        {"reference": "Synthetic", "notice_id": "N-03", "retainable": False, "form": "pdf"},
        by="u1",
    )
    with pytest.raises(ControlError):
        send(app_rt, method="electronic")


def test_change_between_consent_and_confirmation_needs_new_consent(app_rt):
    evidence_for(app_rt, "P1")
    record_electronic_evidence(
        app_rt, APP, "P1", "material_change", at(2027, 2, 24, 9), {"reference": "Synthetic"}, by="u1"
    )
    with pytest.raises(ControlError):
        send(app_rt, method="electronic")


def test_stale_business_determination_does_not_remove_consumer_proof(app_rt):
    app_rt.store.set("party", "P1", "party_kind", "individual", source="seed", collected_by="u1")
    determine(app_rt, "AR-01", "agricultural")
    evidence_for(app_rt, "P1", consumer=False)
    with pytest.raises(ControlError):
        send(app_rt, method="electronic")


def test_later_recorded_evidence_does_not_authorize_backdated_send(app_rt):
    evidence_for(app_rt, "P1")
    with pytest.raises(ControlError):
        send(app_rt, method="electronic", sent_at=at(2027, 2, 28))


def test_each_recipient_has_own_evidence_at_separate_send_times(app_rt):
    evidence_for(app_rt, "P1")
    evidence_for(app_rt, "P2")
    first = send(app_rt, recipients=("P1",), method="electronic")[0]
    app_rt.clock.set(at(2027, 3, 2))
    record_electronic_evidence(app_rt, APP, "P1", "withdrawal", at(2027, 3, 2, 9), {"reference": "Synthetic"}, by="u1")
    with pytest.raises(ControlError):
        send(app_rt, recipients=("P1",), method="electronic")
    second = send(app_rt, recipients=("P2",), method="electronic")[0]
    rows = app_rt.conn.execute(
        "SELECT recipient_party_id, sent_at FROM communication WHERE communication_id IN (?, ?) ORDER BY sent_at",
        (first, second),
    ).fetchall()
    assert [row["recipient_party_id"] for row in rows] == ["P1", "P2"]
    assert rows[0]["sent_at"] < rows[1]["sent_at"]
