"""Assess Regulation B valuation copy evidence for a proposed closing date."""

from datetime import date

from los.calendars import BD_G, WAITING, add_days, reg_b_business_days
from los.deadlines.engine import REG_B, checked_trid_clock, copy_receipt_day, dated_reg_b_calendar, event_day
from los.deadlines.valuation_evidence import _copy_recipients, eligible_valuation_applicants
from los.runtime import Runtime
from los.workflow.events import events_of


def valuation_copy_assessment(
    rt: Runtime, application_id: str, closing: date, *, hpml: bool = False
) -> tuple[bool, str, date | None]:
    """Return legal status, reason, and a receipt-based date when a wait alone remains."""
    eligible = (
        _copy_recipients(rt, application_id, hpml=True) if hpml else eligible_valuation_applicants(rt, application_id)
    )
    versions = [e for e in events_of(rt, application_id, "EV-08") if event_day(e) <= closing]
    if not versions:
        return False, "No completed valuation is on file for the proposed closing date.", None
    copies = events_of(rt, application_id, "appraisal_copy_delivered")
    waivers = events_of(rt, application_id, "appraisal_copy_waiver")
    grouped = {}
    for version in versions:
        grouped.setdefault(version.payload.get("valuation_id"), []).append(version)

    def receipt(copy):
        return copy_receipt_day(rt, copy, hpml=hpml)

    def matches(copy, version, all_versions, party):
        payload = copy.payload
        if payload.get("valuation_id") != version.payload.get("valuation_id"):
            return False
        version_id = payload.get("version_event_id")
        recipient = payload.get("recipient_party_id")
        return (
            (version_id == version.event_id or (version_id is None and len(all_versions) == 1))
            and (recipient == party or (recipient is None and len(eligible) == 1 and party in eligible))
            and (copy.occurred_at, copy.event_id) >= (version.occurred_at, version.event_id)
        )

    def wait_until(day):
        count = checked_trid_clock(rt, "DL-16 waiting", day, 3) if hpml else 3
        if count is None:
            return None
        calendar = BD_G if hpml else dated_reg_b_calendar(rt, day, notice=False, application_id=application_id)
        if calendar is None:
            return None
        return (
            reg_b_business_days(day, count, WAITING, rt.calendars)
            if calendar == REG_B
            else add_days(day, count, calendar, rt.calendars)
        )

    def timely(day):
        wait = wait_until(day)
        return wait is not None and wait <= closing

    pending = []

    for all_versions in grouped.values():
        current = max(all_versions, key=lambda e: (e.occurred_at, e.event_id))
        version_row = rt.conn.execute(
            "SELECT predecessor_event_id FROM valuation_version WHERE event_id = ?", (current.event_id,)
        ).fetchone()
        revised = version_row is not None and version_row[0] is not None
        satisfied = False
        dates = []
        for party in eligible:
            for copy in copies:
                if not matches(copy, current, all_versions, party):
                    continue
                received = receipt(copy)
                if received is None or event_day(copy) > closing:
                    continue
                waiting = wait_until(received)
                if waiting is None:
                    return False, "The dated valuation copy calendar needs review.", None
                dates.append(waiting)
                if timely(received):
                    satisfied = True
                    break
                if hpml:
                    continue
                for waiver in waivers:
                    p = waiver.payload
                    if not (
                        p.get("applicant_party_id") == party
                        and p.get("affirmative") is True
                        and p.get("form") in ("oral", "written")
                        and str(p.get("evidence") or "").strip()
                        and event_day(waiver) <= closing
                        and p.get("version_event_id") in ((current.event_id,) if revised else (None, current.event_id))
                    ):
                        continue
                    if timely(event_day(waiver)):
                        if received <= closing:
                            satisfied = True
                        else:
                            dates.append(received)
                        break
                    prior_id = copy.payload.get("prior_version_event_id")
                    prior = next((v for v in all_versions if v.event_id == prior_id), None)
                    if (
                        not revised
                        and prior
                        and p.get("version_event_id") == current.event_id
                        and (waiver.occurred_at, waiver.event_id) >= (current.occurred_at, current.event_id)
                        and (prior.occurred_at, prior.event_id) < (current.occurred_at, current.event_id)
                        and str(copy.payload.get("revision_description") or "").strip()
                        and copy.payload.get("no_value_calculation_method_impact") is True
                        and any(
                            matches(c, prior, all_versions, party) and (d := receipt(c)) is not None and timely(d)
                            for c in copies
                        )
                    ):
                        if received <= closing:
                            satisfied = True
                        else:
                            dates.append(received)
                        break
                if satisfied:
                    break
            if satisfied:
                break
        if not satisfied:
            if dates:
                pending.append(min(dates))
            else:
                return (
                    False,
                    "Provide the current valuation to an eligible applicant with receipt evidence and the "
                    "required lead time, or a valid documented waiver.",
                    None,
                )
    if pending:
        return False, "The valuation copy waiting period has not ended.", max(pending)
    return True, "Valuation copy timing is satisfied.", None


def valuation_copy_status(rt: Runtime, application_id: str, closing: date, *, hpml: bool = False) -> tuple[bool, str]:
    """Return whether each current copy meets its timing duty and the reason."""
    valid, reason, _ = valuation_copy_assessment(rt, application_id, closing, hpml=hpml)
    return valid, reason
