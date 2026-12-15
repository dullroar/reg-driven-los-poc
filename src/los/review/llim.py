"""Map dated lending-limit base without treating portfolio proxies as complete."""

from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref
from los.suite_data import read_los_setting
from los.workflow.events import events_of


def limit_case(rt, application, request, request_ref, now, secret):
    """Require the actual loan and the authenticated, matching dated base."""
    try:
        requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application,)).fetchall()
        loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id=?", (request,)).fetchall()
        if len(requests) != 1 or len(loans) != 1:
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
        day = origin.value.astimezone(zone).date()
        selected = read_los_setting(
            rt.conn, "policy.native.lending_limit_base", day, unit="USD", selector="event_date", value_type="decimal"
        )
        dated = read_los_setting(
            rt.conn,
            "policy.native.lending_limit_base_as_of",
            day,
            unit="none",
            selector="effective_date",
            value_type="text",
        )
        if selected is None or dated is None:
            return None
        base, base_date = selected, dated
        prior_month = day.replace(day=1) - timedelta(days=1)
        if (
            not isinstance(base.value, Decimal)
            or not base.value.is_finite()
            or base.value <= 0
            or base_date.value != prior_month.isoformat()
        ):
            return None
        native_base = rt.params.get("lending_limit_base", day)
        native_date = rt.params.get("lending_limit_base_as_of", day)
        if not native_base or not native_date or str(native_date[0]) != base_date.value:
            return None
        if native_base[0] != base.value:
            from los import suite_data

            selector = getattr(suite_data, "select_approved_local_parameter", None)
            if selector is not None:
                local = selector(rt.conn, name="lending_limit_base", as_of=day, baseline=base, observed_at=origin.value)
                if local.status == "local_unpublished" and local.value == native_base[0]:
                    return {"domain": "llim", "state": "stale", "reason": "stale"}, []
            return None
        case = {
            "review_date": now.astimezone(zone).date().isoformat(),
            "loan_date": day.isoformat(),
            "limit_base_amount": base.value,
            "limit_base_as_of_date": base_date.value,
        }
        evidence = []

        def proof(field, source, effective, recorded, *, unit="none", source_type="record", event="other"):
            evidence.append(
                {
                    "domain": "llim",
                    "field": "/" + field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": _ref(secret, "llim-source", str(source)),
                    "source_version": _ref(secret, "llim-version", str(source)),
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
        for field, policy, unit in (("limit_base_amount", base, "USD"), ("limit_base_as_of_date", base_date, "date")):
            proof(field, f"{policy.bundle_id}:{policy.key}:{policy.row_id}", at, at, unit=unit, source_type="authority")
        return {"domain": "llim", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None
