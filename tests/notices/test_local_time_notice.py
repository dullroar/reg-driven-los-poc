"""New notice content uses the institution date of a decision instant."""

from datetime import UTC, datetime

import pytest

from los.notices.content import committee_notice_data
from los.workflow.events import Event


@pytest.mark.spec("N-09")
def test_committee_notice_uses_local_date_at_utc_midnight(rt):
    instant = datetime(2027, 1, 1, 0, 30, tzinfo=UTC)
    event = Event(1, "A", "committee_decision_made", instant, instant, "u", {"upheld": False}, ())
    assert committee_notice_data(rt, event)["decided_on"] == "2026-12-31"
