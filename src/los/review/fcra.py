"""Project scoped action and mortgage facts without exposing credit reports."""

from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _ref
from los.suite_data import read_los_policy_adoption


def _receipt_policy(rt, occurred_at):
    """Keep historical receipt proof; admit current evidence only for the selected D18 row."""
    selected = read_los_policy_adoption(
        rt.conn,
        "lender.d18.each_consumer_delivery",
        occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date(),
        unit="none",
        selector="event_date",
        value_type="text",
    )
    return selected.status == "before_adoption" or (
        selected.status == "active"
        and selected.selected is not None
        and selected.selected.value == "evidence of delivery to each consumer"
    )


def action_case(ecoa, eligibility, trid, request_ref, now, secret):
    """Do not infer use of a report, scores, notice content or adverse basis."""
    if ecoa is None:
        return None
    action, source_evidence = ecoa
    source = action["case"]
    case = {
        "case_id": request_ref,
        "review_date": source["review_date"],
        "decision_date": source["decision_date"],
        "action": source["decision_type"],
    }
    mappings = {"/review_date": "/review_date", "/decision_date": "/decision_date", "/decision_type": "/action"}
    notice = source.get("notice") if source["decision_type"] == "denied" else source.get("counteroffer")
    notice_date = "date" if source["decision_type"] == "denied" else "notice_date"
    notice_path = "/notice/date" if source["decision_type"] == "denied" else "/counteroffer/notice_date"
    if notice and notice_date in notice:
        case["action_communicated_date"] = notice[notice_date]
        mappings[notice_path] = "/action_communicated_date"
    evidence = [
        {**item, "domain": "fcra", "field": mappings[item["field"]], "meaning": "other"}
        for item in source_evidence
        if item["field"] in mappings
    ]
    evidence.append(
        {
            "domain": "fcra",
            "field": "/case_id",
            "subject_ref": request_ref,
            "request_ref": request_ref,
            "source_type": "derived",
            "source_ref": _ref(secret, "request-id", request_ref),
            "source_version": _ref(secret, "request-id-version", request_ref),
            "effective_at": now.isoformat(),
            "recorded_at": now.isoformat(),
            "event": "other",
            "purpose": "other",
            "meaning": "other",
            "unit": "none",
        }
    )
    if eligibility is not None:
        eligibility_case, eligibility_evidence = eligibility
        if eligibility_case["case"].get("borrower_type") == "individual":
            case["applicant_is_consumer"] = True
            item = next(e for e in eligibility_evidence if e["field"] == "/borrower_type")
            evidence.append({**item, "domain": "fcra", "field": "/applicant_is_consumer", "meaning": "other"})
    if trid is not None:
        trid_case, trid_evidence = trid
        facts = trid_case["case"]
        case["credit_type"] = "closed_end"
        mappings = {"/closed_end": "/credit_type", "/consummation_date": "/consummation_date"}
        case["consummation_date"] = facts["consummation_date"]
        if facts.get("consumer_purpose") is True:
            case["primary_purpose"] = "consumer"
            mappings["/consumer_purpose"] = "/primary_purpose"
        evidence.extend(
            {**item, "domain": "fcra", "field": mappings[item["field"]], "meaning": "other"}
            for item in trid_evidence
            if item["field"] in mappings
        )
    return {"domain": "fcra", "state": "ready", "case": case}, evidence


def recipient_evidence(rt, application, request, request_ref, now, secret):
    """Carry scoped consumers and actual receipts, leaving absent delivery unknown."""
    from los.deadlines.score_delivery import matching_stop
    from los.deadlines.score_duties import active_duties, consumers_of, registered_duties
    from los.review.snapshot import _instant
    from los.workflow.events import events_of

    try:
        requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application,)).fetchall()
        if len(requests) != 1 or requests[0]["id"] != request:
            return None
        parties, incomplete = consumers_of(rt, application)
        if incomplete or not parties:
            return None
        members = []
        for party in parties:
            links = rt.conn.execute(
                "SELECT id FROM application_party WHERE application_id=? AND party_id=?", (application, party)
            ).fetchall()
            if len(links) != 1:
                return None
            role = rt.store.get("application_party", links[0]["id"], "role")
            kind = rt.store.get("party", party, "party_kind")
            if not role or not kind or any(_instant(f.collected_at) > now for f in (role, kind)):
                return None
            ref = _ref(secret, "fcra-consumer", request + "\0" + party)
            members.append((ref, party, role, kind))
        members.sort(key=lambda item: item[0])
        active = [duty for duty in active_duties(rt, application) if duty.request_id == request]
        registered = registered_duties(rt, application)
        cases, evidence = [], []

        def proof(field, subject, source, effective, recorded, event="other"):
            return {
                "domain": "fcra",
                "field": field,
                "subject_ref": subject,
                "request_ref": request_ref,
                "source_type": "record",
                "source_ref": _ref(secret, "fcra-source", source),
                "source_version": _ref(secret, "fcra-version", source),
                "effective_at": effective.isoformat(),
                "recorded_at": recorded.isoformat(),
                "event": event,
                "purpose": "other",
                "meaning": "other",
                "unit": "none",
            }

        for index, (ref, party, role, kind) in enumerate(members):
            item = {"id": ref}
            source = f"membership:{role.fact_id}:{kind.fact_id}"
            recorded = max(_instant(role.collected_at), _instant(kind.collected_at))
            evidence.append(proof(f"/consumers/{index}/id", ref, source, recorded, recorded))
            duties = [
                d for d in active if d.party_id == party and d.trigger.occurred_at <= d.trigger.recorded_at <= now
            ]
            if len(duties) == 1:
                duty = duties[0]
                sent = matching_stop(rt, application, duty, registered)
                if sent is not None and sent.occurred_at <= sent.recorded_at <= now:
                    ids = sent.payload.get("communication_ids", [])
                    rows = [
                        rt.conn.execute("SELECT * FROM communication WHERE communication_id=?", (ident,)).fetchone()
                        for ident in ids
                    ]
                    matches = [row for row in rows if row and row["recipient_party_id"] == party]
                    if (
                        len(matches) == 1
                        and matches[0]["received_at"] is not None
                        and matches[0]["receipt_basis"] == "actual"
                    ):
                        comm = matches[0]
                        received = [
                            event
                            for event in events_of(rt, application, "notice_received:" + duty.notice_id)
                            if event.payload.get("communication_id") == comm["communication_id"]
                            and event.payload.get("receipt_basis") == "actual"
                            and event.occurred_at == _instant(comm["received_at"])
                            and sent.occurred_at <= event.occurred_at <= event.recorded_at <= now
                        ]
                        if len(received) == 1 and _receipt_policy(rt, received[0].occurred_at):
                            event = received[0]
                            item["notice_received"] = True
                            evidence.append(
                                proof(
                                    f"/consumers/{index}/notice_received",
                                    ref,
                                    f"receipt:{event.event_id}",
                                    event.occurred_at,
                                    event.recorded_at,
                                    event="receipt",
                                )
                            )
            cases.append(item)
        return cases, evidence
    except (KeyError, TypeError, ValueError):
        return None
