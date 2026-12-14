"""Map a booked mortgage's original appraisal and decision-time evidence."""

import json
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref
from los.workflow.events import events_of


def valuation_case(rt, application, request, request_ref, now, secret, trid):
    """Use a single relied-on original evaluation and its immutable recorded version."""
    if trid is None or trid[0]["case"].get("secured_by_real_property_or_cooperative_unit") is not True:
        return None
    try:
        decisions = [event for event in events_of(rt, application, "EV-10") if event.occurred_at <= now]
        if len(decisions) != 1:
            return None
        decision = decisions[0]
        if (
            decision.payload.get("decision") != "approve"
            or decision.payload.get("approved_request_ids") != [request]
            or not decision.occurred_at <= decision.recorded_at <= now
        ):
            return None
        versions = rt.conn.execute(
            "SELECT vv.*, v.collateral_id FROM valuation_version vv JOIN valuation v ON v.id=vv.valuation_id "
            "JOIN collateral_link l ON l.collateral_id=v.collateral_id "
            "WHERE l.credit_request_id=? AND vv.application_id=?",
            (request, application),
        ).fetchall()
        if len(versions) != 1:
            return None
        version = versions[0]
        if version["materiality"] != "original" or json.loads(version["request_ids"]) != [request]:
            return None
        valuation = version["valuation_id"]
        relied_on = rt.store.get("valuation", valuation, "relied_on_for_decision")
        recorded = _instant(version["recorded_at"])
        if (
            not relied_on
            or relied_on.value is not True
            or not recorded <= _instant(relied_on.collected_at) <= decision.occurred_at
        ):
            return None
        facts = json.loads(version["facts_json"])
        kind = facts.get("valuation_kind")
        if kind not in ("appraisal", "valuation"):
            return None
        completion = [
            event
            for event in events_of(rt, application, "EV-08")
            if event.event_id == version["event_id"]
            and event.payload.get("valuation_id") == valuation
            and event.occurred_at <= event.recorded_at <= recorded
        ]
        if len(completion) != 1:
            return None
        approved = rt.conn.execute(
            "SELECT term_set_id, amount, recorded_at FROM term_set WHERE credit_request_id=? AND stage='approved'",
            (request,),
        ).fetchall()
        if len(approved) != 1 or _instant(approved[0]["recorded_at"]) > decision.occurred_at:
            return None
        principal = Decimal(approved[0]["amount"])
        if not principal.is_finite() or principal <= 0:
            return None
        day = decision.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        evaluation = {"kind": kind}
        collateral = {
            "id": _ref(secret, "cev-collateral", version["collateral_id"]),
            "kind": "real",
            "evaluation_in_file": True,
            "evaluation": evaluation,
        }
        case = {
            "transaction_date": day.isoformat(),
            "transaction_type": "new_loan",
            "transaction_value": principal,
            "property_taken_as_security_or_leased": True,
            "collateral": [collateral],
        }
        evidence = []

        def record(field, identity, effective, stored, unit="none", event="other"):
            evidence.append(
                {
                    "domain": "cev",
                    "field": field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": "record",
                    "source_ref": _ref(secret, "cev-source", str(identity)),
                    "source_version": _ref(secret, "cev-version", str(identity)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": stored.isoformat(),
                    "event": event,
                    "purpose": "other",
                    "meaning": "other",
                    "unit": unit,
                }
            )

        record("/transaction_date", decision.event_id, decision.occurred_at, decision.recorded_at, "date")
        record("/transaction_type", decision.event_id, decision.occurred_at, decision.recorded_at)
        amount_at = _instant(approved[0]["recorded_at"])
        record("/transaction_value", f"terms:{approved[0]['term_set_id']}", amount_at, amount_at, "USD")
        secured = next(item for item in trid[1] if item["field"] == "/secured_by_real_property_or_cooperative_unit")
        for field in ("/property_taken_as_security_or_leased", "/collateral/0/kind"):
            evidence.append({**secured, "domain": "cev", "field": field})
        for field in ("/collateral/0/id", "/collateral/0/evaluation_in_file", "/collateral/0/evaluation/kind"):
            record(field, f"valuation:{version['event_id']}", completion[0].occurred_at, recorded)
        if isinstance(facts.get("effective_date"), str) and date.fromisoformat(facts["effective_date"]) <= day:
            evaluation["value_date_stated"] = True
            record(
                "/collateral/0/evaluation/value_date_stated",
                f"valuation:{version['event_id']}",
                completion[0].occurred_at,
                recorded,
            )
        return {"domain": "cev", "state": "ready", "case": case}, evidence
    except (ArithmeticError, KeyError, StopIteration, TypeError, ValueError):
        return None
