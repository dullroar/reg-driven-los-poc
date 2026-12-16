"""Map the actual booked facility and its sole recorded collateral type."""

from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref
from los.workflow.events import events_of


def facility_case(rt, application, request, request_ref, now, secret):
    """Leave project, appraisal, ADC and reclassification facts unresolved."""
    try:
        requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application,)).fetchall()
        loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id=?", (request,)).fetchall()
        links = rt.conn.execute(
            "SELECT collateral_id FROM collateral_link WHERE credit_request_id=?", (request,)
        ).fetchall()
        if len(requests) != 1 or requests[0]["id"] != request or len(loans) != 1 or len(links) != 1:
            return None
        origin = rt.store.get("loan", loans[0]["id"], "consummated_at")
        collateral = rt.store.get("collateral", links[0]["collateral_id"], "collateral_type")
        closes = [e for e in events_of(rt, application, "EV-16") if e.occurred_at <= e.recorded_at <= now]
        if (
            not origin
            or not isinstance(origin.value, datetime)
            or origin.value.utcoffset() is None
            or origin.value > now
            or _instant(origin.collected_at) > now
            or len(closes) != 1
            or closes[0].occurred_at != origin.value
            or not collateral
            or _instant(collateral.collected_at) > origin.value
            or collateral.value not in {"crops", "dwelling_1_4"}
        ):
            return None
        executed = rt.conn.execute(
            "SELECT term_set_id, amount, recorded_at FROM term_set WHERE credit_request_id=? "
            "AND stage='executed' ORDER BY term_set_id DESC LIMIT 1",
            (request,),
        ).fetchone()
        if not executed or _instant(executed["recorded_at"]) > origin.value:
            return None
        amount = Decimal(executed["amount"])
        if not amount.is_finite() or amount <= 0 or amount != amount.to_integral_value():
            return None
        day = origin.value.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
        case = {"loan_date": day, "credit_facility_amount": int(amount)}
        if collateral.value == "dwelling_1_4":
            case["secured_by_land_or_improved_real_property"] = True
        evidence = []

        def proof(field, source, effective, recorded, *, unit="none", source_type="record"):
            evidence.append(
                {
                    "domain": "hvcre",
                    "field": "/" + field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": _ref(secret, "hvcre-source", str(source)),
                    "source_version": _ref(secret, "hvcre-version", str(source)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": recorded.isoformat(),
                    "event": "other",
                    "purpose": "other",
                    "meaning": "other",
                    "unit": unit,
                }
            )

        proof("loan_date", f"event:{closes[0].event_id}", origin.value, closes[0].recorded_at, unit="date")
        term_at = _instant(executed["recorded_at"])
        proof("credit_facility_amount", f"term:{executed['term_set_id']}", term_at, term_at, unit="USD")
        fact_at = _instant(collateral.collected_at)
        if collateral.value == "dwelling_1_4":
            proof(
                "secured_by_land_or_improved_real_property",
                f"fact:{collateral.fact_id}",
                fact_at,
                fact_at,
                source_type="derived",
            )
        return {"domain": "hvcre", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None
