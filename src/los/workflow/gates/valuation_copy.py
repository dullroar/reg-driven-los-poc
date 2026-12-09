"""Assess Regulation B valuation copy evidence for a proposed closing date."""

from datetime import date

from los.calendars import WAITING, reg_b_business_days
from los.deadlines.engine import event_day, parse_day
from los.runtime import Runtime
from los.workflow.events import events_of


def valuation_copy_status(rt: Runtime, application_id: str, closing: date) -> tuple[bool, str]:
    """Return whether each current valuation copy meets its timing duty, and the reason if not."""
    rows = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY id", (application_id,)
    ).fetchall()
    applicants = []
    primary = []
    lead = []
    for row in rows:
        role = rt.store.get("application_party", row["id"], "role")
        if role and role.value in ("applicant", "co_applicant", "borrower", "co_borrower"):
            applicants.append(row["party_id"])
            if role.value in ("applicant", "borrower"):
                lead.append(row["party_id"])
            liability = rt.store.get("application_party", row["id"], "liability")
            if liability and liability.value == "primary":
                primary.append(row["party_id"])
    designated = rt.store.get("application", application_id, "notice_recipient_party_id")
    if len(set(primary)) == 1:
        eligible = set(primary)
    elif len(set(lead)) == 1:
        eligible = set(lead)
    else:
        eligible = {str(designated.value)} if designated else set(primary or applicants)
    eligible &= set(applicants)
    versions = [e for e in events_of(rt, application_id, "EV-08") if event_day(e) <= closing]
    if not versions:
        return False, "No completed valuation is on file for the proposed closing date."
    copies = events_of(rt, application_id, "appraisal_copy_delivered")
    waivers = events_of(rt, application_id, "appraisal_copy_waiver")
    grouped = {}
    for version in versions:
        grouped.setdefault(version.payload.get("valuation_id"), []).append(version)

    def receipt(copy):
        sent = event_day(copy)
        payload = copy.payload
        actual = parse_day(payload.get("received_at")) if str(payload.get("receipt_evidence") or "").strip() else None
        if actual is not None and actual < sent:
            actual = None
        if payload.get("method") == "us_mail":
            presumed = reg_b_business_days(sent, 3, WAITING, rt.calendars)
            return min(actual, presumed) if actual else presumed
        if payload.get("method") == "in_person":
            return actual or sent
        return actual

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

    def timely(day):
        return reg_b_business_days(day, 3, WAITING, rt.calendars) <= closing

    for all_versions in grouped.values():
        current = max(all_versions, key=lambda e: (e.occurred_at, e.event_id))
        satisfied = False
        for party in eligible:
            for copy in copies:
                if not matches(copy, current, all_versions, party):
                    continue
                received = receipt(copy)
                if received is None or received > closing:
                    continue
                if timely(received):
                    satisfied = True
                    break
                for waiver in waivers:
                    p = waiver.payload
                    if not (
                        p.get("applicant_party_id") == party
                        and p.get("affirmative") is True
                        and p.get("form") in ("oral", "written")
                        and str(p.get("evidence") or "").strip()
                        and event_day(waiver) <= closing
                        and p.get("version_event_id") in (None, current.event_id)
                    ):
                        continue
                    if timely(event_day(waiver)):
                        satisfied = True
                        break
                    prior_id = copy.payload.get("prior_version_event_id")
                    prior = next((v for v in all_versions if v.event_id == prior_id), None)
                    if (
                        prior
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
                        satisfied = True
                        break
                if satisfied:
                    break
            if satisfied:
                break
        if not satisfied:
            return (
                False,
                "Provide the current valuation to an eligible applicant with receipt evidence and the required lead "
                "time, or a valid documented waiver.",
            )
    return True, "Valuation copy timing is satisfied."
