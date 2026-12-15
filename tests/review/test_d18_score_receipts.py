"""Project only a scoped positive receipt for the consumer who actually received it."""

from los.deadlines.score_duties import active_duties
from los.notices.send import record_receipt, send_notice
from los.review.fcra import recipient_evidence
from los.services.score_notice_basis import record_basis, resolve
from los.workflow.events import record_event
from tests.deadlines.test_score_duty_regression import _deliver, _setup


def test_two_consumers_have_independent_scoped_receipts_without_score_details(rt):
    _setup(rt)
    # The report-only basis is explicit; possession of a score does not mean it was used.
    record_basis(rt, "A", "R", "P2", {"route": "n12", "report_id": "REPORT-P2", "score_used": False}, by="u")
    assert resolve(rt, "A", "R", "P1").route == "n12_score"
    assert resolve(rt, "A", "R", "P2").route == "n12_no_score"
    record_event(rt, "A", "determinations_changed", by="u")
    record_event(
        rt, "A", "EV-10", by="u", payload={"decision_id": "D1", "decision": "approve", "approved_request_ids": ["R"]}
    )
    send_notice(
        rt,
        "A",
        "N-01",
        recipient_party_ids=["P1", "P2"],
        method="us_mail",
        by="u",
        data={
            "creditor_name": "Example lender",
            "creditor_address": "1 Main St",
            "action_statement": "Approved.",
            "reasons": [],
            "ecoa_agency_name_address": "Agency",
            "review_request_days": 30,
            "consumer_report": None,
        },
        event_details={"decision_id": "D1", "decision": "approve"},
    )
    duties = {d.party_id: d for d in active_duties(rt, "A") if d.request_id == "R"}
    assert set(duties) == {"P1", "P2"}
    sent = _deliver(rt, duties["P1"])
    before = recipient_evidence(rt, "A", "R", "ref-request", rt.clock.now(), b"synthetic-secret")
    assert len(before[0]) == 2 and all("notice_received" not in c for c in before[0])
    record_receipt(rt, sent[0], rt.clock.now(), "actual", by="u", note="Synthetic actual receipt")
    cases, evidence = recipient_evidence(rt, "A", "R", "ref-request", rt.clock.now(), b"synthetic-secret")
    assert len(cases) == 2 and sum(c.get("notice_received") is True for c in cases) == 1
    assert all("notice_received" not in c or c["notice_received"] is True for c in cases)
    assert all(c["id"].startswith("ref-") for c in cases)
    assert sum(e["field"].endswith("/notice_received") for e in evidence) == 1
    assert all(e["request_ref"] == "ref-request" for e in evidence)
    assert all(item not in repr((cases, evidence)) for item in ("REPORT-P1", "SCORE-P1", "Person P1", "700"))

    second = _deliver(rt, duties["P2"])
    record_receipt(rt, second[0], rt.clock.now(), "presumed", by="u")
    cases, evidence = recipient_evidence(rt, "A", "R", "ref-request", rt.clock.now(), b"synthetic-secret")
    assert sum(c.get("notice_received") is True for c in cases) == 1
    assert sum("notice_received" not in c for c in cases) == 1

    # Validate the actual positive receipt and omitted sibling through the sealed request wire.
    from pathlib import Path

    from los.review import contract
    from los.review.fcra import action_case
    from tests.review.test_fcra_mapping import NOW, sample

    vector = contract.loads((Path(__file__).resolve().parents[2] / "suite_data/vectors/exchange-1.1.json").read_bytes())
    request = vector["examiner"]["request"]
    lock, documents, _ = contract._wire()
    request["bundle_digest"], request["config_digest"] = lock["bundle_id"], lock["config_sha256"]
    request["as_of"] = NOW.isoformat()
    ecoa, eligibility, trid = sample()
    slot, mapped_evidence = action_case(ecoa, eligibility, trid, request["request_ref"], NOW, b"synthetic-secret")
    slot["case"]["consumers"] = cases
    for item in mapped_evidence + evidence:
        item["request_ref"] = request["request_ref"]
        if item["field"] == "/decision_date":
            item["event"] = "decision"
        if item["field"] == "/consummation_date":
            item["event"] = "consummation"
    request["cases"][contract.DOMAINS.index("fcra")] = slot
    request["evidence"] = [e for e in request["evidence"] if e["domain"] != "fcra"] + mapped_evidence + evidence
    request["input_digest"] = contract.input_digest(request)
    contract._request(
        request,
        lock,
        documents["contracts/request-1.1.schema.json"],
        documents["contracts/ybs-evidence-1.1.schema.json"],
        documents["contracts/native/ybs.json"],
    )
    import os
    import subprocess

    reviewer = os.environ.get("RDD_D18_REVIEWER")
    python = os.environ.get("RDD_D18_REVIEWER_PYTHON")
    revision = os.environ.get("RDD_D18_REVIEWER_REVISION")
    if reviewer and python and revision:
        assert subprocess.check_output(["git", "-C", reviewer, "rev-parse", "HEAD"], text=True).strip() == revision
        assert not subprocess.check_output(["git", "-C", reviewer, "status", "--porcelain"], text=True).strip()
        assert (Path(reviewer) / "suite.lock.json").read_bytes() == (
            Path(__file__).resolve().parents[2] / "suite.lock.json"
        ).read_bytes()
        child = """import json,sys
from compliance_common import review,review_wire
raw=sys.stdin.buffer.read()
review_wire.validate_request(review_wire.loads(raw))
result=review.dispatch(raw,march_fixture=True)
fcra=next(x for x in result['domains'] if x['domain']=='fcra')
print(json.dumps({'state':fcra['state'],'reason':fcra.get('reason')}))
"""
        output = subprocess.run(
            [python, "-c", child],
            cwd=reviewer,
            input=contract.canonical(request),
            capture_output=True,
            check=True,
            timeout=30,
        )
        answer = contract.loads(output.stdout)
        assert answer == {"state": "unavailable", "reason": "native_evaluation_failed"}


def test_request_ambiguity_withholds_the_entire_recipient_roster(rt):
    _setup(rt, requests=("R1", "R2"))
    assert recipient_evidence(rt, "A", "R1", "ref-request", rt.clock.now(), b"synthetic-secret") is None
    assert recipient_evidence(rt, "A", "other", "ref-request", rt.clock.now(), b"synthetic-secret") is None
