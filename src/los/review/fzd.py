"""Map a single building's recorded flood facts at consummation."""

import hashlib
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.deadlines.flood_sibling_evidence import assess
from los.review.snapshot import _instant, _ref
from los.suite_data import read_los_setting, verify_release
from los.workflow.events import events_of


def _released_nfip_cap(rt, request, day, units):
    """Read one released NFIP maximum, or the marked synthetic March projection."""
    key = "fzd.nfip.regular_program_maxima"
    selected = read_los_setting(rt.conn, key, day, unit="none", selector="event_date", value_type="table")
    synthetic = False
    if selected is None and date(2027, 3, 1) <= day < date(2027, 4, 1):
        from los.review.hpml import MARCH_FIXTURE_REQUEST

        marked = rt.conn.execute("SELECT value FROM app_setting WHERE key=?", (MARCH_FIXTURE_REQUEST,)).fetchone()
        if not marked or marked["value"] != request:
            return None
        selected = read_los_setting(
            rt.conn, key, date(2026, 12, 10), unit="none", selector="event_date", value_type="table"
        )
        if not selected:
            return None
        root = Path(__file__).resolve().parents[3]
        lock = verify_release(root)
        manifest = json.loads((root / "suite_data/manifest.json").read_bytes())
        relative = "projections/march-2027-synthetic.json"
        entries = [item for item in manifest["core"]["files"] if item["path"] == relative]
        raw = (root / "suite_data" / relative).read_bytes()
        if (
            len(entries) != 1
            or entries[0]["bytes"] != len(raw)
            or entries[0]["sha256"] != hashlib.sha256(raw).hexdigest()
            or lock["bundle_id"] != selected.bundle_id
        ):
            return None
        scenario = json.loads(raw)
        pointer = "/0/maximum_usd" if units == 1 else "/1/maximum_usd"
        rows = [item for item in scenario["rows"] if item["key"] == key and item["value_pointer"] == pointer]
        if (
            scenario.get("scenario_id") != "march-2027-synthetic"
            or scenario.get("status") != "synthetic_assumption"
            or not scenario["start"] <= day.isoformat() < scenario["end"]
            or len(rows) != 1
        ):
            return None
        projected = rows[0]
        if (
            projected.get("source_row_id") != selected.row_id
            or projected.get("source_start") != selected.start
            or projected.get("source_end") != selected.end
            or projected.get("source_reference") != selected.source
            or projected.get("selector") != "event_date"
            or projected.get("scope") != "nfip_regular_program"
            or projected.get("unit") != "none"
            or "los" not in projected.get("consumers", [])
        ):
            return None
        synthetic = True
    if selected is None or type(units) is not int or not 1 <= units <= 4 or not isinstance(selected.value, list):
        return None
    property_type = "single_family" if units == 1 else "two_to_four_family"
    matches = [
        item
        for item in selected.value
        if isinstance(item, dict) and item.get("coverage") == "building" and item.get("property") == property_type
    ]
    if len(matches) != 1:
        return None
    amount = Decimal(matches[0]["maximum_usd"])
    if not amount.is_finite() or amount <= 0 or (synthetic and projected["value"] != str(amount)):
        return None
    return amount, selected, synthetic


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

        # The original balance is a separate fact from the current loan balance.
        # A single executed term set is the only supported source at closing.
        executed = fetch(
            "SELECT term_set_id, amount, recorded_at, recorded_by FROM term_set "
            "WHERE credit_request_id=? AND stage='executed'",
            (request,),
        )
        if len(executed) == 1:
            term = executed[0]
            try:
                amount = Decimal(term["amount"])
                term_at = _instant(term["recorded_at"])
                close = closes[0]
                if (
                    amount.is_finite()
                    and amount > 0
                    and term_at <= origin.value
                    and bool(term["recorded_by"])
                    and origin.source == "system_derived"
                    and origin.collected_by == close.recorded_by
                    and close.payload.get("consummation_date") == origin.value.astimezone(zone).date().isoformat()
                    and close.occurred_at <= close.recorded_at <= now
                ):
                    case["original_principal_balance"] = amount
                    proof(
                        "/original_principal_balance",
                        f"term:{term['term_set_id']}",
                        term_at,
                        term_at,
                        unit="USD",
                    )
            except (InvalidOperation, TypeError, ValueError, KeyError, AttributeError):
                pass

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
                community = current("flood_determination", form, "community_participates")
                if (
                    community
                    and community.value in ("Y", "N")
                    and _instant(community.collected_at).astimezone(zone).date() == when.value
                ):
                    add("sfha/flood_insurance_available", community, community.value == "Y")
                completed = [
                    event
                    for event in events_of(rt, application, "flood_determination_completed")
                    if getattr(event, "payload", {}).get("credit_request_id") == request
                    and event.payload.get("physical_building_id") == building_id
                    and event.payload.get("flood_determination_id") == form
                    and event.occurred_at <= event.recorded_at <= origin.value
                ]
                if completed:
                    from los.deadlines.flood_duties import active_duties

                    duties = [
                        d
                        for d in active_duties(rt, application)
                        if d.rule_id == "DL-26" and d.request_id == request and d.building_id == building_id
                    ]
                    if len(duties) == 1:
                        duty = duties[0]
                        doc = current("flood_determination", form, "sfhdf_document_id")
                        doc_kind = current("document", doc.value, "document_type") if doc else None
                        matches = [
                            event
                            for event in completed
                            if doc
                            and doc_kind
                            and doc_kind.value == "flood_determination_form"
                            and sfha
                            and scoped
                            and event.payload.get("deadline_rule_id") == "DL-26"
                            and event.payload.get("subject_id") == request
                            and event.payload.get("trigger_event_id") == duty.trigger.event_id
                            and event.payload.get("evidence_document_id") == doc.value
                            and event.evidence_document_ids == (doc.value,)
                            and event.payload.get("sfhdf_fact_id") == doc.fact_id
                            and event.payload.get("zone_fact_id") == sfha.fact_id
                            and event.payload.get("structure_fact_id") == scoped.fact_id
                            and event.payload.get("document_type_fact_id") == doc_kind.fact_id
                        ]
                        if len(matches) == 1:
                            case["determination"]["completed"] = True
                            proof(
                                "/determination/completed",
                                f"event:{matches[0].event_id}",
                                matches[0].occurred_at,
                                matches[0].recorded_at,
                            )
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

        if case.get("sfha", {}).get("in_sfha") is True and case["sfha"].get("flood_insurance_available") is True:
            residential = current("structure", structures[0]["id"], "residential_use")
            units = current("structure", structures[0]["id"], "residential_units") or current(
                "collateral", link["collateral_id"], "residential_units"
            )
            insured = current("structure", structures[0]["id"], "insurable_value")
            if (
                kind
                and kind.value == "building"
                and residential
                and residential.value == "Y"
                and units
                and type(units.value) is int
                and 1 <= units.value <= 4
                and insured
                and money(insured.value) is not None
                and money(insured.value) > 0
            ):
                cap = _released_nfip_cap(rt, request, origin.value.astimezone(zone).date(), units.value)
                if cap is not None:
                    maximum, source, synthetic = cap
                    case.setdefault("insurance", {})["max_available_coverage"] = min(maximum, money(insured.value))
                    identity = (
                        f"{source.bundle_id}:{source.row_id}:{units.fact_id}:"
                        f"{insured.fact_id}:{residential.fact_id}:{synthetic}"
                    )
                    proof(
                        "/insurance/max_available_coverage",
                        identity,
                        origin.value,
                        origin.value,
                        unit="USD",
                        source_type="derived",
                    )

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
        if case.get("sfha", {}).get("in_sfha") is True and case["sfha"].get("flood_insurance_available") is True:
            from los.deadlines.flood_duties import active_duties

            duties = [
                d
                for d in active_duties(rt, application)
                if d.rule_id == "DL-28" and d.request_id == request and d.building_id == building_id
            ]
            if len(duties) == 1:
                duty = duties[0]
                assessment = assess(
                    rt,
                    application,
                    request,
                    building_id,
                    "DL-28",
                    epoch_id=duty.epoch_id,
                    trigger_event_id=duty.trigger.event_id,
                )
                policy_events = [
                    e
                    for e in events_of(rt, application, "flood_insurance_in_force")
                    if e.event_id == assessment.evidence_event_id and e.occurred_at <= e.recorded_at <= origin.value
                ]
                policies = fetch("SELECT id FROM insurance_policy WHERE collateral_id=?", (link["collateral_id"],))
                active = []
                ambiguous = False
                for policy in policies:
                    ident = policy["id"]
                    coverage = current("insurance_policy", ident, "coverage_type")
                    if not coverage:
                        ambiguous = True
                        continue
                    if coverage.value != "flood":
                        continue
                    category = current("insurance_policy", ident, "policy_kind")
                    start = current("insurance_policy", ident, "effective_date")
                    end = current("insurance_policy", ident, "expiry_date")
                    amount = current("insurance_policy", ident, "building_coverage")
                    allocation = current("insurance_policy", ident, "building_allocations")
                    if (
                        not category
                        or category.value != "nfip"
                        or not start
                        or type(start.value) is not date
                        or not end
                        or type(end.value) is not date
                        or not start.value <= origin.value.astimezone(zone).date() <= end.value
                        or not amount
                        or money(amount.value) is None
                    ):
                        ambiguous = True
                        continue
                    if allocation is None:
                        covered = money(amount.value)
                        amount_fact = amount
                    elif (
                        isinstance(allocation.value, dict)
                        and set(allocation.value) == {building_id}
                        and money(allocation.value[building_id]) is not None
                        and money(allocation.value[building_id]) <= money(amount.value)
                    ):
                        covered, amount_fact = money(allocation.value[building_id]), allocation
                    else:
                        ambiguous = True
                        continue
                    active.append((category, start, end, amount_fact, covered))
                if assessment.state == "met" and len(policy_events) == 1 and len(active) == 1 and not ambiguous:
                    category, start, end, amount_fact, covered = active[0]
                    event = policy_events[0]
                    add("insurance/type", category, "nfip")
                    add("insurance/effective_date", start, start.value.isoformat(), unit="date")
                    add("insurance/expiration_date", end, end.value.isoformat(), unit="date")
                    if "coverage_amount" not in case.get("insurance", {}):
                        add("insurance/coverage_amount", amount_fact, covered, unit="USD")
                    case.setdefault("insurance", {})["in_force"] = True
                    proof(
                        "/insurance/in_force",
                        f"event:{event.event_id}:{assessment.fingerprint}",
                        event.occurred_at,
                        event.recorded_at,
                    )
        return {"domain": "fzd", "state": "ready", "case": case}, evidence
    except (OSError, KeyError, TypeError, ValueError, ArithmeticError):
        return None
