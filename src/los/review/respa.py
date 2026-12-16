"""Project scoped mortgage source facts into RESPA without deciding coverage."""

from los.review.other import scoped_evidence
from los.review.snapshot import _ref


def mortgage_case(trid, hpml, request_ref, now, secret):
    """Reuse the actual six-item receipt, purpose and dwelling evidence."""
    if trid is None:
        return None
    source_case, source_evidence = trid
    source = source_case["case"]

    required = ["/review_date", "/application_received_date", "/closed_end"]
    if source.get("consumer_purpose") is True:
        required.append("/consumer_purpose")
    if (
        source.get("closed_end") is not True
        or not all(field in source for field in ("review_date", "application_received_date"))
        or not scoped_evidence(source_evidence, request_ref, required, "trid", now)
    ):
        return None
    case = {
        "case_id": request_ref,
        "review_date": source["review_date"],
        "application_date": source["application_received_date"],
        "home_equity_line": False,
    }
    mappings = {
        "/review_date": "/review_date",
        "/application_received_date": "/application_date",
        "/closed_end": "/home_equity_line",
    }
    if source.get("consumer_purpose") is True:
        case["primary_purpose"] = "consumer"
        mappings["/consumer_purpose"] = "/primary_purpose"
    evidence = [
        {**item, "domain": "respa", "field": mappings[item["field"]], "meaning": "other"}
        for item in source_evidence
        if item["field"] in mappings
    ]
    evidence.append(
        {
            "domain": "respa",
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
        }
    )
    if hpml is not None:
        hpml_case, hpml_evidence = hpml
        value = hpml_case["case"]
        required_hpml = []
        if (
            value.get("secured_by_principal_dwelling") is True
            and type(value.get("units")) is int
            and 1 <= value["units"] <= 4
        ):
            required_hpml.extend(("/secured_by_principal_dwelling", "/units"))
        if value.get("lien_position") in ("first", "subordinate"):
            required_hpml.append("/lien_position")
        if not scoped_evidence(hpml_evidence, request_ref, required_hpml, "hpml", now):
            value, hpml_evidence = {}, []
        if (
            value.get("secured_by_principal_dwelling") is True
            and type(value.get("units")) is int
            and 1 <= value["units"] <= 4
        ):
            case["property"] = {"residential": True}
            for field, origin in (("residential", "/secured_by_principal_dwelling"),):
                item = next(e for e in hpml_evidence if e["field"] == origin)
                evidence.append(
                    {**item, "domain": "respa", "field": "/property/" + field, "meaning": "other", "unit": "none"}
                )
        if value.get("lien_position") in ("first", "subordinate"):
            case["security"] = {"lien_position": value["lien_position"]}
            item = next(e for e in hpml_evidence if e["field"] == "/lien_position")
            evidence.append({**item, "domain": "respa", "field": "/security/lien_position", "meaning": "other"})
    return {"domain": "respa", "state": "ready", "case": case}, evidence
