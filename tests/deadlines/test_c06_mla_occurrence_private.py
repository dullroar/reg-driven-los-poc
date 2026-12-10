"""Actual rule-state projection and G05 use for scoped MLA disclosure."""

import los.workflow.gates.g05_g07  # noqa: F401
from los.deadlines.engine import deadlines_of, sync
from los.workflow.gates import check
from tests.deadlines.test_conditions import determine

APP = "s01-app-1"
REQUEST = "s01-cr-1"


def test_mla_affirmative_coverage_creates_undated_person_scoped_duty_and_blocks(seeded_rt):
    determine(
        seeded_rt,
        "AR-21",
        "credit_request",
        REQUEST,
        "covered",
        consumers=[{"party_id": "s01-party-1", "status": "covered"}],
    )
    sync(seeded_rt, APP)
    rows = [row for row in deadlines_of(seeded_rt, APP) if row.deadline_rule_id == "DL-41"]
    assert len(rows) == 1
    assert rows[0].subject_id == "s01-party-1" and rows[0].status == "open" and rows[0].due_at is None
    assert any(block.code == "DL-41_NOT_MET" for block in check(seeded_rt, "G-05", APP).blockers)
    sync(seeded_rt, APP)
    assert [row.deadline_id for row in deadlines_of(seeded_rt, APP) if row.deadline_rule_id == "DL-41"] == [
        rows[0].deadline_id
    ]


def test_mla_unknown_does_not_introduce_an_extra_global_block(seeded_rt):
    determine(seeded_rt, "AR-21", "credit_request", REQUEST, "indeterminate")
    sync(seeded_rt, APP)
    assert not [row for row in deadlines_of(seeded_rt, APP) if row.deadline_rule_id == "DL-41"]
    assert not any(block.code == "DL-41_NOT_MET" for block in check(seeded_rt, "G-05", APP).blockers)


def test_mla_attested_scoped_delivery_meets_then_terms_revision_creates_new_occurrence(seeded_rt):
    import los.operations.mla_disclosure_private  # noqa: F401
    from los.workflow.events import record_event

    rt = seeded_rt
    conn = rt.conn
    for doc in ("W1", "O1"):
        conn.execute(
            "INSERT INTO document (id,created_at,created_by) VALUES (?, ?, ?)",
            (doc, rt.clock.now().isoformat(), "u-officer"),
        )
    conn.execute(
        "INSERT INTO term_set (credit_request_id,stage,amount,rate,maturity_date,first_payment_date,"
        "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at) VALUES "
        "('s01-cr-1','approved','1000','5','2030-01-01','2027-04-01','actual_365','monthly',"
        "'90','u-officer','2027-02-28T12:00:00-06:00')"
    )
    term = conn.execute("SELECT max(term_set_id) FROM term_set").fetchone()[0]
    determine(
        rt,
        "AR-21",
        "credit_request",
        REQUEST,
        "covered",
        consumers=[{"party_id": "s01-party-1", "status": "covered"}],
    )
    sync(rt, APP)
    row = next(r for r in deadlines_of(rt, APP) if r.deadline_rule_id == "DL-41")
    now = rt.clock.now()
    payload = {
        "credit_request_id": REQUEST,
        "party_id": "s01-party-1",
        "term_set_id": term,
        "written_at": now.isoformat(),
        "oral_at": now.isoformat(),
        "written_document_id": "W1",
        "oral_document_id": "O1",
        "attestation": {
            "retainable": True,
            "mapr_statement": True,
            "payment_description": True,
            "scope_attested": True,
            "method": "in_person",
        },
    }
    event = record_event(
        rt, APP, "mla_disclosure_in_person_attested_draft", by="u-officer", payload=payload, evidence=["W1", "O1"]
    )
    from datetime import timedelta

    from los.deadlines.mla_disclosure_evidence_private import assess_party

    assert assess_party(rt, APP, REQUEST, "s01-party-1", obligation_at=now - timedelta(seconds=1)).status == "review"
    found = next(r for r in deadlines_of(rt, APP) if r.deadline_id == row.deadline_id)
    assert found.status == "met" and found.satisfied_by_event_id == event.event_id
    assert not any(block.code == "DL-41_NOT_MET" for block in check(rt, "G-05", APP).blockers)
    # Denial then an actual committee reversal creates a new epoch; prior evidence stays historical.
    import los.services.review  # noqa: F401

    record_event(rt, APP, "EV-10", by="u-officer", payload={"decision": "deny", "affected_request_ids": [REQUEST]})
    record_event(rt, APP, "committee_decision_made", by="u-officer", payload={"upheld": False})
    reversed_rows = [r for r in deadlines_of(rt, APP) if r.deadline_rule_id == "DL-41"]
    assert len(reversed_rows) == 2 and any(r.status == "open" for r in reversed_rows)
    assert any(r.deadline_id == row.deadline_id and r.status == "met" for r in reversed_rows)
    assert any(block.code == "DL-41_NOT_MET" for block in check(rt, "G-05", APP).blockers)
    record_event(
        rt, APP, "mla_disclosure_in_person_attested_draft", by="u-officer", payload=payload, evidence=["W1", "O1"]
    )
    assert not any(block.code == "DL-41_NOT_MET" for block in check(rt, "G-05", APP).blockers)
    conn.execute(
        "INSERT INTO term_set (credit_request_id,stage,amount,rate,maturity_date,first_payment_date,"
        "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at) SELECT "
        "credit_request_id,'approved',amount,'9',maturity_date,first_payment_date,accrual_basis,"
        "payment_frequency,payment_amount,recorded_by,recorded_at FROM term_set WHERE term_set_id=?",
        (term,),
    )
    sync(rt, APP)
    rows = [r for r in deadlines_of(rt, APP) if r.deadline_rule_id == "DL-41"]
    assert len(rows) == 3
    assert next(r for r in rows if r.deadline_id == row.deadline_id).status == "met"
    assert any(r.status == "open" for r in rows)
    assert any(block.code == "DL-41_NOT_MET" for block in check(rt, "G-05", APP).blockers)
