"""Provisional pure X disclosure decisions; adapters and legal proof are not implemented."""

from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE


def local_day(value):
    return value.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() if value.tzinfo else value.date()


@dataclass(frozen=True)
class Act:
    kind: str
    application_id: str
    request_id: str
    trigger_id: int
    event_id: int
    occurred_at: datetime
    recipient_id: str
    authoritative: bool
    alternative_complies: bool = False


@dataclass(frozen=True)
class Duty:
    rule: str
    application_id: str
    request_id: str
    trigger_id: int
    trigger_at: datetime
    recipients: frozenset[str]
    coverage: str
    route: str
    office_open_days: frozenset[date]
    purchase: bool | None
    written_application: bool | None
    heloc: bool | None
    booklet_excluded: bool | None
    settlement_at: datetime | None
    all_settlement_parties_attend: bool | None
    hud_no_seller_refinance: bool | None
    hud_lender_is_agent: bool | None
    hud_meeting_held: bool | None
    hud_waiver: bool | None
    deadline_end: datetime | None


@dataclass(frozen=True)
class Assessment:
    status: str
    due: date | None = None
    evidence_id: int | None = None


def assess(duty: Duty, acts: tuple[Act, ...], now: datetime) -> Assessment:
    """Evaluate supplied, independently validated scoped facts; no persistence or authentication."""
    if duty.rule not in ("DL-36", "DL-37", "DL-38"):
        return Assessment("review")
    if duty.coverage == "exempt":
        return Assessment("not_applicable")
    if duty.coverage != "covered":
        return Assessment("review")
    if duty.route in ("partial_trid", "partial_3h"):
        return Assessment("not_applicable")
    if duty.route != "other" or duty.heloc is None:
        return Assessment("review")
    if duty.rule == "DL-38" and duty.heloc:
        return Assessment("not_applicable")
    if duty.rule == "DL-36" and not duty.heloc:
        if duty.booklet_excluded is True:
            return Assessment("not_applicable")
        if duty.booklet_excluded is not False:
            return Assessment("review")
        if duty.purchase is False or duty.written_application is False:
            return Assessment("not_applicable")
        if duty.purchase is not True or duty.written_application is not True:
            return Assessment("review")
    valid = sorted(
        (
            a
            for a in acts
            if a.application_id == duty.application_id
            and a.request_id == duty.request_id
            and a.trigger_id == duty.trigger_id
            and a.authoritative
            and (
                (duty.rule == "DL-38" and a.event_id > duty.trigger_id)
                or (a.occurred_at, a.event_id) > (duty.trigger_at, duty.trigger_id)
            )
            and a.occurred_at <= now
        ),
        key=lambda a: (a.occurred_at, a.event_id),
    )
    if duty.heloc:
        required = "heloc_brochure" if duty.rule == "DL-36" else "heloc_z_disclosures"
        for event in valid:
            if event.kind == required and event.recipient_id in duty.recipients and event.alternative_complies:
                return Assessment("met", evidence_id=event.event_id)
        return Assessment("review")
    if duty.rule == "DL-38":
        if (
            duty.settlement_at is None
            or duty.all_settlement_parties_attend is not True
            or duty.hud_no_seller_refinance is not True
            or duty.hud_lender_is_agent is not True
            or duty.hud_meeting_held is not True
            or duty.hud_waiver is not False
            or len(duty.recipients) != 1
        ):
            return Assessment("review")
        for event in valid:
            if event.kind == "delivery" and event.recipient_id in duty.recipients:
                return Assessment(
                    "met" if event.occurred_at <= duty.settlement_at else "missed",
                    duty.settlement_at.date(),
                    event.event_id,
                )
        return Assessment("missed" if now > duty.settlement_at else "open", duty.settlement_at.date())
    days = sorted(day for day in duty.office_open_days if day > local_day(duty.trigger_at))
    if len(days) < 3:
        return Assessment("review")
    due = days[2]
    end = duty.deadline_end if duty.deadline_end and local_day(duty.deadline_end) == due else None
    for event in valid:
        if event.kind in ({"denial", "withdrawal"} if duty.rule == "DL-37" else {"denial"}):
            if local_day(event.occurred_at) < due:
                return Assessment("not_applicable", due, event.event_id)
            if local_day(event.occurred_at) == due:
                if end is None:
                    return Assessment("review", due, event.event_id)
                if event.occurred_at < end:
                    return Assessment("not_applicable", due, event.event_id)
        if event.kind == "delivery" and event.recipient_id in duty.recipients:
            if local_day(event.occurred_at) == due and end is None:
                return Assessment("review", due, event.event_id)
            timely = local_day(event.occurred_at) < due or (
                local_day(event.occurred_at) == due and event.occurred_at <= end
            )
            return Assessment("met" if timely else "missed", due, event.event_id)
    return Assessment("missed" if local_day(now) > due else "open", due)
