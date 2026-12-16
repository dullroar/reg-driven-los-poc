"""Map a booked mortgage and an optional locked, scoped HMDA spread."""

import json
import sqlite3
from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.other import scoped_evidence
from los.review.snapshot import _instant, _ref
from los.suite_data import read_los_setting
from los.workflow.events import events_of


def mortgage_case(rt, application, request, request_ref, now, secret, trid, hpml, brr):
    """Select actual action and pricing facts; never transmit a full register row."""
    if trid is None or hpml is None:
        return None
    try:
        if (
            "consummation_date" not in trid[0]["case"]
            or hpml[0]["case"].get("closed_end") is not True
            or hpml[0]["case"].get("secured_by_principal_dwelling") is not True
            or not scoped_evidence(trid[1], request_ref, ("/consummation_date",), "trid", now)
            or not scoped_evidence(
                hpml[1],
                request_ref,
                (
                    "/closed_end",
                    "/secured_by_principal_dwelling",
                    "/principal_obligation",
                    "/rate_set_date",
                    "/apr",
                    "/apor",
                    "/apor_reference/table_date",
                    "/apor_reference/product",
                    "/apor_reference/source",
                ),
                "hpml",
                now,
            )
        ):
            return None
        zone = ZoneInfo(INSTITUTION_ZONE)
        origin = rt.store.get("application", application, "action_taken")
        taken = rt.store.get("application", application, "action_taken_date")
        if (
            not origin
            or not taken
            or origin.value != "originated"
            or origin.source != "system_derived"
            or taken.source != "system_derived"
            or type(taken.value) is not date
            or _instant(origin.collected_at) > now
            or _instant(taken.collected_at) > now
        ):
            return None
        events = [
            e
            for e in events_of(rt, application, "state_changed")
            if e.payload.get("to") == "booked"
            and e.occurred_at.date() == taken.value
            and e.occurred_at <= e.recorded_at <= now
        ]
        if len(events) != 1:
            return None
        day = taken.value
        selected = read_los_setting(
            rt.conn,
            "policy.native.hmda_reporter_closed_end",
            day,
            unit="none",
            selector="effective_date",
            value_type="boolean",
        )
        local = rt.params.get("hmda_reporter_closed_end", day)
        if selected is None or selected.value is not True or not local or local[0] != "Y":
            return None
        mortgage = hpml[0]["case"]
        principal = mortgage["principal_obligation"]
        if (
            not isinstance(principal, Decimal)
            or not principal.is_finite()
            or principal != principal.to_integral_value()
        ):
            return None
        case = {
            "financial_institution": True,
            "credit_structure": "closed_end",
            "secured_by_dwelling": True,
            "amount": int(principal),
            "action_taken": "originated",
            "action_taken_date": day.isoformat(),
            "apr": mortgage["apr"],
            "apor": mortgage["apor"],
            "apor_reference": dict(mortgage["apor_reference"]),
        }
        mappings = {
            "/closed_end": "/credit_structure",
            "/secured_by_principal_dwelling": "/secured_by_dwelling",
            "/principal_obligation": "/amount",
            "/apr": "/apr",
            "/apor": "/apor",
            "/apor_reference/table_date": "/apor_reference/table_date",
            "/apor_reference/product": "/apor_reference/product",
            "/apor_reference/source": "/apor_reference/source",
        }
        evidence = [
            {**item, "domain": "hmda", "field": mappings[item["field"]], "meaning": "other"}
            for item in hpml[1]
            if item["field"] in mappings
        ]
        at = datetime.combine(day, time.min, zone)

        def proof(field, source, effective, recorded, *, unit="none", meaning="other", source_type="record"):
            evidence.append(
                {
                    "domain": "hmda",
                    "field": field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": _ref(secret, "hmda-source", str(source)),
                    "source_version": _ref(secret, "hmda-version", str(source)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": recorded.isoformat(),
                    "event": "other",
                    "purpose": "other",
                    "meaning": meaning,
                    "unit": unit,
                }
            )

        proof("/financial_institution", f"{selected.bundle_id}:{selected.row_id}", at, at, source_type="attestation")
        for field in ("action_taken", "action_taken_date"):
            proof(
                "/" + field,
                f"event:{events[0].event_id}",
                events[0].occurred_at,
                events[0].recorded_at,
                unit="date" if field.endswith("date") else "none",
            )
        if (
            brr is not None
            and "application_date" in brr[0]["case"]
            and scoped_evidence(brr[1], request_ref, ("/application_date",), "brr", now)
        ):
            case["application_date"] = brr[0]["case"]["application_date"]
            source = next(e for e in brr[1] if e["field"] == "/application_date")
            evidence.append({**source, "domain": "hmda", "field": "/application_date", "meaning": "other"})
        _locked_spread(rt, application, request, day, now, mortgage, case, proof)
        return {"domain": "hmda", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError, ArithmeticError, sqlite3.Error):
        return None


def _locked_spread(rt, application, request, day, now, mortgage, case, proof):
    """Read only FIG-59 and its lineage from a locked quarter, never the row body."""
    quarter = f"{day.year}Q{(day.month - 1) // 3 + 1}"
    try:
        rows = rt.conn.execute(
            """SELECT r.built_at, q.locked_at,
                  json_extract(r."row", '$.action_date') AS action_date,
                  json_extract(r."row", '$.fig_values."59"[0]') AS spread,
                  json_extract(l.sources, '$."fig:59"') AS lineage
           FROM hmda_register_row r JOIN hmda_register_lineage l
             ON l.credit_request_id=r.credit_request_id AND l.quarter=r.quarter
           JOIN hmda_quarter_lock q ON q.quarter=r.quarter
           WHERE r.application_id=? AND r.credit_request_id=? AND r.quarter=?""",
            (application, request, quarter),
        ).fetchall()
    except sqlite3.Error:
        return
    if len(rows) != 1:
        return
    row = rows[0]
    try:
        built, locked = _instant(row["built_at"]), _instant(row["locked_at"])
        if row["action_date"] != day.isoformat() or not built <= locked <= now or not isinstance(row["spread"], str):
            return
        spread = Decimal(row["spread"])
        if not spread.is_finite() or spread != mortgage["apr"] - mortgage["apor"]:
            return
        prices = rt.conn.execute("SELECT id FROM pricing_terms WHERE credit_request_id=?", (request,)).fetchall()
        if len(prices) != 1:
            return
        observed = rt.store.get("pricing_terms", prices[0]["id"], "rate_spread")
        if (
            not observed
            or observed.source != "system_derived"
            or observed.value != spread
            or _instant(observed.collected_at) > built
        ):
            return
        price_id = prices[0]["id"]
        pricing = {
            name: rt.store.get("pricing_terms", price_id, name)
            for name in ("apr", "apor", "apor_table_date", "apor_term_used", "rate_set_date", "rate_type")
        }
        if (
            any(
                fact is None or _instant(fact.collected_at) > _instant(observed.collected_at)
                for fact in pricing.values()
            )
            or pricing["apr"].value != mortgage["apr"]
            or pricing["apor"].value != mortgage["apor"]
            or pricing["apor_table_date"].value.isoformat() != mortgage["apor_reference"]["table_date"]
            or pricing["apor_term_used"].value != 30
            or pricing["rate_type"].value != "fixed"
            or pricing["rate_set_date"].value.isoformat() != mortgage["rate_set_date"]
        ):
            return
        sources = json.loads(row["lineage"])
        if not isinstance(sources, list) or {"kind": "fact", "id": observed.fact_id} not in sources:
            return
        case["reported_rate_spread"] = spread
        proof(
            "/reported_rate_spread",
            f"locked:{quarter}:{row['built_at']}:{observed.fact_id}",
            locked,
            locked,
            unit="percentage_points",
            meaning="rate_spread",
        )
    except (AttributeError, KeyError, TypeError, ValueError, ArithmeticError):
        return
