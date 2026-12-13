"""Evidence-based completion of a specific flood determination duty."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.engine import deadlines_of
from los.errors import FactError, WorkflowError
from los.runtime import Runtime
from los.workflow.events import events_of, record_event


def _value(rt: Runtime, entity: str, identity: str, attribute: str):
    fact = rt.store.get(entity, identity, attribute)
    return fact.value if fact else None


def _forms(rt: Runtime, app: str, request: str, building: str, epoch_id: int | None) -> list[dict]:
    """Find forms linked to current request-scoped aliases of this physical building."""
    from los.deadlines.flood_duties import building_scopes

    scopes = building_scopes(rt, app)
    request_count = rt.conn.execute("SELECT count(*) FROM credit_request WHERE application_id = ?", (app,)).fetchone()[
        0
    ]
    allow_legacy = request_count == 1 and set(scopes) == {(request, building)}
    epoch = next((e for e in events_of(rt, app, "committee_decision_made") if e.event_id == epoch_id), None)
    if epoch_id is not None and (epoch is None or epoch.occurred_at.tzinfo is None):
        return []
    links = rt.conn.execute(
        "SELECT DISTINCT c.id FROM collateral c JOIN collateral_link l ON l.collateral_id = c.id "
        "JOIN credit_request r ON r.id = l.credit_request_id WHERE r.application_id = ? AND r.id = ? ORDER BY c.id",
        (app, request),
    ).fetchall()
    choices = []
    for link in links:
        collateral = link["id"]
        structures = rt.conn.execute(
            "SELECT id FROM structure WHERE collateral_id = ? ORDER BY id", (collateral,)
        ).fetchall()
        for structure_row in structures:
            structure = structure_row["id"]
            canonical = _value(rt, "structure", structure, "physical_building_id") or structure
            if canonical != building or _value(rt, "structure", structure, "structure_kind") == "other":
                continue
            address = _value(rt, "collateral", collateral, "address")
            if isinstance(address, dict):
                label = ", ".join(str(address[k]) for k in ("line1", "city", "state") if address.get(k))
            else:
                label = ""
            for row in rt.conn.execute(
                "SELECT id FROM flood_determination WHERE collateral_id = ? ORDER BY id", (collateral,)
            ):
                form = row["id"]
                target = _value(rt, "flood_determination", form, "structure_id")
                # The old collateral-wide form is unambiguous only on a single-structure collateral.
                if target != structure and not (target is None and len(structures) == 1 and allow_legacy):
                    continue
                document = _value(rt, "flood_determination", form, "sfhdf_document_id")
                zone = _value(rt, "flood_determination", form, "in_sfha")
                if not document or zone not in ("Y", "N"):
                    continue
                if _value(rt, "document", document, "document_type") != "flood_determination_form":
                    continue
                sfhdf_fact = rt.store.get("flood_determination", form, "sfhdf_document_id")
                if epoch is not None:
                    # Existing records cannot prove the separate statutory reuse conditions.
                    # A same-day date alone cannot establish that a new determination followed reversal.
                    determination_day = _value(rt, "flood_determination", form, "determination_date")
                    received = _value(rt, "document", document, "received_or_generated_at")
                    try:
                        collected = datetime.fromisoformat(sfhdf_fact.collected_at)
                        epoch_day = epoch.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
                        if (
                            not isinstance(received, datetime)
                            or received.tzinfo is None
                            or collected.tzinfo is None
                            or received <= epoch.occurred_at
                            or collected <= epoch.recorded_at
                            or determination_day is None
                            or determination_day <= epoch_day
                        ):
                            continue
                    except (ValueError, TypeError):
                        continue
                zone_fact = rt.store.get("flood_determination", form, "in_sfha")
                structure_fact = rt.store.get("flood_determination", form, "structure_id")
                type_fact = rt.store.get("document", document, "document_type")
                choices.append(
                    {
                        "flood_determination_id": form,
                        "evidence_document_id": document,
                        "document_label": "Standard flood determination form",
                        "structure_id": structure,
                        "collateral_id": collateral,
                        "sfhdf_fact_id": sfhdf_fact.fact_id,
                        "zone_fact_id": zone_fact.fact_id,
                        "structure_fact_id": structure_fact.fact_id if structure_fact else None,
                        "document_type_fact_id": type_fact.fact_id,
                        "parcel_label": label or "Property address not recorded",
                    }
                )
    return choices


def _trigger(rt: Runtime, app: str, row):
    return next(
        (event for event in events_of(rt, app, "flood_duty_opened") if event.event_id == row.trigger_event_id), None
    )


def options(rt: Runtime, app: str) -> list[dict]:
    from los.deadlines.flood_duties import is_current_duty

    items = []
    building_numbers: dict[str, dict[str, int]] = {}
    for event in events_of(rt, app, "flood_duty_opened"):
        request = event.payload.get("credit_request_id")
        building = event.payload.get("physical_building_id")
        if isinstance(request, str) and isinstance(building, str):
            numbers = building_numbers.setdefault(request, {})
            if building not in numbers:
                numbers[building] = len(numbers) + 1
    for row in deadlines_of(rt, app):
        if row.cls != "M" or row.deadline_rule_id != "DL-26" or row.status != "open":
            continue
        trigger = _trigger(rt, app, row)
        if not trigger or not is_current_duty(rt, app, trigger.event_id):
            continue
        request = trigger.payload.get("credit_request_id")
        building = trigger.payload.get("physical_building_id")
        if not isinstance(request, str) or not isinstance(building, str) or row.subject_id != request:
            continue
        forms = _forms(rt, app, request, building, trigger.payload.get("epoch_event_id"))
        items.append(
            {
                "deadline_id": row.deadline_id,
                "credit_request_id": request,
                "physical_building_id": building,
                "building_label": f"Building {building_numbers[request][building]}",
                "forms": forms,
            }
        )
    return items


def complete(rt: Runtime, app: str, deadline_id: int, form_id: str, document_id: str, *, by: str):
    from los.deadlines.flood_duties import is_current_duty

    with transaction(rt.conn):
        rows = [
            row
            for row in deadlines_of(rt, app)
            if row.deadline_id == deadline_id and row.cls == "M" and row.deadline_rule_id == "DL-26"
        ]
        if len(rows) != 1:
            raise FactError("The matching flood determination duty was not found.")
        row = rows[0]
        trigger = _trigger(rt, app, row)
        if trigger is None:
            raise WorkflowError("This historical duty needs review before completion.")
        request = trigger.payload.get("credit_request_id")
        building = trigger.payload.get("physical_building_id")
        if not isinstance(request, str) or not isinstance(building, str) or row.subject_id != request:
            raise FactError("The duty does not identify its credit request and building.")
        matches = [
            item
            for item in _forms(rt, app, request, building, trigger.payload.get("epoch_event_id"))
            if item["flood_determination_id"] == form_id and item["evidence_document_id"] == document_id
        ]
        if not matches:
            raise FactError("The form and supporting document do not match this building and credit request.")
        payload = {
            "deadline_id": row.deadline_id,
            "deadline_rule_id": "DL-26",
            "trigger_event_id": row.trigger_event_id,
            "subject_id": row.subject_id,
            "credit_request_id": request,
            "physical_building_id": building,
            "flood_determination_id": form_id,
            "evidence_document_id": document_id,
            "sfhdf_fact_id": matches[0]["sfhdf_fact_id"],
            "zone_fact_id": matches[0]["zone_fact_id"],
            "structure_fact_id": matches[0]["structure_fact_id"],
            "document_type_fact_id": matches[0]["document_type_fact_id"],
        }
        for event in events_of(rt, app, "flood_determination_completed"):
            if event.payload == payload and event.evidence_document_ids == (document_id,):
                return event
        if row.status != "open" or not is_current_duty(rt, app, trigger.event_id):
            raise WorkflowError("The flood determination duty is no longer open.")
        return record_event(rt, app, "flood_determination_completed", by=by, payload=payload, evidence=[document_id])


def record_seller_assurance(
    rt: Runtime,
    app: str,
    deadline_id: int,
    recipient_party_id: str,
    transaction_kind: str,
    seller_name: str,
    notice_given_on,
    assurance_received_on,
    transaction_on,
    document_id: str,
    satisfactory: bool,
    *,
    by: str,
):
    """Record a retained written assurance for one current purchaser notice duty."""
    from datetime import time

    from los.deadlines.flood_duties import active_duties
    from los.deadlines.flood_sibling_evidence import _aliases, _digest
    from los.notices.content import n06_data
    from los.notices.send import recipients_of
    from los.workflow.events import register_event_type

    if transaction_kind not in {"sale", "lease"} or not seller_name.strip() or satisfactory is not True:
        raise FactError("Record the sale or lease, seller or lessor, and a satisfactory written assurance.")
    if (
        notice_given_on > assurance_received_on
        or assurance_received_on > rt.clock.today()
        or assurance_received_on > transaction_on
    ):
        raise FactError("The notice and assurance dates must be in order and cannot be in the future.")
    with transaction(rt.conn):
        row = next(
            (
                item
                for item in deadlines_of(rt, app)
                if item.deadline_id == deadline_id and item.deadline_rule_id == "DL-27" and item.cls == "M"
            ),
            None,
        )
        if row is None or row.status not in ("open", "missed", "met"):
            raise WorkflowError("The current borrower flood notice duty must be open.")
        duty = next(
            (
                item
                for item in active_duties(rt, app)
                if item.rule_id == "DL-27"
                and item.trigger.event_id == row.trigger_event_id
                and item.request_id == row.subject_id
            ),
            None,
        )
        if duty is None:
            raise WorkflowError("The flood notice duty is no longer current.")
        if not recipients_of(rt, app) or recipients_of(rt, app)[0] != recipient_party_id:
            raise FactError("Select the purchaser or lessee who is the designated applicant.")
        kind = rt.store.get("document", document_id, "document_type")
        if kind is None or kind.value != "flood_seller_assurance":
            raise FactError("Select the retained seller or lessor assurance document.")
        other = rt.conn.execute(
            "SELECT 1 FROM event e, json_each(e.evidence_document_ids) d "
            "WHERE e.application_id != ? AND d.value = ? LIMIT 1",
            (app, document_id),
        ).fetchone()
        if other:
            raise FactError("This assurance document is already bound to another application.")
        current = n06_data(rt, app, duty.request_id)
        aliases = _aliases(rt, app, duty.request_id, duty.building_id)
        keys = ("collateral_id", "structure_id", "flood_zone", "community_participates")
        expected = {
            tuple(item.get(key) for key in keys)
            for item in current.get("flood_buildings", [])
            if item.get("structure_id") in aliases
        }
        if not expected:
            raise FactError("The current flood notice does not identify this building.")
        payload = {
            "deadline_id": deadline_id,
            "trigger_event_id": duty.trigger.event_id,
            "credit_request_id": duty.request_id,
            "physical_building_id": duty.building_id,
            "recipient_party_id": recipient_party_id,
            "transaction_kind": transaction_kind,
            "seller_name": seller_name.strip(),
            "satisfactory": True,
            "notice_given_on": notice_given_on.isoformat(),
            "assurance_received_on": assurance_received_on.isoformat(),
            "transaction_on": transaction_on.isoformat(),
            "evidence_document_id": document_id,
            "document_type_fact_id": kind.fact_id,
            "scope_fingerprint": _digest([duty.request_id, sorted(expected)]),
        }
        for previous in rt.conn.execute(
            "SELECT application_id, payload, evidence_document_ids FROM event "
            "WHERE event_type = 'flood_seller_notice_provided'"
        ):
            import json

            if document_id not in json.loads(previous["evidence_document_ids"]):
                continue
            if previous["application_id"] == app and json.loads(previous["payload"]) == payload:
                return next(
                    event for event in events_of(rt, app, "flood_seller_notice_provided") if event.payload == payload
                )
            raise FactError("This assurance document is already bound to a flood notice duty.")
        if row.status == "met":
            raise WorkflowError("The flood notice duty already has evidence.")
        register_event_type(
            "flood_seller_notice_provided", "Seller or lessor gave flood notice to the purchaser or lessee"
        )
        occurred_at = datetime.combine(notice_given_on, time(12), tzinfo=ZoneInfo(INSTITUTION_ZONE))
        if notice_given_on == rt.clock.today():
            occurred_at = min(occurred_at, rt.clock.now())
        return record_event(
            rt,
            app,
            "flood_seller_notice_provided",
            by=by,
            occurred_at=occurred_at,
            payload=payload,
            evidence=[document_id],
        )
