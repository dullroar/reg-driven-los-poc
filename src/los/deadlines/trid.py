"""The TILA-RESPA deadlines that a day count in a table row cannot say (DL-04, DL-06, DL-07b).

Receipt: an event payload can carry `received_at` (a date or a date-time) and `receipt_basis` (`actual` or
`presumed`). With no `received_at`, a presumed receipt is 3 BD-P after delivery or mailing (CAL-2); the
delivery or mailing time is the `occurred_at` of the event.
"""

from __future__ import annotations

from datetime import date

from los.calendars import BD_G, BD_P, CD, add_days
from los.deadlines.engine import (
    TRID_CLOCK_REVIEW,
    Computed,
    DeadlineRule,
    checked_presumed_receipt,
    checked_trid_clock,
    deadline,
    event_day,
    event_order,
    parse_day,
)
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, events_of, first_event, register_event_type

REVISED_LE_RECEIVED = "revised_le_received"
CORRECTED_CD_RECEIVED = "corrected_cd_received"
POST_CONSUMMATION_INFO = "post_consummation_event_info"
CONSUMMATION = "EV-16"
CD_SENT = "notice_sent:N-08-CD"
REVISED_ESTIMATE_DAYS = 3
REVISED_ESTIMATE_WAIT = 4
CORRECTED_CD_WAIT = 3
POST_CONSUMMATION_WINDOW = 30
POST_CONSUMMATION_DAYS = 30

register_event_type(REVISED_LE_RECEIVED, "Revised Loan Estimate delivered or mailed to the consumer")
register_event_type(CORRECTED_CD_RECEIVED, "Corrected Closing Disclosure received by the consumer")
register_event_type(POST_CONSUMMATION_INFO, "Information about a post-consummation event that changes an amount paid")
register_event_type(CD_SENT, "Closing Disclosure delivered or mailed to the consumer")


def receipt_day(rt: Runtime, event: Event, *, presumed_by_default: bool) -> date | None:
    """The day the consumer received a disclosure: the actual day, else the presumed day, else the event day."""
    actual = parse_day(event.payload.get("received_at"))
    if actual is not None:
        return actual
    sent = event_day(event)
    basis = event.payload.get("receipt_basis")
    if basis == "presumed" or (basis is None and presumed_by_default):
        return checked_presumed_receipt(rt, sent)
    return sent


@deadline("DL-04")
@implements("DL-04")
def revised_estimate_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """The revised Loan Estimate follows the sourced changed-circumstance clock."""
    days = checked_trid_clock(rt, "DL-04", event_day(trigger), REVISED_ESTIMATE_DAYS)
    if days is None:
        return Computed(None, TRID_CLOCK_REVIEW)
    due = add_days(event_day(trigger), days, BD_G, rt.calendars)
    sent = first_event(rt, application_id, CD_SENT)
    return Computed(due, "revised Loan Estimate due", cutoff=event_day(sent) if sent else None)


@deadline("DL-04 receipt")
@implements("DL-04")
def revised_estimate_receipt(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """Consummation is not before the 4th BD-P after the consumer receives the revised estimate.

    No date exists until the event `revised_le_received` is on file.
    """
    cd_sent = first_event(rt, application_id, CD_SENT)
    later = [
        e
        for e in events_of(rt, application_id, REVISED_LE_RECEIVED)
        if event_order(e) > event_order(trigger) and (cd_sent is None or event_day(e) < event_day(cd_sent))
    ]
    if not later:
        return None
    dates = [receipt_day(rt, event, presumed_by_default=True) for event in later]
    if any(day is None for day in dates):
        return Computed(None, TRID_CLOCK_REVIEW)
    received = max(dates)
    days = checked_trid_clock(rt, "DL-04 receipt", received, REVISED_ESTIMATE_WAIT)
    if days is None:
        return Computed(None, TRID_CLOCK_REVIEW)
    return Computed(add_days(received, days, BD_P, rt.calendars), "DL-04 receipt")


@deadline("DL-06")
@implements("DL-06", "070")
def corrected_disclosure_wait(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """A qualifying corrected Closing Disclosure uses its own receipt clock."""
    received = receipt_day(rt, trigger, presumed_by_default=False)
    if received is None:
        return Computed(None, TRID_CLOCK_REVIEW)
    days = checked_trid_clock(rt, "DL-06", received, CORRECTED_CD_WAIT)
    if days is None:
        return Computed(None, TRID_CLOCK_REVIEW)
    return Computed(add_days(received, days, BD_P, rt.calendars), "new waiting period")


@deadline("DL-07b")
@implements("DL-07b", "078")
def post_consummation_correction(
    rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event
) -> Computed | None:
    """30 CD after receipt of information about a settlement event in the 30 CD window."""
    close_id = trigger.payload.get("consummation_event_id")
    if close_id is None:
        consummation = first_event(rt, application_id, CONSUMMATION)  # legacy informational row
    else:
        consummation = next((e for e in events_of(rt, application_id, CONSUMMATION) if e.event_id == close_id), None)
    if consummation is None:
        return None
    learned = receipt_day(rt, trigger, presumed_by_default=False)
    if learned is None:
        return Computed(None, TRID_CLOCK_REVIEW)
    closed = event_day(consummation)
    settlement = parse_day(trigger.payload.get("settlement_event_on"))
    if learned < closed or (
        settlement is not None
        and not closed <= settlement <= min(learned, add_days(closed, POST_CONSUMMATION_WINDOW, CD, rt.calendars))
    ):
        return None
    # f03-review-deadlines-settlement-event: without the event date, keep the duty open.
    days = checked_trid_clock(rt, "DL-07b", learned, POST_CONSUMMATION_DAYS)
    if days is None:
        return Computed(None, TRID_CLOCK_REVIEW)
    return Computed(add_days(learned, days, CD, rt.calendars), "corrected disclosure due")
