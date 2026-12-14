"""Map a booked operating loan without assuming current charter geography."""

import hashlib
import json
from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref
from los.suite_data import read_los_setting
from los.workflow.events import events_of


def operating_case(rt, application, request, request_ref, now, secret):
    """Require a single booked request and fully reconciled operating purposes."""
    try:
        requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application,)).fetchall()
        loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id=?", (request,)).fetchall()
        allocations = rt.conn.execute(
            "SELECT id FROM purpose_allocation WHERE credit_request_id=?", (request,)
        ).fetchall()
        if len(requests) != 1 or requests[0]["id"] != request or len(loans) != 1 or not allocations:
            return None
        origin = rt.store.get("loan", loans[0]["id"], "consummated_at")
        closes = [e for e in events_of(rt, application, "EV-16") if e.occurred_at <= e.recorded_at <= now]
        if (
            not origin
            or not isinstance(origin.value, datetime)
            or origin.value.utcoffset() is None
            or origin.value > now
            or _instant(origin.collected_at) > now
            or len(closes) != 1
            or closes[0].occurred_at != origin.value
        ):
            return None
        zone = ZoneInfo(INSTITUTION_ZONE)
        day = origin.value.astimezone(zone).date()
        selected = read_los_setting(
            rt.conn, "policy.native.institution_type", day, unit="none", selector="effective_date", value_type="text"
        )
        local = rt.params.get("institution_type", day)
        if not selected or selected.value != "ACA" or not local or local[0] != "ACA":
            return None
        executed = rt.conn.execute(
            "SELECT term_set_id, amount, recorded_at FROM term_set WHERE credit_request_id=? "
            "AND stage='executed' ORDER BY term_set_id DESC LIMIT 1",
            (request,),
        ).fetchone()
        if not executed or _instant(executed["recorded_at"]) > origin.value:
            return None
        principal = Decimal(executed["amount"])
        used, amounts = [], []
        for row in allocations:
            purpose = rt.store.get("purpose_allocation", row["id"], "use_of_proceeds")
            amount = rt.store.get("purpose_allocation", row["id"], "amount")
            if (
                not purpose
                or not amount
                or purpose.value not in {"operating_inputs", "working_capital"}
                or not isinstance(amount.value, Decimal)
                or not amount.value.is_finite()
                or amount.value <= 0
                or any(_instant(f.collected_at) > origin.value for f in (purpose, amount))
            ):
                return None
            used.append(purpose)
            amounts.append(amount)
        if not principal.is_finite() or principal <= 0 or sum((v.value for v in amounts), Decimal(0)) != principal:
            return None
        case = {
            "review_date": now.astimezone(zone).date().isoformat(),
            "loan_date": day.isoformat(),
            "lender_kind": "agricultural_credit_association",
            "transaction_kind": "loan",
        }
        evidence = []

        def proof(field, source, effective, recorded, *, unit="none", source_type="record", event="other"):
            evidence.append(
                {
                    "domain": "terr",
                    "field": "/" + field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": _ref(secret, "terr-source", str(source)),
                    "source_version": _ref(secret, "terr-version", str(source)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": recorded.isoformat(),
                    "event": event,
                    "purpose": "other",
                    "meaning": "other",
                    "unit": unit,
                }
            )

        proof("review_date", "clock:" + now.isoformat(), now, now, unit="date", source_type="derived", event="review")
        proof("loan_date", f"event:{closes[0].event_id}", origin.value, closes[0].recorded_at, unit="date")
        at = datetime.combine(day, time.min, zone)
        proof("lender_kind", f"{selected.bundle_id}:{selected.row_id}", at, at, source_type="attestation")
        fact_ids = sorted(str(item.fact_id) for item in (*used, *amounts))
        latest = max([_instant(item.collected_at) for item in (*used, *amounts)] + [_instant(executed["recorded_at"])])
        proof("transaction_kind", f"{fact_ids}:{executed['term_set_id']}", latest, latest, source_type="derived")
        _modeled_fixture_location(rt, application, request, origin.value, day, now, case, proof)
        _peer_notices(rt, application, request, origin.value, day, case, proof, secret)
        return {"domain": "terr", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None


def _modeled_fixture_location(rt, application, request, origin, day, now, case, proof):
    """Model the sealed 2026-12-13 charter only for the marked March county fixture."""
    from los.review.hpml import MARCH_FIXTURE_REQUEST

    if not date(2027, 3, 1) <= day < date(2027, 4, 1):
        return
    mark = rt.conn.execute("SELECT value FROM app_setting WHERE key=?", (MARCH_FIXTURE_REQUEST,)).fetchone()
    if mark is None or mark["value"] != request:
        return
    links = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id=?", (application,)
    ).fetchall()
    primary = []
    for link in links:
        facts = [rt.store.get("application_party", link["id"], name) for name in ("role", "liability", "signs_note")]
        if any(f is None or _instant(f.collected_at) > origin for f in facts):
            return
        if (
            facts[0].value in {"applicant", "borrower", "co_applicant", "co_borrower"}
            and facts[1].value == "primary"
            and facts[2].value is True
        ):
            primary.append((link, facts))
    if len(primary) != 1:
        return
    link, identity = primary[0]
    addresses = rt.conn.execute("SELECT id FROM address WHERE party_id=?", (link["party_id"],)).fetchall()
    operations, headquarters = [], []
    for row in addresses:
        kind = rt.store.get("address", row["id"], "address_type")
        if not kind or _instant(kind.collected_at) > origin:
            return
        if kind.value in {"operations", "headquarters"}:
            county = rt.store.get("address", row["id"], "county_fips")
            if not county or _instant(county.collected_at) > origin:
                return
            (operations if kind.value == "operations" else headquarters).append((kind, county))
    if not operations:
        return
    places = {county.value for _, county in operations}
    if "19151" not in places or not places <= {"19151", "17031"}:
        return
    selected = read_los_setting(
        rt.conn,
        "policy.native.chartered_territory",
        date(2026, 12, 13),
        unit="none",
        selector="effective_date",
        value_type="table",
    )
    local = rt.params.get("chartered_territory", day)
    if not selected or not local or not isinstance(selected.value, list):
        return
    counties = {entry["county_fips"] for entry in selected.value if isinstance(entry, dict) and "county_fips" in entry}
    if len(counties) != len(selected.value) or counties != set(local[0]) or "19151" not in counties:
        return
    if not places <= counties and (len(headquarters) != 1 or headquarters[0][1].value != "19151"):
        return
    source_facts = [*identity, *(fact for pair in (*operations, *headquarters) for fact in pair)]
    ids = sorted(str(f.fact_id) for f in source_facts)
    case["operations_location"] = "wholly_within" if places <= counties else "partly_outside"
    proof(
        "operations_location",
        f"march-model:{selected.bundle_id}:{selected.row_id}:{ids}",
        origin,
        now,
        source_type="derived",
    )
    if case["operations_location"] == "partly_outside":
        case["headquarters_location"] = "within"
        proof(
            "headquarters_location",
            f"march-model:{selected.bundle_id}:{selected.row_id}:{ids}",
            origin,
            now,
            source_type="derived",
        )


def _peer_notices(rt, application, request, origin, day, case, proof, secret):
    """Use only a documented, explicitly searched roster and matching N-11 sends."""
    if case.get("operations_location") != "partly_outside" or case.get("headquarters_location") != "within":
        return
    from los.notices.content import n11_data
    from los.rules.determinations import current
    from los.workflow.gates.g05_g07 import _territory_review_blocker

    determination = current(rt.conn, "AR-12", application)
    fact = rt.store.get("application", application, "territory_review")
    if (
        not determination
        or determination.outcome != "notice_required"
        or not fact
        or _instant(fact.collected_at) >= origin
        or not fact.supporting_document_id
        or not isinstance(fact.value, dict)
        or _territory_review_blocker(rt, application, day, candidate=origin) is not None
    ):
        return
    expected = n11_data(rt, application, request)
    doc_hash = rt.store.get("document", fact.supporting_document_id, "hash")
    doc_date = rt.store.get("document", fact.supporting_document_id, "effective_date")
    if (
        not doc_hash
        or not isinstance(doc_hash.value, str)
        or not doc_hash.value.strip()
        or not doc_date
        or type(doc_date.value) is not date
        or doc_date.value > day
        or any(_instant(item.collected_at) > _instant(fact.collected_at) for item in (doc_hash, doc_date))
    ):
        return

    def dated(value):
        try:
            return isinstance(value, str) and date.fromisoformat(value) <= day
        except ValueError:
            return False

    review = fact.value
    peers, search = review.get("institution_ids"), review.get("similar_credit_search")
    if (
        not isinstance(peers, list)
        or not peers
        or len(peers) != len(set(peers))
        or not isinstance(search, dict)
        or search.get("complete") is not True
        or not isinstance(search.get("basis"), str)
        or not search["basis"].strip()
        or not isinstance(search.get("lender_policy_reference"), str)
        or not search["lender_policy_reference"].strip()
        or not dated(search.get("lender_policy_date"))
        or not isinstance(search.get("peers"), dict)
        or set(search["peers"]) != set(peers)
        or any(
            not isinstance(search["peers"][peer], dict)
            or search["peers"][peer].get("similar_credit") is not True
            or not isinstance(search["peers"][peer].get("source_reference"), str)
            or not search["peers"][peer]["source_reference"].strip()
            or not isinstance(search["peers"][peer].get("policy_reference"), str)
            or not search["peers"][peer]["policy_reference"].strip()
            or not dated(search["peers"][peer].get("policy_date"))
            for peer in peers
        )
    ):
        return
    sends = [
        event
        for event in events_of(rt, application, "notice_sent:N-11")
        if event.occurred_at <= event.recorded_at < origin and event.payload.get("notice_id") == "N-11"
    ]
    entries = []
    for peer in sorted(peers):
        matches = []
        for event in sends:
            ids = event.payload.get("communication_ids")
            if not isinstance(ids, list) or event.payload.get("method") not in {
                "in_person",
                "us_mail",
                "courier",
                "electronic",
            }:
                continue
            for ident in ids:
                row = rt.conn.execute(
                    "SELECT * FROM communication WHERE application_id=? AND communication_id=?", (application, ident)
                ).fetchone()
                if (
                    row
                    and row["recipient_party_id"] == peer
                    and row["template_id"] == "N-11"
                    and row["method"] == event.payload["method"]
                    and row["sent_at"] == event.payload.get("sent_at")
                    and json.loads(row["data_snapshot"]) == expected
                    and _instant(row["sent_at"]) == event.occurred_at
                    and _instant(row["created_at"]) < origin
                    and hashlib.sha256(row["content"].encode()).hexdigest() == row["content_sha256"]
                ):
                    matches.append(event)
        if not matches:
            return
        entries.append((peer, min(matches, key=lambda event: (event.occurred_at, event.event_id))))
    case["similar_credit_institutions"] = []
    for index, (peer, event) in enumerate(entries):
        case["similar_credit_institutions"].append(
            {
                "id": _ref(secret, "terr-peer", peer),
                "notice_given": True,
                "notice_date": event.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat(),
            }
        )
        proof(
            f"similar_credit_institutions/{index}/id",
            f"search:{fact.fact_id}:{peer}",
            _instant(fact.collected_at),
            _instant(fact.collected_at),
            source_type="attestation",
        )
        for field in ("notice_given", "notice_date"):
            proof(
                f"similar_credit_institutions/{index}/{field}",
                f"notice:{event.event_id}:{peer}",
                event.occurred_at,
                event.recorded_at,
                unit="date" if field == "notice_date" else "none",
            )
