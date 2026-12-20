"""Scope valuation-copy evidence to the required versions and recipients."""

import json
from dataclasses import dataclass
from datetime import date

from los.errors import ControlError
from los.rules.determinations import current
from los.runtime import Runtime
from los.workflow.events import Event, events_of


def electronic_copy_evidence(rt: Runtime, application_id: str, party: str, valuation: str, version: int, when):
    """Validate E-SIGN and delivery evidence for this version and recipient at dispatch."""
    from los.notices.send import _delivery_evidence

    ids = _delivery_evidence(
        rt,
        application_id,
        party,
        "appraisal_copy",
        when,
        delivery_scope={"valuation_id": valuation, "version_event_id": version},
    )
    rows = [
        rt.conn.execute("SELECT * FROM electronic_delivery_evidence WHERE evidence_id = ?", (i,)).fetchone()
        for i in ids
    ]
    for row in rows:
        if row is None:
            raise ControlError("Electronic appraisal delivery evidence is missing.", spec_ids=("N-R3",))
        from datetime import datetime

        if datetime.fromisoformat(row["recorded_at"]) > when:
            raise ControlError("Electronic appraisal evidence must be on file before delivery.", spec_ids=("N-R3",))
        if row["kind"] == "delivery":
            data = json.loads(row["evidence"])
            if data.get("valuation_id") != valuation or data.get("version_event_id") != version:
                raise ControlError("Electronic delivery must identify this appraisal version.", spec_ids=("N-R3",))
    return ids


def eligible_valuation_applicants(rt: Runtime, application_id: str) -> set[str]:
    """Select the apparent primary applicant, or the designated recipient when needed."""
    rows = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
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
    return eligible & set(applicants)


@dataclass(frozen=True)
class CopyProof:
    completed_on: date
    copies: tuple[Event, ...]


def _covered_valuation_ids(rt: Runtime, application_id: str, *, hpml: bool) -> set[str]:
    """Find valuations attached to a request with an actual, supported copy duty."""
    rule = "AR-05" if hpml else "AR-07"
    detail = "appraisal_required" if hpml else "appraisal_copies_required"
    found: set[str] = set()
    rows = rt.conn.execute(
        "SELECT v.id AS valuation_id, r.id AS request_id FROM credit_request r"
        " JOIN collateral_link l ON l.credit_request_id = r.id"
        " JOIN valuation v ON v.collateral_id = l.collateral_id WHERE r.application_id = ?",
        (application_id,),
    )
    for row in rows:
        determination = current(rt.conn, rule, row["request_id"])
        if determination is not None and determination.details.get(detail) is True:
            if hpml:
                kind = rt.store.get("valuation", row["valuation_id"], "valuation_kind")
                if kind is not None and kind.value != "appraisal":
                    continue
            found.add(row["valuation_id"])
    return found


def _copy_recipients(rt: Runtime, application_id: str, *, hpml: bool) -> set[str]:
    if not hpml:
        return eligible_valuation_applicants(rt, application_id)
    rows = rt.conn.execute("SELECT id, party_id FROM application_party WHERE application_id = ?", (application_id,))
    applicants = set()
    for row in rows:
        role = rt.store.get("application_party", row["id"], "role")
        if role is not None and role.value in ("applicant", "co_applicant", "borrower", "co_borrower"):
            kind = rt.store.get("party", row["party_id"], "party_kind")
            if kind is not None and kind.value == "individual":
                applicants.add(row["party_id"])
    return applicants


def completion_proof(
    rt: Runtime,
    application_id: str,
    rule_id: str,
    *,
    version_id: int | None = None,
    copy_event_ids: tuple[int, ...] | None = None,
    electronic_consent: bool = False,
) -> CopyProof | None:
    """Validate and date a named copy set, or date unambiguous historical copies without an explicit set."""
    from los.deadlines.engine import copy_receipt_day, event_day, event_order

    hpml = rule_id != "DL-14b"
    typed = copy_event_ids is not None
    covered = _covered_valuation_ids(rt, application_id, hpml=hpml) if typed else None
    recipients = _copy_recipients(rt, application_id, hpml=hpml) if typed else None
    versions: dict[str, list[Event]] = {}
    for version in sorted(events_of(rt, application_id, "EV-08"), key=event_order):
        identifier = version.payload.get("valuation_id")
        if isinstance(identifier, str) and (covered is None or identifier in covered):
            versions.setdefault(identifier, []).append(version)
    required = {
        version.event_id
        for values in versions.values()
        for version in (values if hpml else values[-1:])
        if version_id is None or version.event_id == version_id
    }
    if not required:
        return None

    found: dict[int, tuple[date, Event]] = {}
    chosen = set(copy_event_ids or ()) if typed else None
    seen = set()
    for copy in sorted(events_of(rt, application_id, "appraisal_copy_delivered"), key=event_order):
        if chosen is not None and copy.event_id not in chosen:
            continue
        payload = copy.payload
        same = versions.get(payload.get("valuation_id"), [])
        identifier = payload.get("version_event_id")
        if identifier is None and not typed and len(same) == 1:
            identifier = same[0].event_id
        if type(identifier) is not int or identifier not in required:
            continue
        if not any(version.event_id == identifier and event_order(version) <= event_order(copy) for version in same):
            continue
        if recipients is not None and payload.get("recipient_party_id") not in recipients:
            continue
        if typed and payload.get("method") == "electronic" and not electronic_consent:
            continue
        delivered = copy_receipt_day(rt, copy, hpml=hpml)
        if delivered is None and not typed and not hpml and not payload.get("method"):
            delivered = event_day(copy)  # unambiguous pre-versioned Reg B delivery event
        if delivered is None or (typed and delivered > rt.clock.today()):
            continue
        seen.add(copy.event_id)
        if identifier not in found or delivered < found[identifier][0]:
            found[identifier] = delivered, copy
    if not required <= found.keys() or (chosen is not None and chosen != seen):
        return None
    return CopyProof(max(day for day, _ in found.values()), tuple(found[key][1] for key in sorted(required)))
