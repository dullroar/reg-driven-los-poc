"""A14 scratch: existing DL-30 recurrence isolation and idempotence."""

from decimal import Decimal

from los.deadlines.engine import sync
from los.deadlines.score_duties import active_duties, registered_duties
from los.workflow.events import record_event
from tests.deadlines.test_score_duty_regression import _setup


def ids(rt):
    return {(d.request_id, d.party_id): d.trigger.event_id for d in active_duties(rt, "A")}


def test_recur_score_each_evaluation_is_stable_and_request_change_is_scoped(rt):
    _setup(rt, requests=("R1", "R2"))
    before = ids(rt)
    count = len(registered_duties(rt, "A"))
    for _ in range(10):
        record_event(rt, "A", "determinations_changed", by="u")
        sync(rt, "A")
    assert ids(rt) == before and len(registered_duties(rt, "A")) == count
    rt.store.set("credit_request", "R1", "requested_amount", Decimal("100000.00"), source="seed", collected_by="u")
    record_event(rt, "A", "determinations_changed", by="u")
    after = ids(rt)
    assert {key for key in before if before[key] != after[key]} == {("R1", "P1"), ("R1", "P2")}
    for _ in range(10):
        sync(rt, "A")
    assert ids(rt) == after


def test_recur_consumer_score_change_preserves_other_consumer_duties(rt):
    _setup(rt, requests=("R1", "R2"))
    before = ids(rt)
    rt.store.set("credit_score", "SCORE-P1", "score", 710, source="seed", collected_by="u", change_reason="new score")
    record_event(rt, "A", "determinations_changed", by="u")
    after = ids(rt)
    assert {key for key in before if before[key] != after[key]} == {("R1", "P1"), ("R2", "P1")}
    assert before[("R1", "P2")] == after[("R1", "P2")]
    assert before[("R2", "P2")] == after[("R2", "P2")]
