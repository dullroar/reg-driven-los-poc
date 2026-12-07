"""Acceptance test AT-05: the ECOA notice clock DL-08 and its internal warning (DL-R1).

Specification Part II section 11, AT-05:

- Given: Application complete 2027-03-01
- When: No decision recorded
- Then: DL-08 due 2027-03-31; warning raised at the configured lead

The test uses the scenario `s01-rural-home` (a consumer rural home loan, so AR-06 gives regime A). The seed
holds facts and no events, so the application has no status. The test first moves it to `received` with the
time of its seed fact `received_at`. Then it marks the application complete at the fixture clock
(2027-03-01T09:00 in the institution zone) and records no decision.

DL-R1: the warning is a class O row. It must never be shown as the legal deadline. The daily job writes the
warning rows.
"""

from datetime import date, timedelta

import pytest

from los.deadlines.engine import deadlines_of
from los.deadlines.notice_clocks import WARNING_LEAD_PARAMETER, WARNING_NOTE
from los.rules import determinations
from los.services.daily import run_daily
from los.services.intake import mark_complete
from los.workflow.events import events_of
from los.workflow.states import status_of, transition

pytestmark = pytest.mark.spec("AT-05")

APPLICATION = "s01-rural-home"
APPLICATION_ID = "s01-app-1"
OFFICER = "u-officer"
COMPLETED_ON = date(2027, 3, 1)
DL08_DUE = date(2027, 3, 31)


def _complete(rt):
    """Move the seeded application to `received`, then mark it complete. Return the EV-04 event."""
    received = rt.store.get("application", APPLICATION_ID, "received_at")
    assert received is not None
    transition(
        rt,
        APPLICATION_ID,
        "received",
        by=OFFICER,
        occurred_at=received.value,
        reason="Application received (seed scenario).",
    )
    assert rt.clock.today() == COMPLETED_ON
    return mark_complete(rt, APPLICATION_ID, by=OFFICER)


def _legal_rows(rt):
    return [d for d in deadlines_of(rt, APPLICATION_ID) if d.deadline_rule_id == "DL-08" and d.cls == "M"]


def _warning_rows(rt):
    return [d for d in deadlines_of(rt, APPLICATION_ID) if d.deadline_rule_id == "DL-08" and d.cls == "O"]


def test_dl08_is_due_2027_03_31_when_no_decision_is_recorded(seeded_rt):
    event = _complete(seeded_rt)

    assert status_of(seeded_rt, APPLICATION_ID) == "underwriting"
    assert determinations.effective_outcome(seeded_rt.conn, "AR-06", APPLICATION_ID) == "regime_a"
    # No decision recorded: no EV-10 exists.
    assert events_of(seeded_rt, APPLICATION_ID, "EV-10") == []

    rows = _legal_rows(seeded_rt)
    assert len(rows) == 1
    row = rows[0]
    assert row.trigger_event_id == event.event_id
    assert row.due_at == DL08_DUE
    assert row.status == "open"
    assert row.satisfied_by_event_id is None


def test_warning_is_raised_at_the_configured_lead_and_is_not_the_legal_deadline(seeded_rt):
    _complete(seeded_rt)
    found = seeded_rt.params.get(WARNING_LEAD_PARAMETER, COMPLETED_ON)
    assert found is not None, "the parameter of the warning lead is not configured"
    lead = int(found[0])

    run_daily(seeded_rt)

    warnings = _warning_rows(seeded_rt)
    assert len(warnings) == 1
    warning = warnings[0]
    assert warning.cls == "O"
    assert warning.due_at == DL08_DUE - timedelta(days=lead)
    assert warning.status == "open"
    assert warning.note == WARNING_NOTE

    # The legal deadline stays the class M row, with its own date. The warning is never class M.
    legal = _legal_rows(seeded_rt)
    assert len(legal) == 1
    assert legal[0].due_at == DL08_DUE
    assert legal[0].status == "open"
    assert legal[0].trigger_event_id == warning.trigger_event_id
    assert all(d.cls == "M" for d in legal)
