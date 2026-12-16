"""Map recorded, unambiguously scoped ECOA action and notice facts."""

import hashlib
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.errors import FactError
from los.review.snapshot import _instant, _ref
from los.workflow.events import events_of

_ECOA_TEXT = (
    "The Federal Equal Credit Opportunity Act prohibits creditors from discriminating against credit applicants "
    "on the basis of race, color, religion, national origin, sex, marital status or age (if the applicant can enter "
    "into a binding contract). It also prohibits discrimination because all or part of the applicant's income "
    "comes from a public assistance program. It also prohibits discrimination because the applicant has in good "
    "faith used any right under the Consumer Credit Protection Act."
)


def _combined_contents(rt, application, decision_id, trigger, combined):
    """Prove the same recorded reasons and actual rendered text for every required recipient."""
    from los.deadlines.fca_notice_evidence import decision_notice_recipients, written_notice_sends
    from los.notices.render import _ranked_reasons, render

    try:
        decisions = [e for e in events_of(rt, application, "EV-10") if e.payload.get("decision_id") == decision_id]
        if len(decisions) != 1:
            return None
        recipients = decision_notice_recipients(rt, application, decisions[0])
        if not recipients:
            return None
        reasons = rt.store.get("credit_decision", decision_id, "adverse_reasons")
        history = rt.store.history("credit_decision", decision_id, "adverse_reasons")
        if not reasons or len(history) != 1 or history[0].fact_id != reasons.fact_id:
            return None
        expected = _ranked_reasons(rt, reasons.value)
        if not expected:
            return None
        ids = trigger.payload["communication_ids"]
        found = {}
        for ident in ids:
            sends = written_notice_sends(rt, application, decision_id, communication_id=ident)
            for recipient, event in sends.items():
                if (
                    recipient in found
                    or event.event_id > combined.event_id
                    or _instant(reasons.collected_at) > event.occurred_at
                ):
                    return None
                row = rt.conn.execute("SELECT * FROM communication WHERE communication_id=?", (ident,)).fetchone()
                data = json.loads(row["data_snapshot"])
                body = row["content"]
                if (
                    row["recipient_party_id"] != recipient
                    or hashlib.sha256(body.encode("utf-8")).hexdigest() != row["content_sha256"]
                    or render("N-01", data).text != body
                    or data["reasons"] != expected
                    or _ECOA_TEXT not in body
                    or "PRINCIPAL REASONS FOR THIS ACTION" not in body
                    or data["action_statement"] not in body
                    or "Creditor: " + data["creditor_name"] not in body
                    or "Address: " + data["creditor_address"] not in body
                    or data["ecoa_agency_name_address"] not in body
                    or not all(f"{reason['rank']}. {reason['label']}" in body for reason in expected)
                    or not all(
                        isinstance(data[k], str) and data[k].strip()
                        for k in ("creditor_name", "creditor_address", "ecoa_agency_name_address")
                    )
                ):
                    return None
                found[recipient] = ident
        if set(found) != set(recipients):
            return None
        return "messages:" + ":".join(sorted(found.values())) + ":reasons:" + str(reasons.fact_id)
    except (AttributeError, FactError, KeyError, TypeError, ValueError):
        return None


def action_case(rt, application, request, request_ref, now, secret):
    """Map a denial or counteroffer only when the application has one request.

    An absent notice is not evidence that a notice was never sent. Multiple
    decisions or multiple original notices are left unresolved rather than
    choosing an unrelated or superseded event.
    """
    try:
        requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application,)).fetchall()
        decisions = rt.conn.execute(
            "SELECT id, created_at FROM credit_decision WHERE application_id=?", (application,)
        ).fetchall()
        if len(requests) != 1 or requests[0]["id"] != request or len(decisions) != 1:
            return None
        decision = decisions[0]
        receipt = rt.store.get("application", application, "received_at")
        action = rt.store.get("credit_decision", decision["id"], "decision")
        decided = rt.store.get("credit_decision", decision["id"], "decided_at")
        if not receipt or not action or not decided or action.value not in ("deny", "counteroffer"):
            return None
        if not isinstance(receipt.value, datetime) or not isinstance(decided.value, datetime):
            return None
        if receipt.value.utcoffset() is None or decided.value.utcoffset() is None:
            return None
        if not receipt.value <= decided.value <= now:
            return None
        if any(_instant(f.collected_at) > now for f in (receipt, action, decided)):
            return None
        if _instant(decision["created_at"]) > now:
            return None
        zone = ZoneInfo(INSTITUTION_ZONE)
        case = {
            "application_received_date": receipt.value.astimezone(zone).date().isoformat(),
            "decision_type": {"deny": "denied", "counteroffer": "counteroffer"}[action.value],
            "decision_date": decided.value.astimezone(zone).date().isoformat(),
            "review_date": now.astimezone(zone).date().isoformat(),
        }
        evidence = []

        def proof(
            field, source, effective, recorded, *, source_type="record", meaning="other", event="other", unit="none"
        ):
            evidence.append(
                {
                    "domain": "ecoa",
                    "field": field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": _ref(secret, "fact", str(source)),
                    "source_version": _ref(secret, "fact-version", str(source)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": recorded,
                    "event": event,
                    "purpose": "other",
                    "meaning": meaning,
                    "unit": unit,
                }
            )

        proof(
            "/application_received_date",
            receipt.fact_id,
            receipt.value,
            receipt.collected_at,
            meaning="application_receipt",
            event="receipt",
            unit="date",
        )
        proof("/decision_type", action.fact_id, decided.value, action.collected_at)
        proof(
            "/decision_date",
            decided.fact_id,
            decided.value,
            decided.collected_at,
            meaning="decision_date",
            event="decision",
            unit="date",
        )
        proof(
            "/review_date",
            "review:" + now.isoformat(),
            now,
            now.isoformat(),
            source_type="derived",
            event="review",
            unit="date",
        )
        notices = rt.conn.execute(
            "SELECT communication_id, sent_at, created_at FROM communication WHERE application_id=? "
            "AND template_id='N-01' AND is_copy=0",
            (application,),
        ).fetchall()
        if len(notices) == 1:
            notice = notices[0]
            sent, recorded = _instant(notice["sent_at"]), _instant(notice["created_at"])
            from los.deadlines.fca_notice_evidence import _decision, decision_notice_recipients, written_notice_sends

            decision_event = _decision(rt, application, decision["id"])
            recipients = decision_notice_recipients(rt, application, decision_event) if decision_event else []
            sends = written_notice_sends(rt, application, decision["id"])
            linked = written_notice_sends(rt, application, decision["id"], communication_id=notice["communication_id"])
            all_recipients = bool(recipients) and set(sends) == set(recipients)
            event_ids = {event.event_id for event in sends.values()}
            linked_ids = {event.event_id for event in linked.values()}
            same_send = len(event_ids) == 1 and event_ids == linked_ids
            chronology = decision_event is not None and (
                decision_event.occurred_at == decided.value
                and decision_event.occurred_at <= decision_event.recorded_at <= sent
                and all(event.occurred_at == sent and recorded <= event.recorded_at <= now for event in sends.values())
            )
            if decided.value <= sent <= recorded <= now and all_recipients and same_send and chronology:
                section = "notice" if action.value == "deny" else "counteroffer"
                case[section] = {
                    "sent" if section == "notice" else "notice_sent": True,
                    "date" if section == "notice" else "notice_date": sent.astimezone(zone).date().isoformat(),
                }
                for field in case[section]:
                    proof(
                        "/" + section + "/" + field,
                        notice["communication_id"],
                        sent,
                        notice["created_at"],
                        unit="date" if field.endswith("date") else "none",
                    )
        if action.value == "counteroffer":
            from los.deadlines.notice_clocks import combined_counteroffer_notice

            triggers = [
                event
                for event in events_of(rt, application, "counteroffer_notified")
                if event.payload.get("decision_id") == decision["id"]
                and decided.value <= event.occurred_at <= event.recorded_at <= now
            ]
            if len(triggers) == 1:
                combined = combined_counteroffer_notice(rt, application, triggers[0])
                if combined and decided.value <= combined.occurred_at <= combined.recorded_at <= now:
                    day = combined.occurred_at.astimezone(zone).date().isoformat()
                    case["counteroffer"] = {"notice_sent": True, "notice_date": day}
                    case["notice"] = {"sent": True, "date": day}
                    evidence = [item for item in evidence if not item["field"].startswith("/counteroffer/notice_")]
                    for section, names in (
                        ("counteroffer", ("notice_sent", "notice_date")),
                        ("notice", ("sent", "date")),
                    ):
                        for field in names:
                            proof(
                                "/" + section + "/" + field,
                                "event:" + str(combined.event_id),
                                combined.occurred_at,
                                combined.recorded_at.isoformat(),
                                unit="date" if field.endswith("date") else "none",
                            )
                    content_source = _combined_contents(rt, application, decision["id"], triggers[0], combined)
                    if content_source:
                        case["notice"].update(
                            {
                                "written": True,
                                "reasons_basis": "statement_of_reasons",
                                "contents": {
                                    "action_statement": True,
                                    "creditor_name_address": True,
                                    "ecoa_notice": True,
                                    "agency_name_address": True,
                                    "reasons_or_right_disclosure": True,
                                },
                            }
                        )
                        for field in (
                            "written",
                            "reasons_basis",
                            "contents/action_statement",
                            "contents/creditor_name_address",
                            "contents/ecoa_notice",
                            "contents/agency_name_address",
                            "contents/reasons_or_right_disclosure",
                        ):
                            proof(
                                "/notice/" + field,
                                content_source,
                                combined.occurred_at,
                                combined.recorded_at.isoformat(),
                            )
            acceptances = [
                event
                for event in events_of(rt, application, "counteroffer_accepted")
                if event.payload.get("decision_id") == decision["id"]
                and event.payload.get("approved_request_ids") == [request]
                and decided.value <= event.occurred_at <= event.recorded_at <= now
            ]
            declines = [
                event
                for event in events_of(rt, application, "state_changed")
                if event.payload.get("from") == "counter_offered"
                and event.payload.get("to") == "denied"
                and event.payload.get("reason") == "Counteroffer refused."
                and decided.value <= event.occurred_at <= event.recorded_at <= now
            ]
            if len(acceptances) == 1 and not declines:
                acceptance = acceptances[0]
                case.setdefault("counteroffer", {})["accepted"] = True
                proof(
                    "/counteroffer/accepted",
                    "event:" + str(acceptance.event_id),
                    acceptance.occurred_at,
                    acceptance.recorded_at.isoformat(),
                )
            elif len(declines) == 1 and not acceptances:
                decline = declines[0]
                case.setdefault("counteroffer", {})["accepted"] = False
                proof(
                    "/counteroffer/accepted",
                    "event:" + str(decline.event_id),
                    decline.occurred_at,
                    decline.recorded_at.isoformat(),
                )
        return {"domain": "ecoa", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError):
        return None
