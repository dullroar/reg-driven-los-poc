"""Project the initial statement duty for each established account."""

import hashlib
import json
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.deadlines.escrow_evidence import valid_account
from los.deadlines.escrow_timing import statement_due
from los.deadlines.respa_work import sync_task
from los.rules.determinations import current
from los.spec import implements
from los.workflow.events import events_of


@implements("DL-40", "232")
def sync_escrow_statements(rt, app, now, *, recheck=False):
    zone = ZoneInfo(INSTITUTION_ZONE)
    from los.deadlines.respa_counseling import primary_recipient
    from los.notices.escrow_content import statement_content

    settlements = events_of(rt, app, "escrow_settlement_recorded")
    provisions = events_of(rt, app, "escrow_statement_provided")
    for account in events_of(rt, app, "escrow_account_established"):
        if account.occurred_at > rt.clock.now() or not valid_account(rt, account, current_terms=False):
            continue
        request = account.payload["credit_request_id"]
        existing = rt.conn.execute(
            "SELECT status FROM deadline WHERE application_id=? AND deadline_rule_id='DL-40' "
            "AND trigger_event_id=? AND class='M'",
            (app, account.event_id),
        ).fetchone()
        if recheck and (existing is None or existing["status"] != "open"):
            continue
        if existing and existing["status"] == "met":
            continue
        matches = [
            event
            for event in settlements
            if event.payload.get("account_event_id") == account.event_id
            and event.payload.get("credit_request_id") == request
            and event.occurred_at <= rt.clock.now()
            and event.payload.get("document_id") in event.evidence_document_ids
            and rt.conn.execute("SELECT 1 FROM document WHERE id=?", (event.payload.get("document_id"),)).fetchone()
        ]
        request_settlements = [
            event
            for event in settlements
            if event.payload.get("credit_request_id") == request and event.occurred_at <= rt.clock.now()
        ]
        conflicted = len({event.occurred_at for event in request_settlements}) > 1
        settled = (
            None if conflicted else min(matches, key=lambda event: (event.occurred_at, event.event_id), default=None)
        )
        from los.rules.sources import DatabaseSource

        source = DatabaseSource(rt.conn, rt.catalog, rt.params)
        established_day = account.occurred_at.astimezone(zone).date()
        settlement_day = settled.occurred_at.astimezone(zone).date() if settled else None
        trigger_day = settlement_day if account.payload["loan_condition"] else established_day
        days = 45 if source.binding_status() == "legacy" else None
        if source.binding_status() == "matched" and trigger_day is not None:
            row = source.setting(
                "respa.initial_escrow_statement.timing",
                trigger_day,
                unit="none",
                selector="event_date",
                value_type="object",
            )
            try:
                value = row.value
                if (
                    value["unit"] == "calendar_day"
                    and value["later_account_trigger"] == "account_establishment"
                    and value["loan_condition_account_trigger"] == "settlement"
                ):
                    days = int(value["days"])
                    if not 0 <= days <= 366:
                        days = None
            except (AttributeError, KeyError, TypeError, ValueError):
                pass
        due = (
            statement_due(
                condition=account.payload["loan_condition"],
                established=established_day,
                settlement=settlement_day,
                days=days,
            )
            if days is not None
            else None
        )
        valid = []
        if due and (settled or not account.payload["loan_condition"]):
            start = settled.occurred_at if account.payload["loan_condition"] else account.occurred_at
            for event in provisions:
                p = event.payload
                docs = (p.get("statement_document_id"), p.get("delivery_document_id"))
                communication = rt.conn.execute(
                    "SELECT * FROM communication WHERE communication_id=?", (p.get("communication_id"),)
                ).fetchone()
                if (
                    communication is not None
                    and communication["application_id"] == app
                    and communication["template_id"] == "N-19"
                    and communication["recipient_party_id"] == p.get("recipient_party_id")
                    and communication["method"] == p.get("delivery_method")
                    and communication["sent_at"] == event.occurred_at.isoformat()
                    and communication["content_sha256"]
                    == hashlib.sha256(communication["content"].encode("utf-8")).hexdigest()
                    and json.loads(communication["data_snapshot"]) == p.get("content")
                    and p.get("account_event_id") == account.event_id
                    and p.get("credit_request_id") == request
                    and start <= event.occurred_at <= rt.clock.now()
                    and event.recorded_at <= rt.clock.now()
                    and event.occurred_at.astimezone(zone).date() <= due
                    and p.get("delivery_method") in ("in_person", "us_mail")
                    and primary_recipient(rt, app, p.get("recipient_party_id"))
                    and docs[0] != docs[1]
                    and docs == event.evidence_document_ids
                    and all(rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone() for doc in docs)
                    and p.get("content_confirmed") is True
                    and p.get("content") == statement_content(account)
                ):
                    valid.append(event)
        proof = valid[0].event_id if valid else None
        coverage = current(rt.conn, "AR-20", request)
        if coverage and coverage.outcome == "exempt":
            status, note = "not_applicable", "The request is outside RESPA coverage."
        elif coverage is None or coverage.outcome != "covered":
            status, note = "open", "Determine RESPA coverage."
        elif due is None:
            status, note = "open", "Record actual settlement and review the account condition."
        elif proof is not None:
            status, note = "met", "The initial statement was provided with evidence."
        elif not recheck and rt.clock.today() > due:
            status, note = "missed", "The initial statement needs delivery evidence."
        else:
            status, note = "open", "The initial statement needs delivery evidence."
        # A known account date is not yet an operative legal deadline without coverage.
        effective_due = due if coverage is not None and coverage.outcome == "covered" else None
        if due is not None and effective_due is None and status == "open":
            note += f" Account-based review date: {due.isoformat()}."
        rt.conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status, "
            "satisfied_by_event_id, class, note, created_at) VALUES (?, 'DL-40', ?, ?, ?, ?, ?, 'M', ?, ?) "
            "ON CONFLICT (application_id, deadline_rule_id, trigger_event_id, class) DO UPDATE SET "
            "due_at=excluded.due_at, status=excluded.status, "
            "satisfied_by_event_id=excluded.satisfied_by_event_id, note=excluded.note",
            (
                app,
                account.event_id,
                request,
                effective_due.isoformat() if effective_due else None,
                status,
                proof if status == "met" else None,
                note,
                now,
            ),
        )
        sync_task(rt, app, "DL-40", account.event_id, status, "Provide the initial escrow account statement.")
