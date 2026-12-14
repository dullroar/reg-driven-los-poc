"""Map a single building's recorded flood facts at consummation."""

import hashlib
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref
from los.workflow.events import events_of


def flood_case(rt, application, request, request_ref, now, secret):
    """Do not combine buildings or assume a missing determination or policy."""
    try:
        fetch = lambda sql, args: rt.conn.execute(sql, args).fetchall()  # noqa: E731
        if len(fetch("SELECT id FROM credit_request WHERE application_id=?", (application,))) != 1:
            return None
        links = fetch("SELECT id, collateral_id FROM collateral_link WHERE credit_request_id=?", (request,))
        loans = fetch("SELECT id FROM loan WHERE credit_request_id=?", (request,))
        if len(links) != 1 or len(loans) != 1:
            return None
        link = links[0]
        structures = fetch("SELECT id FROM structure WHERE collateral_id=?", (link["collateral_id"],))
        if len(structures) != 1:
            return None
        origin = rt.store.get("loan", loans[0]["id"], "consummated_at")
        closes = [e for e in events_of(rt, application, "EV-16") if e.occurred_at <= now and e.recorded_at <= now]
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
        case = {"transaction_type": "make", "transaction_date": origin.value.astimezone(zone).date().isoformat()}
        evidence = []

        def proof(field, source, effective, recorded, *, unit="none", source_type="record"):
            evidence.append(
                {
                    "domain": "fzd",
                    "field": field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": _ref(secret, "flood-source", str(source)),
                    "source_version": _ref(secret, "flood-version", str(source)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": recorded.isoformat(),
                    "event": "other",
                    "purpose": "other",
                    "meaning": "other",
                    "unit": unit,
                }
            )

        for field in ("transaction_type", "transaction_date"):
            proof(
                "/" + field,
                f"event:{closes[0].event_id}",
                origin.value,
                closes[0].recorded_at,
                unit="date" if field == "transaction_date" else "none",
            )

        def current(entity, ident, name):
            fact = rt.store.get(entity, ident, name)
            return fact if fact and _instant(fact.collected_at) <= origin.value else None

        def add(field, fact, value, unit="none"):
            target = case
            parts = field.split("/")
            for part in parts[:-1]:
                target = target.setdefault(part, {})
            target[parts[-1]] = value
            recorded = _instant(fact.collected_at)
            proof("/" + field, f"fact:{fact.fact_id}", recorded, recorded, unit=unit)

        kind = current("structure", structures[0]["id"], "structure_kind")
        if kind and kind.value in ("building", "mobile_home_permanent_foundation"):
            add("collateral/structure", kind, "building" if kind.value == "building" else "mobile_home")
        term = current("credit_request", request, "term_months")
        if term and type(term.value) is int and term.value > 0:
            add("term_months", term, term.value, unit="months")
        lien = current("collateral_link", link["id"], "lien_position")
        if lien and type(lien.value) is int and lien.value > 0:
            add("lien_position", lien, "first" if lien.value == 1 else "subordinate")
        forms = fetch("SELECT id FROM flood_determination WHERE collateral_id=?", (link["collateral_id"],))
        if len(forms) == 1:
            form = forms[0]["id"]
            scoped = rt.store.get("flood_determination", form, "structure_id")
            when = current("flood_determination", form, "determination_date")
            if (
                (not scoped or (_instant(scoped.collected_at) <= origin.value and scoped.value == structures[0]["id"]))
                and when
                and type(when.value) is date
                and when.value <= origin.value.astimezone(zone).date()
            ):
                add("determination/date", when, when.value.isoformat(), unit="date")
                sfha = current("flood_determination", form, "in_sfha")
                if sfha and sfha.value in ("Y", "N"):
                    add("sfha/in_sfha", sfha, sfha.value == "Y")
        # A notice is scoped by both its event and immutable communication; a
        # borrower send is not evidence of a servicer transmission or receipt.
        sends = []
        for event in events_of(rt, application, "notice_sent:N-06"):
            payload = getattr(event, "payload", {})
            ids = payload.get("communication_ids")
            if (
                payload.get("notice_id") != "N-06"
                or payload.get("credit_request_id") != request
                or not isinstance(ids, list)
                or not ids
                or not event.occurred_at <= event.recorded_at <= origin.value
            ):
                continue
            for ident in ids:
                rows = fetch(
                    "SELECT * FROM communication WHERE communication_id=? AND application_id=?", (ident, application)
                )
                if len(rows) != 1:
                    continue
                row = rows[0]
                data = json.loads(row["data_snapshot"])
                if not isinstance(data, dict):
                    continue
                buildings = data.get("flood_buildings", [])
                if (
                    row["template_id"] == "N-06"
                    and not row["is_copy"]
                    and row["method"] in {"in_person", "us_mail", "courier", "electronic"}
                    and row["method"] == payload.get("method")
                    and row["sent_at"] == payload.get("sent_at")
                    and _instant(row["sent_at"]) == event.occurred_at
                    and _instant(row["created_at"]) <= origin.value
                    and hashlib.sha256(row["content"].encode()).hexdigest() == row["content_sha256"]
                    and data.get("credit_request_id") == request
                    and isinstance(buildings, list)
                    and any(isinstance(b, dict) and b.get("structure_id") == structures[0]["id"] for b in buildings)
                ):
                    sends.append(event)
        if sends:
            event = min(sends, key=lambda item: (item.occurred_at, item.event_id))
            case["notice"] = {"borrower_date": event.occurred_at.astimezone(zone).date().isoformat()}
            proof("/notice/borrower_date", f"event:{event.event_id}", event.occurred_at, event.recorded_at, unit="date")
        return {"domain": "fzd", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None
