"""Prior evidence after a reversal needs proof of the new occurrence."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from los.deadlines import reversal_evidence
from los.deadlines.ended_duties import Lifecycle
from los.workflow.events import Event

NOW = datetime(2027, 3, 1, tzinfo=UTC)


def event(event_id, kind, *, app="A", when=NOW, payload=None):
    return Event(event_id, app, kind, when, when, "u", payload or {}, ())


@pytest.mark.spec("DL-26", "DL-27", "DL-28", "DL-29")
@pytest.mark.parametrize("rule", ["DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34"])
def test_reversed_prior_plain_act_needs_scoped_proof(monkeypatch, rule):
    denial = event(2, "EV-10", payload={"decision": "deny"})
    reversal = event(3, "committee_decision_made", payload={"upheld": False})
    old = event(1, "flood_determination_completed", when=NOW - timedelta(days=1), payload={"note": "on file"})
    monkeypatch.setattr(reversal_evidence, "lifecycle", lambda *args: Lifecycle(reversals=((reversal, denial),)))
    answer = reversal_evidence.prior_reuse(None, "A", rule, old, reversal_event=reversal, subject_id="R")
    assert not answer.allowed
    assert "review" in answer.reason.lower()


@pytest.mark.spec("DL-26", "DL-27")
def test_reversed_unrelated_stale_or_fresh_acts_do_not_prove_prior_reuse(monkeypatch):
    denial = event(2, "EV-10", payload={"decision": "deny"})
    reversal = event(3, "committee_decision_made", payload={"upheld": False})
    monkeypatch.setattr(reversal_evidence, "lifecycle", lambda *args: Lifecycle(reversals=((reversal, denial),)))
    other = event(1, "flood_determination_completed", app="OTHER", when=NOW - timedelta(days=1))
    assert not reversal_evidence.prior_reuse(None, "A", "DL-26", other, reversal_event=reversal, subject_id="R").allowed
    stale = replace(other, application_id="A", occurred_at=NOW - timedelta(days=365 * 8))
    assert not reversal_evidence.prior_reuse(None, "A", "DL-26", stale, reversal_event=reversal, subject_id="R").allowed
    fresh = event(4, "notice_received:N-06", when=NOW + timedelta(days=1))
    result = reversal_evidence.prior_reuse(None, "A", "DL-27", fresh, reversal_event=reversal, subject_id="R")
    assert not result.allowed and "normal evidence path" in result.reason


@pytest.mark.spec("DL-26")
def test_reversed_unverified_committee_event_is_not_a_reversal(monkeypatch):
    monkeypatch.setattr(reversal_evidence, "lifecycle", lambda *args: Lifecycle())
    prior = event(1, "flood_determination_completed", when=NOW - timedelta(days=1))
    reversal = event(2, "committee_decision_made", payload={"upheld": False})
    result = reversal_evidence.prior_reuse(None, "A", "DL-26", prior, reversal_event=reversal, subject_id="R")
    assert not result.allowed and "not a recorded reversal" in result.reason
