"""Read exact flood notice receipt and policy evidence for a building occurrence."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.errors import LosError
from los.runtime import Runtime
from los.workflow.events import events_of


@dataclass(frozen=True)
class Evidence:
    state: Literal["open", "met", "unknown"]
    evidence_event_id: int | None = None
    fingerprint: str = ""


def _aliases(rt: Runtime, app: str, request: str, building: str) -> set[str]:
    rows = rt.conn.execute(
        "SELECT s.id FROM structure s JOIN collateral_link l ON l.collateral_id=s.collateral_id "
        "JOIN credit_request r ON r.id=l.credit_request_id WHERE r.id=? AND r.application_id=?",
        (request, app),
    )
    result = set()
    for row in rows:
        identity = rt.store.get("structure", row["id"], "physical_building_id")
        if (identity.value if identity and identity.value else row["id"]) == building:
            result.add(row["id"])
    return result


def _epoch(rt: Runtime, app: str, epoch_id: int | None):
    if epoch_id is None:
        return None
    row = rt.conn.execute(
        "SELECT occurred_at,event_id FROM event WHERE event_id=? AND application_id=?", (epoch_id, app)
    ).fetchone()
    if row is None:
        return False
    try:
        return datetime.fromisoformat(row["occurred_at"]), row["event_id"]
    except (TypeError, ValueError):
        return False


def _new_enough(event, epoch):
    return epoch is None or (event.occurred_at, event.event_id) >= epoch


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def _notice(
    rt: Runtime, app: str, request: str, building_id: str, aliases: set[str], epoch, trigger_event_id
) -> Evidence:
    from los.notices.content import n06_data
    from los.notices.send import recipients_of

    try:
        current = n06_data(rt, app, request)
        recipient = recipients_of(rt, app)[0]
    except LosError:
        return Evidence("unknown")
    current_buildings = [item for item in current.get("flood_buildings", []) if item.get("structure_id") in aliases]
    if not current_buildings:
        return Evidence("unknown")
    keys = ("collateral_id", "structure_id", "flood_zone", "community_participates")
    expected = {tuple(item.get(key) for key in keys) for item in current_buildings}
    trigger = None
    if trigger_event_id is not None:
        trigger = rt.conn.execute(
            "SELECT occurred_at,event_id FROM event WHERE event_id=? AND application_id=?", (trigger_event_id, app)
        ).fetchone()
        if trigger is None:
            return Evidence("unknown")
        trigger = (datetime.fromisoformat(trigger["occurred_at"]), trigger["event_id"])
    sends = {event.event_id: event for event in events_of(rt, app, "notice_sent:N-06")}
    for receipt in reversed(events_of(rt, app, "notice_received:N-06")):
        if not _new_enough(receipt, epoch):
            continue
        cid = receipt.payload.get("communication_id")
        comm = rt.conn.execute(
            "SELECT * FROM communication WHERE communication_id=? AND application_id=?", (cid, app)
        ).fetchone()
        if (
            comm is None
            or comm["template_id"] != "N-06"
            or comm["is_copy"] != 0
            or comm["recipient_party_id"] != recipient
            or comm["method"] not in {"in_person", "us_mail", "courier", "electronic"}
            or comm["received_at"] is None
            or comm["received_at"] != receipt.payload.get("received_at")
            or comm["receipt_basis"] != "actual"
            or comm["receipt_basis"] != receipt.payload.get("receipt_basis")
            or receipt.payload.get("notice_id") != "N-06"
            or hashlib.sha256(comm["content"].encode()).hexdigest() != comm["content_sha256"]
        ):
            continue
        try:
            data = json.loads(comm["data_snapshot"])
            actual = {
                tuple(item.get(key) for key in keys)
                for item in data.get("flood_buildings", [])
                if isinstance(item, dict)
            }
            received = datetime.fromisoformat(comm["received_at"])
            sent = datetime.fromisoformat(comm["sent_at"])
        except (ValueError, TypeError, AttributeError):
            continue
        if (
            data.get("credit_request_id") != request
            or not expected.intersection(actual)
            or received != receipt.occurred_at
            or received < sent
        ):
            continue
        valid_send = any(
            _new_enough(event, epoch)
            and (trigger is None or (event.occurred_at, event.event_id) >= trigger)
            and event.payload.get("credit_request_id") == request
            and event.payload.get("notice_id") == "N-06"
            and event.payload.get("method") == comm["method"]
            and event.payload.get("sent_at") == comm["sent_at"]
            and isinstance(event.payload.get("communication_ids"), list)
            and cid in event.payload["communication_ids"]
            for event in sends.values()
        )
        if valid_send:
            return Evidence("met", receipt.event_id, _digest([request, sorted(expected), cid, receipt.event_id]))
    for assurance in reversed(events_of(rt, app, "flood_seller_notice_provided")):
        p = assurance.payload
        doc = p.get("evidence_document_id")
        kind = rt.store.get("document", doc, "document_type") if isinstance(doc, str) else None
        try:
            from datetime import date
            from zoneinfo import ZoneInfo

            from los.clock import INSTITUTION_ZONE

            notice_day = date.fromisoformat(p["notice_given_on"])
            received_day = date.fromisoformat(p["assurance_received_on"])
            transaction_day = date.fromisoformat(p["transaction_on"])
            recorded_day = assurance.recorded_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
            dates_valid = (
                notice_day == assurance.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
                and notice_day <= received_day <= recorded_day
                and received_day <= transaction_day
            )
        except (KeyError, TypeError, ValueError):
            dates_valid = False
        if (
            dates_valid
            and _new_enough(assurance, epoch)
            and assurance.event_id > (trigger_event_id or 0)
            and p.get("trigger_event_id") == trigger_event_id
            and p.get("credit_request_id") == request
            and p.get("physical_building_id") == building_id
            and p.get("recipient_party_id") == recipient
            and p.get("scope_fingerprint") == _digest([request, sorted(expected)])
            and p.get("transaction_kind") in {"sale", "lease"}
            and p.get("satisfactory") is True
            and kind is not None
            and kind.value == "flood_seller_assurance"
            and kind.fact_id == p.get("document_type_fact_id")
            and assurance.evidence_document_ids == (doc,)
        ):
            return Evidence("met", assurance.event_id, _digest([request, sorted(expected), assurance.event_id]))
    return Evidence("open", fingerprint=_digest([request, sorted(expected)]))


def _coverage_fingerprint(rt: Runtime, request: str) -> str:
    from los.rules.determinations import current

    links = rt.conn.execute(
        "SELECT id, collateral_id FROM collateral_link WHERE credit_request_id=? ORDER BY rowid", (request,)
    ).fetchall()
    designated = {}
    required = set()
    for link in links:
        determination = current(rt.conn, "AR-16", link["id"])
        if determination is None:
            continue
        if determination.outcome == "designated_loan":
            required.add(str(determination.details.get("required_coverage")))
        for item in determination.details.get("buildings", []):
            if isinstance(item, dict) and item.get("status") == "designated_loan":
                identity = item.get("building_id")
                if isinstance(identity, str):
                    designated[identity] = [
                        item.get("cap"),
                        item.get("collateral_id"),
                        sorted(item.get("link_ids", [])),
                    ]
    designated_collaterals = {item[1] for item in designated.values()}
    policy_rows = rt.conn.execute(
        "SELECT DISTINCT p.id,p.collateral_id FROM insurance_policy p JOIN collateral_link l "
        "ON l.collateral_id=p.collateral_id WHERE l.credit_request_id=? ORDER BY p.rowid",
        (request,),
    )
    facts = []
    contents = rt.store.get("credit_request", request, "flood_contents_collateral")
    for policy in policy_rows:
        values = rt.store.current("insurance_policy", policy["id"])
        schedule = values.get("building_allocations")
        claimed = schedule.value if schedule else None
        if policy["collateral_id"] not in designated_collaterals and not (
            isinstance(claimed, dict) and set(claimed).intersection(designated)
        ):
            continue
        relevant = {
            "building_coverage",
            "building_allocations",
            "effective_date",
            "expiry_date",
            "coverage_type",
            "carrier",
            "policy_number",
        }
        kind = values.get("policy_kind")
        if contents is not None or (kind is not None and kind.value == "private"):
            relevant.update(
                {
                    "contents_coverage",
                    "flood_contents_building_id",
                    "policy_kind",
                    "private_policy_basis",
                    "flood_private_acceptance",
                }
            )
        facts.append([policy["id"], sorted((name, item.fact_id) for name, item in values.items() if name in relevant)])
    details = [sorted(required), designated]
    if contents is not None:
        details.append(contents.fact_id)
    return _digest([request, details, facts])


def _policy(rt: Runtime, app: str, request: str, building: str, aliases: set[str], epoch, trigger_event_id) -> Evidence:
    from los.workflow.gates.g05_g07 import _flood_coverage_blockers

    fingerprint = _coverage_fingerprint(rt, request)
    full_blockers = _flood_coverage_blockers(rt, request, rt.clock.today(), "G-05")
    for event in reversed(events_of(rt, app, "flood_insurance_in_force")):
        if not _new_enough(event, epoch):
            continue
        if (
            event.payload.get("credit_request_id") == request
            and event.payload.get("physical_building_id") == building
            and event.payload.get("coverage_fingerprint") == fingerprint
            and (trigger_event_id is None or event.payload.get("trigger_event_id") == trigger_event_id)
        ):
            if not full_blockers:
                return Evidence("met", event.event_id, fingerprint)
            from los.rules import determinations
            from los.suite_data import read_los_policy_adoption

            links = rt.conn.execute("SELECT id FROM collateral_link WHERE credit_request_id=?", (request,)).fetchall()
            current = [determinations.current(rt.conn, "AR-16", link[0]) for link in links]
            if event.occurred_at.utcoffset() is None or event.recorded_at.utcoffset() is None:
                continue
            adoption = read_los_policy_adoption(
                rt.conn,
                "lender.d12.fresh_determination",
                max(event.occurred_at, event.recorded_at).astimezone(ZoneInfo(INSTITUTION_ZONE)).date(),
                unit="none",
                selector="event_date",
                value_type="text",
            )
            if (
                trigger_event_id is not None
                and event.payload.get("deadline_rule_id") == "DL-28"
                and type(event.payload.get("deadline_id")) is int
                and event.occurred_at <= rt.clock.now()
                and event.recorded_at <= rt.clock.now()
                and adoption.status == "before_adoption"
                and current
                and all(
                    item is not None and item.details.get("origination_proof") == "before_adoption" for item in current
                )
                and not _flood_coverage_blockers(rt, request, rt.clock.today(), "G-05", building_only=True)
            ):
                return Evidence("met", event.event_id, fingerprint)
    return Evidence("open", fingerprint=fingerprint)


def assess(
    rt: Runtime,
    app: str,
    request_id: str,
    building_id: str,
    rule_id: str,
    *,
    epoch_id: int | None = None,
    trigger_event_id: int | None = None,
) -> Evidence:
    """Assess current exact evidence; no deadline projection or events are written."""
    aliases = _aliases(rt, app, request_id, building_id)
    epoch = _epoch(rt, app, epoch_id)
    if not aliases or epoch is False:
        return Evidence("unknown")
    if rule_id == "DL-27":
        return _notice(rt, app, request_id, building_id, aliases, epoch, trigger_event_id)
    if rule_id == "DL-28":
        return _policy(rt, app, request_id, building_id, aliases, epoch, trigger_event_id)
    return Evidence("unknown")


def _insurance_occurrence(rt: Runtime, app: str, deadline_id: int):
    from los.deadlines.flood_duties import active_duties
    from los.workflow.gates.g05_g07 import _flood_coverage_blockers

    row = rt.conn.execute(
        "SELECT deadline_id,trigger_event_id,subject_id,status FROM deadline "
        "WHERE deadline_id=? AND application_id=? AND deadline_rule_id='DL-28' AND class='M'",
        (deadline_id, app),
    ).fetchone()
    if row is None:
        return None
    duty = next(
        (
            item
            for item in active_duties(rt, app)
            if item.rule_id == "DL-28"
            and item.trigger.event_id == row["trigger_event_id"]
            and item.request_id == row["subject_id"]
        ),
        None,
    )
    if duty is None or not _aliases(rt, app, duty.request_id, duty.building_id):
        return None
    if _flood_coverage_blockers(rt, duty.request_id, rt.clock.today(), "G-05"):
        return None
    return duty


def ready_insurance_duties(rt: Runtime, application_id: str) -> list[dict]:
    """List exact current unsatisfied DL-28 occurrences with adequate policy evidence."""
    rows = rt.conn.execute(
        "SELECT deadline_id FROM deadline WHERE application_id=? AND deadline_rule_id='DL-28' "
        "AND class='M' AND status IN ('open','missed') ORDER BY deadline_id",
        (application_id,),
    )
    result = []
    for row in rows:
        duty = _insurance_occurrence(rt, application_id, row["deadline_id"])
        if duty is not None:
            result.append(
                {
                    "deadline_id": row["deadline_id"],
                    "credit_request_id": duty.request_id,
                    "physical_building_id": duty.building_id,
                }
            )
    return result


def record_insurance(rt: Runtime, application_id: str, deadline_id: int, *, by: str, note: str, document_id=None):
    """Record the scoped act only after checking the actual current policy and occurrence."""
    from los.db.connection import transaction
    from los.errors import WorkflowError
    from los.workflow.events import record_event

    with transaction(rt.conn):
        duty = _insurance_occurrence(rt, application_id, deadline_id)
        if duty is None:
            raise WorkflowError("The flood insurance deadline or current policy coverage needs review.")
        for event in reversed(events_of(rt, application_id, "flood_insurance_in_force")):
            if (
                event.payload.get("deadline_id") == deadline_id
                and event.payload.get("trigger_event_id") == duty.trigger.event_id
                and event.payload.get("coverage_fingerprint") == _coverage_fingerprint(rt, duty.request_id)
            ):
                return event
        return record_event(
            rt,
            application_id,
            "flood_insurance_in_force",
            by=by,
            payload={
                "deadline_id": deadline_id,
                "deadline_rule_id": "DL-28",
                "trigger_event_id": duty.trigger.event_id,
                "subject_id": duty.request_id,
                "credit_request_id": duty.request_id,
                "physical_building_id": duty.building_id,
                "coverage_fingerprint": _coverage_fingerprint(rt, duty.request_id),
                "note": note,
            },
            evidence=[document_id] if document_id else [],
        )


def flood_notice_timing_blocked(rt: Runtime, app: str, closing_date) -> bool:
    """Recheck authenticated notice timing against the proposed closing date."""
    from datetime import date

    from los.deadlines.conditions import flood_notice_lead_days
    from los.deadlines.flood_duties import active_duties
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption

    lead = flood_notice_lead_days(rt, closing_date)
    for duty in active_duties(rt, app):
        if duty.rule_id != "DL-27":
            continue
        result = assess(
            rt,
            app,
            duty.request_id,
            duty.building_id,
            "DL-27",
            epoch_id=duty.epoch_id,
            trigger_event_id=duty.trigger.event_id,
        )
        event = next(
            (
                item
                for item in events_of(rt, app, "flood_seller_notice_provided")
                if item.event_id == result.evidence_event_id
            ),
            None,
        )
        if event is None:
            receipt = next(
                (
                    item
                    for item in events_of(rt, app, "notice_received:N-06")
                    if item.event_id == result.evidence_event_id
                ),
                None,
            )
            if receipt is None:
                continue  # The independent notice duty still holds absent evidence.
            source = DatabaseSource(rt.conn, rt.catalog, rt.params)
            if source.binding_status() == "legacy":
                continue
            if source.binding_status() != "matched":
                return True
            receipt_day = receipt.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
            policy = read_los_policy_adoption(
                rt.conn,
                "lender.d11.shorter_review",
                receipt_day,
                unit="none",
                selector="event_date",
                value_type="text",
            )
            if policy.bundle_id != source.matched_release():
                return True
            if policy.status == "before_adoption":
                continue
            receipt_lead = flood_notice_lead_days(rt, receipt_day)
            if receipt_lead is None:
                return True
            # A scoped transmission made and recorded before adoption retains
            # its prior treatment when its authenticated receipt arrives later.
            communication_id = receipt.payload.get("communication_id")
            sends = [
                item
                for item in events_of(rt, app, "notice_sent:N-06")
                if item.payload.get("credit_request_id") == duty.request_id
                and item.payload.get("notice_id") == "N-06"
                and isinstance(item.payload.get("communication_ids"), list)
                and communication_id in item.payload["communication_ids"]
            ]
            if len(sends) == 1:
                send = sends[0]
                try:
                    sent_at = datetime.fromisoformat(send.payload["sent_at"])
                except (KeyError, TypeError, ValueError):
                    return True
                if sent_at != send.occurred_at:
                    return True
                zone = ZoneInfo(INSTITUTION_ZONE)
                send_days = (sent_at.astimezone(zone).date(), send.recorded_at.astimezone(zone).date())
                prior = [
                    read_los_policy_adoption(
                        rt.conn,
                        "lender.d11.shorter_review",
                        day,
                        unit="none",
                        selector="event_date",
                        value_type="text",
                    )
                    for day in send_days
                ]
                if all(
                    item.bundle_id == source.matched_release() and item.status == "before_adoption" for item in prior
                ):
                    continue
            if (
                policy.status != "active"
                or policy.selected is None
                or policy.selected.value != "document review for shorter period"
            ):
                return True
            if (closing_date - receipt_day).days < receipt_lead:
                from los.services.flood_timing_review import valid

                if not valid(rt, app, duty, closing_date):
                    return True
            continue
        try:
            notice_day = date.fromisoformat(event.payload["notice_given_on"])
            assurance_day = date.fromisoformat(event.payload["assurance_received_on"])
            transaction_day = date.fromisoformat(event.payload["transaction_on"])
            if (
                lead is None
                or transaction_day != closing_date
                or assurance_day > transaction_day
                or (transaction_day - notice_day).days < lead
            ):
                return True
        except (KeyError, TypeError, ValueError, OverflowError):
            return True
    return False
