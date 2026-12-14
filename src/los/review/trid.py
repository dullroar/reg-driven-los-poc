"""Map evidenced TRID timing for a single consummated request."""

import hashlib
import json
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref
from los.rules.ar04_trid_coverage import REAL_PROPERTY_TYPES
from los.workflow.events import TRID_ELEMENTS, events_of


def timing_case(rt, application, request, request_ref, now, secret):
    """Return only a provable single-request case; do not infer absent acts."""
    try:
        rows = lambda sql, args: rt.conn.execute(sql, args).fetchall()  # noqa: E731
        if len(rows("SELECT id FROM credit_request WHERE application_id=?", (application,))) != 1:
            return None
        links = rows("SELECT collateral_id FROM collateral_link WHERE credit_request_id=?", (request,))
        loans = rows("SELECT id FROM loan WHERE credit_request_id=?", (request,))
        if len(links) != 1 or len(loans) != 1:
            return None
        get = rt.store.get
        form = get("credit_request", request, "credit_form")
        collateral = get("collateral", links[0]["collateral_id"], "collateral_type")
        origin = get("loan", loans[0]["id"], "consummated_at")
        if not form or not collateral or not origin or form.value != "closed_end":
            return None
        if collateral.value not in REAL_PROPERTY_TYPES or not isinstance(origin.value, datetime):
            return None
        if origin.value.utcoffset() is None or origin.value > now:
            return None
        if _instant(origin.collected_at) > now or any(
            _instant(f.collected_at) > origin.value for f in (form, collateral)
        ):
            return None
        receipts = [e for e in events_of(rt, application, "EV-02") if e.occurred_at <= e.recorded_at <= now]
        seen = set()
        sixth = None
        for event in receipts:
            if event.payload.get("element") in TRID_ELEMENTS:
                seen.add(event.payload["element"])
            if len(seen) == len(TRID_ELEMENTS):
                sixth = event
                break
        completions = [e for e in events_of(rt, application, "EV-03") if e.occurred_at <= e.recorded_at <= now]
        closes = [e for e in events_of(rt, application, "EV-16") if e.occurred_at <= e.recorded_at <= now]
        if (
            sixth is None
            or len(completions) != 1
            or len(closes) != 1
            or completions[0].occurred_at != sixth.occurred_at
            or completions[0].payload.get("last_element") != sixth.payload.get("element")
            or closes[0].occurred_at != origin.value
            or sixth.occurred_at > origin.value
        ):
            return None
        zone = ZoneInfo(INSTITUTION_ZONE)
        day = lambda at: at.astimezone(zone).date().isoformat()  # noqa: E731
        case = {
            "closed_end": True,
            "secured_by_real_property_or_cooperative_unit": True,
            "application_received_date": day(sixth.occurred_at),
            "consummation_date": day(origin.value),
            "review_date": day(now),
        }
        evidence = []

        def proof(
            field, source, effective, recorded, *, source_type="record", event="other", meaning="other", unit="none"
        ):
            evidence.append(
                {
                    "domain": "trid",
                    "field": field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": _ref(secret, "trid-source", str(source)),
                    "source_version": _ref(secret, "trid-version", str(source)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": recorded.isoformat(),
                    "event": event,
                    "purpose": "other",
                    "meaning": meaning,
                    "unit": unit,
                }
            )

        proof("/closed_end", f"fact:{form.fact_id}", _instant(form.collected_at), _instant(form.collected_at))
        proof(
            "/secured_by_real_property_or_cooperative_unit",
            f"fact:{collateral.fact_id}",
            _instant(collateral.collected_at),
            _instant(collateral.collected_at),
            source_type="derived",
        )
        proof(
            "/application_received_date",
            f"event:{sixth.event_id}",
            sixth.occurred_at,
            sixth.recorded_at,
            event="receipt",
            meaning="application_receipt",
            unit="date",
        )
        proof(
            "/consummation_date",
            f"event:{closes[0].event_id}",
            closes[0].occurred_at,
            closes[0].recorded_at,
            event="consummation",
            unit="date",
        )
        proof("/review_date", f"clock:{now.isoformat()}", now, now, source_type="derived", event="review", unit="date")

        allocations = rows("SELECT id FROM purpose_allocation WHERE credit_request_id=?", (request,))
        executed = rows(
            "SELECT term_set_id, amount, recorded_at FROM term_set WHERE credit_request_id=? "
            "AND stage='executed' ORDER BY term_set_id DESC LIMIT 1",
            (request,),
        )
        if len(allocations) == 1 and len(executed) == 1:
            purpose = get("purpose_allocation", allocations[0]["id"], "purpose_class")
            amount = get("purpose_allocation", allocations[0]["id"], "amount")
            if (
                purpose
                and amount
                and purpose.value == "personal_family_household"
                and isinstance(amount.value, Decimal)
                and amount.value > 0
                and amount.value == Decimal(executed[0]["amount"])
                and all(_instant(f.collected_at) <= origin.value for f in (purpose, amount))
                and _instant(executed[0]["recorded_at"]) <= origin.value
            ):
                case["consumer_purpose"] = True
                at = max(
                    _instant(purpose.collected_at), _instant(amount.collected_at), _instant(executed[0]["recorded_at"])
                )
                proof(
                    "/consumer_purpose",
                    f"{purpose.fact_id}:{amount.fact_id}:{executed[0]['term_set_id']}",
                    at,
                    at,
                    source_type="derived",
                )
        _disclosures(rt, application, request, now, day, case, proof)
        return {"domain": "trid", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None


def _disclosures(rt, application, request, now, day, case, proof):
    methods = {
        "in_person": "in_person",
        "us_mail": "mail",
        "electronic": "electronic",
        "courier": "other_not_in_person",
    }
    for template, section, sent_type, receipt_type in (
        ("N-08-LE", "loan_estimate", "EV-05", "notice_received:N-08-LE"),
        ("N-08-CD", "closing_disclosure", "notice_sent:N-08-CD", "EV-14"),
    ):
        rows = rt.conn.execute(
            "SELECT communication_id, method, sent_at, received_at, receipt_basis, created_at, data_snapshot, "
            "content, content_sha256 FROM communication WHERE application_id=? AND template_id=? AND is_copy=0",
            (application, template),
        ).fetchall()
        # Revisions and unscoped history need independent lineage review.
        if len(rows) != 1:
            continue
        row = rows[0]
        try:
            sent, recorded = _instant(row["sent_at"]), _instant(row["created_at"])
            data = json.loads(row["data_snapshot"])
            if (
                not isinstance(data, dict)
                or data.get("credit_request_id") != request
                or not sent <= recorded <= now
                or row["method"] not in methods
                or hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]
            ):
                continue
            events = [
                e
                for e in events_of(rt, application, sent_type)
                if row["communication_id"] in e.payload.get("communication_ids", [])
                and e.occurred_at == sent
                and e.occurred_at <= e.recorded_at <= now
            ]
            if len(events) != 1:
                continue
            case[section] = {"delivery_date": day(sent), "delivery_method": methods[row["method"]]}
            for key in case[section]:
                proof(
                    f"/{section}/{key}",
                    f"communication:{row['communication_id']}",
                    sent,
                    recorded,
                    unit="date" if key == "delivery_date" else "none",
                )
            if row["received_at"] and row["receipt_basis"] == "actual":
                received = _instant(row["received_at"])
                receipt_events = [
                    e
                    for e in events_of(rt, application, receipt_type)
                    if e.payload.get("communication_id") == row["communication_id"]
                    and e.payload.get("notice_id") == template
                    and e.payload.get("receipt_basis") == "actual"
                    and isinstance(e.payload.get("receipt_note"), str)
                    and e.payload["receipt_note"].strip()
                    and e.payload.get("received_at") == row["received_at"]
                    and e.occurred_at == received
                    and e.occurred_at <= e.recorded_at <= now
                ]
                if len(receipt_events) == 1 and sent <= received <= now:
                    case[section]["receipt_date"] = day(received)
                    case[section]["receipt_evidence_documented"] = True
                    for key in ("receipt_date", "receipt_evidence_documented"):
                        proof(
                            f"/{section}/{key}",
                            f"event:{receipt_events[0].event_id}",
                            received,
                            receipt_events[0].recorded_at,
                            unit="date" if key == "receipt_date" else "none",
                        )
        except (KeyError, TypeError, ValueError):
            continue


def awaiting_consummation(rt, application, request, now):
    """Identify a complete six-item application that has no closing event or loan."""
    try:
        requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application,)).fetchall()
        loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id=?", (request,)).fetchall()
        if len(requests) != 1 or requests[0]["id"] != request or loans:
            return False
        if any(e.recorded_at <= now for e in events_of(rt, application, "EV-16")):
            return False
        seen = set()
        sixth = None
        for event in events_of(rt, application, "EV-02"):
            if not event.occurred_at <= event.recorded_at <= now:
                continue
            if event.payload.get("element") in TRID_ELEMENTS:
                seen.add(event.payload["element"])
            if len(seen) == len(TRID_ELEMENTS):
                sixth = event
                break
        completions = [e for e in events_of(rt, application, "EV-03") if e.occurred_at <= e.recorded_at <= now]
        return bool(
            sixth
            and len(completions) == 1
            and completions[0].occurred_at == sixth.occurred_at
            and completions[0].payload.get("last_element") == sixth.payload.get("element")
        )
    except (KeyError, TypeError, ValueError):
        return False
