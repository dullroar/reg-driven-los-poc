"""Project a proved residential mortgage exception without borrower status."""

from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref


def mortgage_case(trid, hpml, request_ref, now, secret):
    """Use only the same request's actual real-property, dwelling and lien evidence."""
    if trid is None or hpml is None:
        return None
    try:
        trid_slot, trid_evidence = trid
        hpml_slot, hpml_evidence = hpml
        if trid_slot.get("domain") != "trid" or trid_slot.get("state") != "ready":
            return None
        if hpml_slot.get("domain") != "hpml" or hpml_slot.get("state") != "ready":
            return None
        tc, hc = trid_slot["case"], hpml_slot["case"]
        if (
            tc.get("secured_by_real_property_or_cooperative_unit") is not True
            or hc.get("secured_by_principal_dwelling") is not True
            or type(hc.get("units")) is not int
            or not 1 <= hc["units"] <= 4
            or hc.get("lien_position") not in ("first", "subordinate")
        ):
            return None

        def one(records, domain, field):
            found = [item for item in records if item.get("domain") == domain and item.get("field") == field]
            if len(found) != 1:
                raise ValueError("missing or ambiguous source")
            item = found[0]
            if item.get("subject_ref") != request_ref or item.get("request_ref") != request_ref:
                raise ValueError("source scope mismatch")
            effective_at, recorded_at = _instant(item["effective_at"]), _instant(item["recorded_at"])
            if effective_at > recorded_at or recorded_at > now:
                raise ValueError("source chronology invalid")
            if not item.get("source_ref") or not item.get("source_version"):
                raise ValueError("source identity missing")
            return item

        sources = [
            one(trid_evidence, "trid", "/secured_by_real_property_or_cooperative_unit"),
            one(hpml_evidence, "hpml", "/secured_by_principal_dwelling"),
            one(hpml_evidence, "hpml", "/units"),
            one(hpml_evidence, "hpml", "/lien_position"),
        ]
        clock = one(trid_evidence, "trid", "/review_date")
        if (
            clock.get("event") != "review"
            or clock.get("unit") != "date"
            or tc.get("review_date") != now.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
            or _instant(clock["effective_at"]) != now
            or _instant(clock["recorded_at"]) != now
        ):
            return None
        effective = max(_instant(item["effective_at"]) for item in sources)
        recorded = max(_instant(item["recorded_at"]) for item in sources)
        identity = "|".join(item["source_ref"] + ":" + item["source_version"] for item in sources)
        evidence = [
            {**clock, "domain": "mla", "field": "/review_date", "meaning": "other"},
            {
                "domain": "mla",
                "field": "/case_id",
                "subject_ref": request_ref,
                "request_ref": request_ref,
                "source_type": "derived",
                "source_ref": _ref(secret, "request-id", request_ref),
                "source_version": _ref(secret, "request-id-version", request_ref),
                "effective_at": now.isoformat(),
                "recorded_at": now.isoformat(),
                "event": "other",
                "purpose": "other",
                "meaning": "other",
                "unit": "none",
            },
            {
                "domain": "mla",
                "field": "/secured_by_dwelling",
                "subject_ref": request_ref,
                "request_ref": request_ref,
                "source_type": "derived",
                "source_ref": _ref(secret, "mla-mortgage", identity),
                "source_version": _ref(secret, "mla-mortgage-version", identity),
                "effective_at": effective.isoformat(),
                "recorded_at": recorded.isoformat(),
                "event": "other",
                "purpose": "other",
                "meaning": "other",
                "unit": "none",
            },
        ]
        case = {"case_id": request_ref, "review_date": tc["review_date"], "secured_by_dwelling": True}
        return {"domain": "mla", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError):
        return None
