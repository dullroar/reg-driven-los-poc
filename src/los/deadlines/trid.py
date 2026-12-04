"""The TILA-RESPA deadlines that a day count in a table row cannot say (DL-04, DL-06, DL-07b).

Receipt: an event payload can carry `received_at` (a date or a date-time) and `receipt_basis` (`actual` or
`presumed`). With no `received_at`, a presumed receipt is 3 BD-P after delivery or mailing (CAL-2); the
delivery or mailing time is the `occurred_at` of the event.
"""

from __future__ import annotations

from datetime import date

from los.calendars import BD_G, BD_P, CD, add_days, presumed_receipt
from los.deadlines.engine import Computed, DeadlineRule, deadline, event_day, parse_day
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, events_of, first_event, register_event_type

REVISED_LE_RECEIVED = "revised_le_received"
CORRECTED_CD_RECEIVED = "corrected_cd_received"
POST_CONSUMMATION_INFO = "post_consummation_event_info"
CONSUMMATION = "EV-16"
REVISED_ESTIMATE_DAYS = 3
REVISED_ESTIMATE_WAIT = 4
CORRECTED_CD_WAIT = 3
POST_CONSUMMATION_WINDOW = 30
POST_CONSUMMATION_DAYS = 30

register_event_type(REVISED_LE_RECEIVED, "Revised Loan Estimate delivered or mailed to the consumer")
register_event_type(CORRECTED_CD_RECEIVED, "Corrected Closing Disclosure received by the consumer")
register_event_type(POST_CONSUMMATION_INFO, "Information about a post-consummation event that changes an amount paid")


def receipt_day(rt: Runtime, event: Event, *, presumed_by_default: bool) -> date:
    """The day the consumer received a disclosure: the actual day, else the presumed day, else the event day."""
    actual = parse_day(event.payload.get("received_at"))
    if actual is not None:
        return actual
    sent = event_day(event)
    basis = event.payload.get("receipt_basis")
    if basis == "presumed" or (basis is None and presumed_by_default):
        return presumed_receipt(sent, rt.calendars)
    return sent


@deadline("DL-04")
@implements("DL-04")
def revised_estimate_due(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed:
    """The revised Loan Estimate is due 3 BD-G after the information of a changed circumstance (EV-07)."""
    due = add_days(event_day(trigger), REVISED_ESTIMATE_DAYS, BD_G, rt.calendars)
    return Computed(due, "revised Loan Estimate due")


@deadline("DL-04 receipt")
@implements("DL-04")
def revised_estimate_receipt(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed | None:
    """Consummation is not before the 4th BD-P after the consumer receives the revised estimate.

    No date exists until the event `revised_le_received` is on file.
    """
    later = [e for e in events_of(rt, application_id, REVISED_LE_RECEIVED) if e.event_id > trigger.event_id]
    if not later:
        return None
    received = receipt_day(rt, later[0], presumed_by_default=True)
    return Computed(add_days(received, REVISED_ESTIMATE_WAIT, BD_P, rt.calendars), "DL-04 receipt")


@deadline("DL-06")
@implements("DL-06", "070")
def corrected_disclosure_wait(rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event) -> Computed:
    """A corrected Closing Disclosure gives a new wait of 3 BD-P after its receipt."""
    received = receipt_day(rt, trigger, presumed_by_default=False)
    return Computed(add_days(received, CORRECTED_CD_WAIT, BD_P, rt.calendars), "new waiting period")


@deadline("DL-07b")
@implements("DL-07b", "078")
def post_consummation_correction(
    rt: Runtime, application_id: str, rule: DeadlineRule, trigger: Event
) -> Computed | None:
    """30 CD after the information, when it arrives within 30 CD after consummation (EV-16)."""
    consummation = first_event(rt, application_id, CONSUMMATION)
    if consummation is None:
        return None
    learned = receipt_day(rt, trigger, presumed_by_default=False)
    if learned > add_days(event_day(consummation), POST_CONSUMMATION_WINDOW, CD, rt.calendars):
        return None
    return Computed(add_days(learned, POST_CONSUMMATION_DAYS, CD, rt.calendars), "corrected disclosure due")
