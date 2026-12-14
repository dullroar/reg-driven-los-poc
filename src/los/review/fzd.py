"""Map a single building's recorded flood facts at consummation."""

import hashlib
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.deadlines.flood_sibling_evidence import assess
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
        physical = current("structure", structures[0]["id"], "physical_building_id")
        building_id = physical.value if physical and physical.value else structures[0]["id"]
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
            receipts = {
                item.event_id: item
                for item in events_of(rt, application, "notice_received:N-06")
                if item.event_id > event.event_id
                and item.payload.get("communication_id") in event.payload["communication_ids"]
                and event.occurred_at <= item.occurred_at <= item.recorded_at <= origin.value
            }
            if receipts:
                assessment = assess(rt, application, request, building_id, "DL-27")
                receipt = receipts.get(assessment.evidence_event_id) if assessment.state == "met" else None
                if receipt is not None:
                    case["notice"]["borrower_receipt_retained"] = True
                    proof(
                        "/notice/borrower_receipt_retained",
                        f"event:{receipt.event_id}",
                        receipt.occurred_at,
                        receipt.recorded_at,
                    )

        # The contents schedule is a separate affirmative pledge, never a
        # deduction from the existence or absence of a policy.
        contents = current("credit_request", request, "flood_contents_collateral")

        def money(value):
            if isinstance(value, bool):
                return None
            try:
                result = Decimal(str(value))
                return (
                    result
                    if result.is_finite() and result >= 0 and result == result.quantize(Decimal("0.01"))
                    else None
                )
            except (InvalidOperation, ValueError, TypeError):
                return None

        if contents and isinstance(contents.value, dict):
            declared = contents.value
            if (
                declared.get("pledged") is True
                and declared.get("building_id") == building_id
                and isinstance(declared.get("reference"), str)
                and declared["reference"].strip()
                and (nfip := money(declared.get("nfip_limit"))) is not None
                and nfip > 0
                and (insurable := money(declared.get("insurable_value"))) is not None
                and insurable > 0
            ):
                add("collateral/personal_property", contents, True)
                add("insurance/personal_property_max_available_coverage", contents, min(nfip, insurable), unit="USD")
                policies = fetch("SELECT id FROM insurance_policy WHERE collateral_id=?", (link["collateral_id"],))
                scoped = []
                ambiguous = False
                for policy in policies:
                    ident = policy["id"]
                    coverage_type = current("insurance_policy", ident, "coverage_type")
                    if not coverage_type:
                        ambiguous = True
                        continue
                    if coverage_type.value != "flood":
                        continue
                    kind = current("insurance_policy", ident, "policy_kind")
                    target = current("insurance_policy", ident, "flood_contents_building_id")
                    amount = current("insurance_policy", ident, "contents_coverage")
                    start = current("insurance_policy", ident, "effective_date")
                    end = current("insurance_policy", ident, "expiry_date")
                    if (
                        kind
                        and kind.value == "nfip"
                        and target
                        and target.value == building_id
                        and amount
                        and money(amount.value) is not None
                        and start
                        and end
                        and type(start.value) is date
                        and type(end.value) is date
                        and start.value <= origin.value.astimezone(zone).date() <= end.value
                    ):
                        scoped.append((ident, amount))
                    else:
                        ambiguous = True
                if len(scoped) == 1 and not ambiguous:
                    ident, amount = scoped[0]
                    add("insurance/personal_property_coverage_amount", amount, money(amount.value), unit="USD")
                    allocation = current("insurance_policy", ident, "building_allocations")
                    limit = current("insurance_policy", ident, "building_coverage")
                    if (
                        allocation
                        and isinstance(allocation.value, dict)
                        and set(allocation.value) == {building_id}
                        and (allocated := money(allocation.value[building_id])) is not None
                        and limit
                        and (total := money(limit.value)) is not None
                        and allocated <= total
                    ):
                        add("insurance/coverage_amount", allocation, allocated, unit="USD")
        return {"domain": "fzd", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None
