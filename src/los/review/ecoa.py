"""Map recorded, unambiguously scoped ECOA action and notice facts."""

from datetime import datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref
from los.workflow.events import events_of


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
            if decided.value <= sent <= recorded <= now:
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
