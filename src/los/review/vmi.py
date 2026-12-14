"""Project non-sensitive dwelling evidence without monitoring responses."""

from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant


def dwelling_case(mla, hpml, request_ref, now):
    """Reuse scoped residential evidence; leave monitoring applicability open."""
    if mla is None or hpml is None:
        return None
    try:
        mla_slot, mla_evidence = mla
        hpml_slot, hpml_evidence = hpml
        if any(slot.get("state") != "ready" for slot in (mla_slot, hpml_slot)):
            return None
        if mla_slot.get("domain") != "mla" or hpml_slot.get("domain") != "hpml":
            return None
        mc, hc = mla_slot["case"], hpml_slot["case"]
        if (
            mc.get("case_id") != request_ref
            or mc.get("secured_by_dwelling") is not True
            or hc.get("secured_by_principal_dwelling") is not True
            or type(hc.get("units")) is not int
            or not 1 <= hc["units"] <= 4
        ):
            return None

        def one(records, domain, field):
            found = [item for item in records if item.get("domain") == domain and item.get("field") == field]
            if len(found) != 1:
                raise ValueError("missing or ambiguous source")
            item = found[0]
            if item.get("subject_ref") != request_ref or item.get("request_ref") != request_ref:
                raise ValueError("source scope mismatch")
            effective, recorded = _instant(item["effective_at"]), _instant(item["recorded_at"])
            if effective > recorded or recorded > now:
                raise ValueError("source chronology invalid")
            if not item.get("source_ref") or not item.get("source_version"):
                raise ValueError("source identity missing")
            return item

        fields = (
            (mla_evidence, "mla", "/case_id", "/case_id"),
            (mla_evidence, "mla", "/review_date", "/evaluation_date"),
            (mla_evidence, "mla", "/secured_by_dwelling", "/secured_by_dwelling"),
            (hpml_evidence, "hpml", "/secured_by_principal_dwelling", "/principal_residence"),
            (hpml_evidence, "hpml", "/units", "/dwelling_units"),
        )
        evidence = [
            {**one(records, domain, source), "domain": "vmi", "field": target, "meaning": "other"}
            for records, domain, source, target in fields
        ]
        clock = next(item for item in evidence if item["field"] == "/evaluation_date")
        if (
            mc["review_date"] != now.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
            or clock.get("event") != "review"
            or clock.get("unit") != "date"
            or _instant(clock["effective_at"]) != now
            or _instant(clock["recorded_at"]) != now
        ):
            return None
        if next(item for item in evidence if item["field"] == "/dwelling_units").get("unit") != "count":
            return None
        case = {
            "case_id": request_ref,
            "evaluation_date": mc["review_date"],
            "secured_by_dwelling": True,
            "principal_residence": True,
            "dwelling_units": hc["units"],
        }
        return {"domain": "vmi", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError):
        return None
