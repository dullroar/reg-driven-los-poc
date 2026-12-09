"""Create a linked decision, written notice and actual receipt for review tests."""

from datetime import timedelta

from los.notices.send import record_receipt, send_notice
from los.workflow.events import record_event


def notice_received(rt, application_id, party_id, received_at, *, by="u1"):
    decision_id = f"{application_id}-review-decision"
    sent_at = received_at - timedelta(days=1)
    rt.conn.execute(
        "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        (decision_id, application_id, sent_at.isoformat(), by),
    )
    rt.store.set("credit_decision", decision_id, "decision", "deny", source="seed", collected_by=by)
    record_event(
        rt,
        application_id,
        "EV-10",
        by=by,
        occurred_at=sent_at,
        payload={"decision_id": decision_id, "decision": "deny"},
    )
    data = {
        "creditor_name": "Example lender",
        "creditor_address": "Example address",
        "action_statement": "Denied",
        "reasons": [],
        "ecoa_agency_name_address": "FCA",
        "review_request_days": 30,
        "consumer_report": None,
    }
    (communication_id,) = send_notice(
        rt,
        application_id,
        "N-01",
        recipient_party_ids=[party_id],
        method="us_mail",
        by=by,
        data=data,
        sent_at=sent_at,
        event_details={"decision_id": decision_id, "decision": "deny"},
    )
    record_receipt(rt, communication_id, received_at, "actual", by=by)
    return decision_id, communication_id
