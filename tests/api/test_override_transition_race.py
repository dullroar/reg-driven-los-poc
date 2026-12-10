"""Race two independent HTTP requests through the real override transaction."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event

import pytest

from los.db.connection import connect
from los.rules import determinations

APPLICATION = "/applications/s01-app-1"
OFFICER = "u-officer"


@pytest.mark.operation("determinations.approve_override", "determinations.refuse_override")
@pytest.mark.spec("F-3", "IC-2")
@pytest.mark.parametrize("first", ["approve", "refuse"])
def test_override_approval_and_refusal_compete_for_one_decision(api, user_with, monkeypatch, first):
    ran = api.post(f"{APPLICATION}/determinations/run", {}, OFFICER)
    assert ran.status_code == 200, ran.text
    listed = api.get(f"{APPLICATION}/determinations", OFFICER).json()["items"]
    original = next(item for item in listed if item["rule_id"] == "AR-01")
    determination_url = f"/determinations/{original['determination_id']}"
    proposed = "business_commercial" if original["outcome"] == "consumer" else "consumer"
    asked = api.post(f"{determination_url}/override", {"outcome": proposed, "reason": "Review the file."}, OFFICER)
    assert asked.status_code == 200, asked.text
    override_url = f"/overrides/{asked.json()['override_id']}"

    reference = f"AR-01:{original['subject_id']}"
    with closing(connect(api.db)) as conn:
        conn.execute(
            "INSERT INTO task (application_id, kind, title, spec_id, ref, status, created_at)"
            " VALUES ('s01-app-1', 'resolve_determination', 'Resolve the rule.', 'DT-1', ?, 'open',"
            " '2027-01-04T09:00:00-07:00')",
            (reference,),
        )

    second = "refuse" if first == "approve" else "approve"
    first_wrote, second_started, release_first = Event(), Event(), Event()
    first_write = getattr(determinations, f"{first}_override")
    second_write = getattr(determinations, f"{second}_override")
    connections = []

    def pause_after_the_first_write(*args, **kwargs):
        result = first_write(*args, **kwargs)
        assert args[0].in_transaction  # Hold the winning database write uncommitted until the other request arrives.
        connections.append(args[0])
        first_wrote.set()
        assert release_first.wait(5)
        return result

    def enter_the_other_transition(*args, **kwargs):
        assert args[0] is not connections[0]
        second_started.set()
        return second_write(*args, **kwargs)

    monkeypatch.setattr(determinations, f"{first}_override", pause_after_the_first_write)
    monkeypatch.setattr(determinations, f"{second}_override", enter_the_other_transition)
    body = {"approve": {"authority": "Credit policy"}, "refuse": {"reason": "The original reading stands."}}
    reviewer = {"approve": user_with("approver"), "refuse": user_with("compliance")}
    with ThreadPoolExecutor(max_workers=2) as pool:
        winner = pool.submit(api.post, f"{override_url}/{first}", body[first], reviewer[first])
        try:
            assert first_wrote.wait(5)
            loser = pool.submit(api.post, f"{override_url}/{second}", body[second], reviewer[second])
            assert second_started.wait(5)
        finally:
            release_first.set()
        won, lost = winner.result(timeout=5), loser.result(timeout=5)

    assert won.status_code == 200, won.text
    assert lost.status_code == 403, lost.text
    assert lost.json()["error"]["code"] == "control"
    detail = api.get(determination_url, user_with("examiner")).json()
    (decision,) = detail["overrides"]
    assert detail["outcome"] == original["outcome"]
    assert (decision["outcome"], decision["requested_by"], decision["reason"]) == (
        proposed,
        OFFICER,
        "Review the file.",
    )
    tasks = api.get(f"{APPLICATION}/tasks", OFFICER, status="all").json()["items"]
    (task,) = [item for item in tasks if item["ref"] == reference]
    if first == "approve":
        assert (decision["status"], decision["approved_by"], decision["refused_by"], task["status"]) == (
            "approved",
            reviewer[first],
            None,
            "done",
        )
        assert detail["effective_outcome"] == proposed
    else:
        assert (decision["status"], decision["refused_by"], decision["approved_by"], task["status"]) == (
            "refused",
            reviewer[first],
            None,
            "open",
        )
        assert decision["refusal_reason"] == body[first]["reason"]
        assert detail["effective_outcome"] == original["outcome"]
