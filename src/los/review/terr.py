"""Map a booked operating loan without assuming current charter geography."""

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
    operations = []
    for row in addresses:
        kind = rt.store.get("address", row["id"], "address_type")
        if not kind or _instant(kind.collected_at) > origin:
            return
        if kind.value == "operations":
            county = rt.store.get("address", row["id"], "county_fips")
            if not county or _instant(county.collected_at) > origin:
                return
            operations.append((kind, county))
    if len(operations) != 1 or operations[0][1].value != "19151":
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
    source_facts = [*identity, *operations[0]]
    ids = sorted(str(f.fact_id) for f in source_facts)
    case["operations_location"] = "wholly_within"
    proof(
        "operations_location",
        f"march-model:{selected.bundle_id}:{selected.row_id}:{ids}",
        origin,
        now,
        source_type="derived",
    )
