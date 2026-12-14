# Run me when: comparing a scoped LOS decision and actual receipt with standalone D01 prompt evidence.
"""Recorded synthetic counteroffer acts for one recipient; no legal compliance decision.

The standalone evaluator is not the 1.1 joined wire. Completion is an LOS
operational act, not a finding of legal completeness. Dispatch and receipt are
separate, and this witness does not claim all recipients received the notice.
"""

import contextlib
import json
import os
import subprocess
import sys
import tempfile
from copy import deepcopy
from datetime import UTC
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from flows import record_atr_review, set_clock  # noqa: E402
from harness import APPR1, OFFICER, UW2  # noqa: E402
from verify_rdd_join import _http, _initialize, _reviewer_identity, open_session  # noqa: E402
from verify_rdd_march import _book, _stage_synthetic_apor  # noqa: E402

from los.deadlines.fca_notice_evidence import latest_actual_receipt, written_notice_sends  # noqa: E402
from los.deadlines.notice_clocks import combined_counteroffer_notice  # noqa: E402
from los.review.ecoa import _combined_contents  # noqa: E402
from los.review.snapshot import _ref  # noqa: E402
from los.workflow.events import events_of  # noqa: E402

KEY = b"synthetic-d01-private-ref-key-only"


class Captured(Exception):
    pass


def _utc(value):
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def evidence(rt, app, request, decision_id, recipient, *, with_receipt):
    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (app,)).fetchall()
    completed = [e for e in events_of(rt, app, "EV-04")]
    decisions = [e for e in events_of(rt, app, "EV-10") if e.payload.get("decision_id") == decision_id]
    triggers = [e for e in events_of(rt, app, "counteroffer_notified") if e.payload.get("decision_id") == decision_id]
    if (
        len(requests) != 1
        or requests[0]["id"] != request
        or len(completed) != 1
        or len(decisions) != 1
        or len(triggers) != 1
    ):
        raise ValueError("scope is not a single completed request and decision")
    complete, decision, trigger = completed[0], decisions[0], triggers[0]
    if decision.payload.get("affected_request_ids") != [request] or recipient not in decision.payload.get(
        "primary_applicant_ids", []
    ):
        raise ValueError("decision or recipient scope changed")
    done = rt.store.get("application", app, "completed_at")
    if not done or done.value != complete.occurred_at:
        raise ValueError("completion fact and event disagree")
    combined = combined_counteroffer_notice(rt, app, trigger)
    if not combined or not _combined_contents(rt, app, decision_id, trigger, combined):
        raise ValueError("the combined notice content and decision scope are not established")
    send = written_notice_sends(rt, app, decision_id).get(recipient)
    if not send:
        raise ValueError("the selected recipient lacks the decision-scoped written send")
    comms = [
        rt.conn.execute("SELECT * FROM communication WHERE communication_id=?", (ident,)).fetchone()
        for ident in send.payload["communication_ids"]
    ]
    comms = [row for row in comms if row and row["recipient_party_id"] == recipient]
    if len(comms) != 1:
        raise ValueError("the recipient notice is ambiguous")
    notice = comms[0]
    at_completion = rt.conn.execute(
        "SELECT fact_id FROM fact WHERE entity='credit_request' AND entity_id=? AND collected_at<=? "
        "AND (superseded_at IS NULL OR superseded_at>?) ORDER BY fact_id",
        (request, complete.occurred_at.isoformat(), complete.occurred_at.isoformat()),
    ).fetchall()
    at_dispatch = rt.conn.execute(
        "SELECT fact_id FROM fact WHERE entity='credit_request' AND entity_id=? AND collected_at<=? "
        "AND (superseded_at IS NULL OR superseded_at>?) ORDER BY fact_id",
        (request, send.occurred_at.isoformat(), send.occurred_at.isoformat()),
    ).fetchall()
    if not at_completion or [r[0] for r in at_completion] != [r[0] for r in at_dispatch]:
        raise ValueError("request facts changed between completion and dispatch")
    ref = lambda kind, val: _ref(KEY, kind, str(val))  # noqa: E731
    request_ref = ref("request", request)
    request_version = ref("request-version", ":".join(str(r[0]) for r in at_completion))
    decision_ref = ref("decision", decision_id)
    decision_version = ref("decision-version", decision.event_id)
    applicant = ref("recipient", recipient)
    notice_ref = ref("notice", notice["communication_id"])
    notice_version = ref("notice-version", notice["content_sha256"])
    result = {
        "request_ref": request_ref,
        "request_version": request_version,
        "applicant_ref": applicant,
        "review_at": _utc(rt.clock.now()),
        "completion": {
            "request_ref": request_ref,
            "request_version": request_version,
            "source_ref": ref("completion", complete.event_id),
            "source_version": ref("completion-version", done.fact_id),
            "at": _utc(complete.occurred_at),
            "complete": True,
        },
        "decision": {
            "request_ref": request_ref,
            "request_version": request_version,
            "decision_ref": decision_ref,
            "decision_version": decision_version,
            "source_ref": ref("decision-event", decision.event_id),
            "source_version": ref("decision-event-version", decision.event_id),
            "at": _utc(decision.occurred_at),
            "kind": "credit_decision",
        },
        "dispatch": {
            "request_ref": request_ref,
            "request_version": request_version,
            "decision_ref": decision_ref,
            "decision_version": decision_version,
            "recipient_ref": applicant,
            "notice_ref": notice_ref,
            "notice_version": notice_version,
            "source_ref": ref("dispatch-event", send.event_id),
            "source_version": ref("dispatch-event-version", send.event_id),
            "at": _utc(send.occurred_at),
            "sent": True,
            "written": True,
            "content_matches_decision": True,
        },
        "receipt": None,
        "escalation": None,
    }
    if with_receipt:
        receipt = latest_actual_receipt(rt, app, decision_id=decision_id, party_id=recipient)
        if (
            not receipt
            or receipt.payload.get("communication_id") != notice["communication_id"]
            or not str(receipt.payload.get("receipt_note") or "").strip()
        ):
            raise ValueError("the selected recipient's actual receipt is not linked to this notice")
        result["receipt"] = {
            "recipient_ref": applicant,
            "notice_ref": notice_ref,
            "notice_version": notice_version,
            "source_ref": ref("receipt-event", receipt.event_id),
            "source_version": ref("receipt-event-version", receipt.event_id),
            "at": _utc(receipt.occurred_at),
            "kind": "actual",
            "presumption_basis_ref": None,
        }
    return result, notice["communication_id"]


def main():
    pin = _reviewer_identity()
    values = {}
    with tempfile.TemporaryDirectory(prefix="los-d01-prompt-") as folder:
        root = Path(folder)
        db = root / "book.sqlite3"
        _initialize(db, root / "seed")
        _stage_synthetic_apor(db)

        def before_complete(fixture, ids, persona):
            set_clock(fixture, "2027-03-04T09:00:00-06:00")

        def action(fixture, ids, persona):
            app, request = ids["app"], ids["request"]
            terms = {**persona["terms"], "amount": "284000.00"}
            record_atr_review(fixture, app, request, ids["parties"], terms, persona["request"]["term_months"])
            set_clock(fixture, "2027-03-04T10:00:00-06:00")
            result = fixture.ok(
                fixture.api.post(
                    f"/applications/{app}/decision",
                    {
                        "decision": "counteroffer",
                        "risk_rating": 3,
                        "reasons": ["repayment_capacity"],
                        "counteroffer_terms": {request: terms},
                        "counteroffer_expires_at": "2027-03-31",
                    },
                    APPR1,
                ),
                "decide",
            )
            decision_id = result["decision_id"]
            fixture.ok(fixture.api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW2), "confirm reasons")
            set_clock(fixture, "2027-03-04T11:00:00-06:00")
            fixture.ok(fixture.api.post(f"/decisions/{decision_id}/notice", {"method": "in_person"}, OFFICER), "send")
            with open_session(db) as rt:
                values["before"], notice = evidence(rt, app, request, decision_id, ids["primary"], with_receipt=False)
            set_clock(fixture, "2027-03-04T12:00:00-06:00")
            fixture.ok(
                fixture.api.post(
                    f"/communications/{notice}/receipt",
                    {"received_on": "2027-03-04", "receipt_note": "Synthetic signed acknowledgment"},
                    OFFICER,
                ),
                "receipt",
            )
            with open_session(db) as rt:
                values["after"], _ = evidence(rt, app, request, decision_id, ids["primary"], with_receipt=True)
            raise Captured

        with _http(db) as api, contextlib.suppress(Captured):
            _book(api, before_complete=before_complete, record_credit_action=action)
    if set(values) != {"before", "after"}:
        raise ValueError("receipt variants were not captured")
    for label, section, field in (
        ("wrong_request", "completion", "request_version"),
        ("wrong_decision", "dispatch", "decision_version"),
        ("wrong_recipient", "receipt", "recipient_ref"),
        ("wrong_notice", "receipt", "notice_version"),
    ):
        values[label] = deepcopy(values["after"])
        values[label][section][field] = "ref-unrelated"
    child = """import json,sys
from compliance_mcp.ecoa.prompt_evidence import evaluate_recorded_prompt_acts
cases=json.load(sys.stdin)
print(json.dumps({k:evaluate_recorded_prompt_acts(v) for k,v in cases.items()},sort_keys=True))
"""
    run = subprocess.run(
        [os.environ["RDD_REVIEW_PYTHON"], "-c", child],
        cwd=os.environ["RDD_REVIEW_ROOT"],
        input=json.dumps(values),
        text=True,
        capture_output=True,
        check=True,
        timeout=15,
    )
    result = json.loads(run.stdout)
    for label, expected in (("before", "not_recorded"), ("after", "actual_attested")):
        got = result[label]
        if (
            not got
            or (got["decision_target"], got["outer_notice_control"], got["decision_day_dispatch"], got["receipt"])
            != ("satisfied", "satisfied", "satisfied", expected)
            or got["legal_notice_compliance"] != "not_evaluated"
        ):
            raise ValueError("standalone prompt result changed")
    if any(
        result[label] is not None for label in ("wrong_request", "wrong_decision", "wrong_recipient", "wrong_notice")
    ):
        raise ValueError("standalone prompt accepted mismatched scope or version")
    if _reviewer_identity() != pin:
        raise ValueError("reviewer changed")
    print(
        json.dumps(
            {
                "scope": "synthetic_counteroffer_one_recipient",
                "dispatch": "decision_day",
                "receipt_before": "not_recorded",
                "receipt_after": "actual_attested",
                "legal_compliance": "not_evaluated",
                "transport": "standalone_not_wire",
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
