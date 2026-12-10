"""AT-29: preserve a supplied missed historical flood condition across lifecycle changes."""

from datetime import timedelta

import pytest

from los.deadlines.conditions import condition_state
from tests.deadlines.test_a03_denied_rows_matrix import APP, act, case, rows  # noqa: F401


@pytest.mark.spec("AT-29", "DL-28")
def test_at29_dl28_missed_before_denial_is_preserved_and_reversal_gets_new_occurrence(case):  # noqa: F811
    (original,) = rows(case, "DL-28")
    original_id, due = original.deadline_id, original.due_at
    assert due is None and original.status == "open"
    # This oracle starts with an already missed historical row. The current DL-28
    # condition has no dated due_at, so a clock advance cannot create that history.
    # Seed the stated historical condition directly; do not claim this proves how it was missed.
    case.conn.execute("UPDATE deadline SET status = 'missed' WHERE deadline_id = ?", (original_id,))
    (missed,) = rows(case, "DL-28")
    assert (missed.deadline_id, missed.due_at, missed.status) == (original_id, due, "missed")
    case.clock.set(case.clock.now() + timedelta(days=40))
    act(case, "EV-10", decision="deny")
    assert condition_state(case, APP, "DL-28") == "not_applicable"
    history = next(row for row in rows(case, "DL-28") if row.deadline_id == original_id)
    assert (history.status, history.due_at, history.satisfied_by_event_id) == ("missed", due, None)
    act(case, "committee_decision_made", upheld=False)
    after = rows(case, "DL-28")
    history = next(row for row in after if row.deadline_id == original_id)
    assert (history.status, history.due_at, history.satisfied_by_event_id) == ("missed", due, None)
    fresh = [row for row in after if row.deadline_id != original_id]
    assert len(fresh) == 1 and fresh[0].status == "open"
    assert fresh[0].trigger_event_id != original.trigger_event_id
    assert fresh[0].due_at is None  # condition has no invented statutory calendar date
