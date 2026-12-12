"""Request/person MLA disclosure occurrence projection, conservative draft."""

from los.deadlines.ended_duties import lifecycle
from los.deadlines.mla_disclosure_evidence_private import _current_term, assess_party, obligation_time
from los.rules.determinations import current
from los.workflow.events import events_of, record_event, register_event_type

OPENED = "mla_disclosure_duty_opened_draft"
register_event_type(OPENED, "Scoped MLA disclosure duty opened")


def covered_requests(rt, app):
    requests = []
    for row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (app,)):
        determination = current(rt.conn, "AR-21", row["id"])
        if determination is not None and determination.outcome == "covered":
            requests.append(row["id"])
    return requests


def active_scopes(rt, app):
    primary = set()
    for row in rt.conn.execute("SELECT id,party_id FROM application_party WHERE application_id=?", (app,)):
        role = rt.store.get("application_party", row["id"], "role")
        liability = rt.store.get("application_party", row["id"], "liability")
        kind = rt.store.get("party", row["party_id"], "party_kind")
        if (
            role
            and role.value in ("applicant", "co_applicant", "borrower", "co_borrower")
            and liability
            and liability.value == "primary"
            and kind
            and kind.value == "individual"
        ):
            primary.add(row["party_id"])
    scopes = []
    for request in covered_requests(rt, app):
        determination = current(rt.conn, "AR-21", request)
        if determination is None or determination.outcome != "covered":
            continue
        people = determination.details.get("consumers", [])
        if not isinstance(people, list):
            continue
        known_covered = {
            item["party_id"]
            for item in people
            if isinstance(item, dict) and item.get("status") == "covered" and isinstance(item.get("party_id"), str)
        }
        term = _current_term(rt, app, request)
        for party in sorted(primary & known_covered):
            scopes.append((request, party, term))
    return scopes


def sync_mla(rt, app, now):
    state = lifecycle(rt, app)
    scopes = active_scopes(rt, app) if not state.terminal or state.extension_possible else []
    epoch = state.epoch
    events = events_of(rt, app, OPENED)
    active = set()
    for request, party, term in scopes:
        payload = {
            "credit_request_id": request,
            "party_id": party,
            "term_set_id": term,
            "epoch_event_id": epoch.event_id if epoch else None,
        }
        trigger = next((event for event in events if event.payload == payload), None)
        if trigger is None:
            trigger = record_event(rt, app, OPENED, by="system", payload=payload)
        active.add(trigger.event_id)
        result = assess_party(rt, app, request, party, obligation_at=obligation_time(rt, app), not_before=epoch)
        status = "met" if result.status == "met" else "open"
        planned = rt.store.get("credit_request", request, "expected_closing_date")
        note = "Review or record the covered borrower disclosure before obligation."
        if planned is not None:
            note += f" Planned closing: {planned.value}. The obligation time is not yet known."
        stop = int(result.written_evidence_id.split(":")[0]) if status == "met" else None
        existing = rt.conn.execute(
            "SELECT status FROM deadline WHERE application_id=? AND deadline_rule_id='DL-41' "
            "AND trigger_event_id=? AND class='M'",
            (app, trigger.event_id),
        ).fetchone()
        if existing and existing["status"] in ("met", "missed"):
            continue
        rt.conn.execute(
            "INSERT INTO deadline (application_id,deadline_rule_id,trigger_event_id,subject_id,due_at,status, "
            "satisfied_by_event_id,class,note,created_at) VALUES (?,'DL-41',?,?,NULL,?,?,'M',?,?) "
            "ON CONFLICT (application_id,deadline_rule_id,trigger_event_id,class) DO UPDATE SET "
            "status=excluded.status,satisfied_by_event_id=excluded.satisfied_by_event_id,note=excluded.note",
            (
                app,
                trigger.event_id,
                party,
                status,
                stop,
                note,
                now,
            ),
        )
    for event in events:
        if event.event_id not in active:
            rt.conn.execute(
                "UPDATE deadline SET status='not_applicable' WHERE application_id=? AND deadline_rule_id='DL-41' "
                "AND trigger_event_id=? AND status='open'",
                (app, event.event_id),
            )
