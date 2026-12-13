"""Private draft projection for documentary X disclosure occurrences."""

from los.deadlines.ended_duties import lifecycle
from los.deadlines.respa_work import sync_task
from los.deadlines.respa_x_timing import Act, Assessment, Duty, assess
from los.deadlines.score_closure import denial_includes
from los.rules.determinations import current
from los.rules.respa_transaction import iso_date
from los.spec import implements
from los.workflow.events import events_of

OPENED = "respa_x_documentary_occurrence"
PROVIDED = "respa_x_documentary_provision"

TITLES = {
    "DL-36": "Provide the Regulation X special information booklet.",
    "DL-37": "Provide the Regulation X good faith estimate.",
    "DL-38": "Provide the Regulation X settlement statement.",
}


def evaluate(rt, app, request, trigger):
    data = trigger.payload
    outcomes = {rule: current(rt.conn, rule, request) for rule in ("AR-01", "AR-03", "AR-20")}
    if any(row is None for row in outcomes.values()):
        return Assessment("review")
    ar20 = outcomes["AR-20"]
    if ar20.outcome == "covered" and ar20.details.get("disclosure_route") == "partial_3h":
        from los.rules import respa_transaction
        from los.rules.base import RuleContext
        from los.rules.sources import DatabaseSource

        fact = rt.store.get("credit_request", request, "respa_transaction_basis")
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        value = fact.value if fact else None
        if (
            not isinstance(value, dict)
            or str(fact.fact_id) != ar20.facts_read.get(f"credit_request:{request}:respa_transaction_basis")
            or value.get("scope_snapshot") != respa_transaction.scope_versions(ctx, request, value)
            or value.get("assistance_terms_snapshot") != ctx.respa_executed_amount(request)
            or ctx.respa_executed_amount(request) is None
        ):
            return Assessment("review")
    if ar20.outcome == "exempt" or (
        ar20.outcome == "covered" and ar20.details.get("disclosure_route") in ("partial_trid", "partial_3h")
    ):
        return Assessment("not_applicable")
    versions = data.get("determination_ids", {})
    if (
        ar20.outcome != "covered"
        or ar20.details.get("disclosure_route") != "other"
        or data.get("route_basis") != "corporation_consumer_nontrust"
        or any(versions.get(rule) != row.determination_id for rule, row in outcomes.items())
        or outcomes["AR-01"].outcome != "consumer"
        or outcomes["AR-03"].outcome != "exempt_not_a_natural_person"
    ):
        return Assessment("review")
    party = data["recipient_party_id"]
    borrowers = {}
    for row in rt.conn.execute("SELECT id, party_id FROM application_party WHERE application_id=?", (app,)):
        role = rt.store.get("application_party", row["id"], "role")
        liability = rt.store.get("application_party", row["id"], "liability")
        if role and role.value in ("applicant", "co_applicant", "borrower", "co_borrower"):
            borrowers[row["party_id"]] = bool(liability and liability.value == "primary")
    if borrowers != {party: True}:
        return Assessment("review")
    kind, entity_type = rt.store.get("party", party, "party_kind"), rt.store.get("party", party, "entity_type")
    if not kind or kind.value != "legal_entity" or not entity_type or entity_type.value != "corporation":
        return Assessment("review")
    if data["rule"] == "DL-36":
        if (
            data.get("received_by") not in ("lender", "mortgage_broker")
            or data.get("purchase_basis") != "purchase_one_to_four"
        ):
            return Assessment("review")
        link = data.get("collateral_link_id")
        row = rt.conn.execute(
            "SELECT 1 FROM collateral_link WHERE id=? AND credit_request_id=?", (link, request)
        ).fetchone()
        lien = rt.store.get("collateral_link", link, "lien_position") if row else None
        if not lien or lien.fact_id != data.get("lien_fact_id") or type(lien.value) is not int:
            return Assessment("review")
        all_links = rt.conn.execute("SELECT id FROM collateral_link WHERE credit_request_id=?", (request,)).fetchall()
        positions = [rt.store.get("collateral_link", item["id"], "lien_position") for item in all_links]
        if any(not item or type(item.value) is not int for item in positions):
            return Assessment("review")
        if positions and all(item.value > 1 for item in positions):
            return Assessment("not_applicable")
        if lien.value != 1:
            return Assessment("review")
    acts = []
    for item in events_of(rt, app, PROVIDED):
        if (
            item.payload.get("trigger_event_id") == trigger.event_id
            and item.payload.get("credit_request_id") == request
        ):
            acts.append(
                Act(
                    "delivery",
                    app,
                    request,
                    trigger.event_id,
                    item.event_id,
                    item.occurred_at,
                    item.payload["recipient_party_id"],
                    item.payload["source_kind"] == "official_document",
                )
            )
    for kind_name, label in (("EV-10", "denial"), ("EV-12", "withdrawal")):
        for item in events_of(rt, app, kind_name):
            if (kind_name == "EV-10" and item.payload.get("decision") != "deny") or not denial_includes(
                rt, app, item, request
            ):
                continue
            acts.append(Act(label, app, request, trigger.event_id, item.event_id, item.occurred_at, party, True))
    duty = Duty(
        rule=data["rule"],
        application_id=app,
        request_id=request,
        trigger_id=trigger.event_id,
        trigger_at=trigger.occurred_at,
        recipients=frozenset({party}),
        coverage="covered",
        route="other",
        office_open_days=frozenset(iso_date(day) for day in data["office_open_dates"]),
        purchase=True,
        written_application=True,
        heloc=False,
        booklet_excluded=False,
        settlement_at=trigger.occurred_at if data["rule"] == "DL-38" else None,
        all_settlement_parties_attend=data.get("settlement_all_attend"),
        hud_no_seller_refinance=(
            data.get("settlement_transaction") == "no_seller_refinance" and data.get("purchase_basis") == "refinance"
        ),
        hud_lender_is_agent=data.get("settlement_lender_is_agent"),
        hud_meeting_held=data.get("settlement_meeting_held"),
        hud_waiver=data.get("settlement_waiver"),
        deadline_end=None,
    )
    return assess(duty, tuple(acts), rt.clock.now())


@implements("DL-36", "DL-37", "DL-38", "228")
def sync(rt, app, now, *, recheck=False, rule_filter=None):
    triggers = events_of(rt, app, OPENED)
    if not triggers:
        return
    for trigger in triggers:
        if rule_filter is not None and trigger.payload.get("rule") != rule_filter:
            continue
        request = trigger.payload.get("credit_request_id")
        if not rt.conn.execute(
            "SELECT 1 FROM credit_request WHERE id=? AND application_id=?", (request, app)
        ).fetchone():
            continue
        result = evaluate(rt, app, request, trigger)
        existing = rt.conn.execute(
            "SELECT status FROM deadline WHERE application_id=? AND deadline_rule_id=? "
            "AND trigger_event_id=? AND class='M'",
            (app, trigger.payload["rule"], trigger.event_id),
        ).fetchone()
        if recheck and (existing is None or existing["status"] != "open"):
            continue
        if existing and existing["status"] == "met" and result.status != "met":
            continue
        status = "open" if result.status == "review" or (recheck and result.status == "missed") else result.status
        due = result.due.isoformat() if result.due else None
        note = "Review documentary evidence." if status == "open" else ""
        if result.status == "review" and due:
            note += f" Calendar review date: {due}."
            due = None
        rt.conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
            " satisfied_by_event_id, class, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'M', ?, ?)"
            " ON CONFLICT (application_id, deadline_rule_id, trigger_event_id, class) DO UPDATE SET"
            " due_at=excluded.due_at, status=excluded.status, satisfied_by_event_id=excluded.satisfied_by_event_id,"
            " note=excluded.note",
            (
                app,
                trigger.payload["rule"],
                trigger.event_id,
                request,
                due,
                status,
                result.evidence_id if status == "met" else None,
                note,
                now,
            ),
        )
        sync_task(rt, app, trigger.payload["rule"], trigger.event_id, status, TITLES[trigger.payload["rule"]])

    if recheck:
        return

    # A proved reversal needs fresh review, not reuse of the withdrawn occurrence.
    # Limit this draft to the single-request case because the existing unique key
    # cannot distinguish several subjects sharing the reversal event.
    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (app,)).fetchall()
    if len(requests) != 1:
        return
    request = requests[0]["id"]
    state = lifecycle(rt, app)
    if state.terminal is not None:
        return
    triggers = events_of(rt, app, OPENED)
    for reversal, denial in state.reversals:
        if not denial_includes(rt, app, denial, request):
            continue
        for trigger in triggers:
            if trigger.payload.get("credit_request_id") != request or (trigger.occurred_at, trigger.event_id) >= (
                denial.occurred_at,
                denial.event_id,
            ):
                continue
            old = rt.conn.execute(
                "SELECT status FROM deadline WHERE application_id=? AND deadline_rule_id=? "
                "AND trigger_event_id=? AND class='M'",
                (app, trigger.payload["rule"], trigger.event_id),
            ).fetchone()
            if old is None or old["status"] != "not_applicable":
                continue
            rt.conn.execute(
                "INSERT OR IGNORE INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, "
                "due_at, status, satisfied_by_event_id, class, note, created_at) "
                "VALUES (?, ?, ?, ?, NULL, 'open', NULL, 'M', ?, ?)",
                (
                    app,
                    trigger.payload["rule"],
                    reversal.event_id,
                    request,
                    "Review the X obligation after the documented denial reversal; its timing is not determined.",
                    now,
                ),
            )
            sync_task(
                rt, app, trigger.payload["rule"], reversal.event_id, "open", "Review the duty after denial reversal."
            )
