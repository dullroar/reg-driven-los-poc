"""Project the already scoped mortgage evidence into ATR without deciding coverage."""

from los.review.snapshot import _ref


def mortgage_case(trid, hpml, request_ref, now, secret):
    """Share only facts whose scope is established by the TRID and HPML mappers."""
    if trid is None:
        return None
    trid_case, trid_evidence = trid
    source = trid_case["case"]

    def scoped(evidence, fields, domain):
        if any(item.get("request_ref") != request_ref or item.get("domain") != domain for item in evidence):
            return False
        for field in fields:
            matches = [item for item in evidence if item.get("field") == field]
            if len(matches) != 1 or not all(
                isinstance(matches[0].get(name), str) and matches[0][name] for name in ("source_ref", "source_version")
            ):
                return False
        return True

    required = ["/review_date", "/consummation_date", "/closed_end"]
    if source.get("consumer_purpose") is True:
        required.append("/consumer_purpose")
    if (
        source.get("closed_end") is not True
        or not all(field in source for field in ("review_date", "consummation_date"))
        or not scoped(trid_evidence, required, "trid")
    ):
        return None
    case = {
        "case_id": request_ref,
        "review_date": source["review_date"],
        "consummation_date": source["consummation_date"],
        "is_home_equity_line_of_credit": False,
    }
    mappings = {
        "/review_date": "/review_date",
        "/consummation_date": "/consummation_date",
        "/closed_end": "/is_home_equity_line_of_credit",
    }
    if source.get("consumer_purpose") is True:
        case["primary_purpose"] = "consumer"
        mappings["/consumer_purpose"] = "/primary_purpose"
    evidence = [
        {**item, "domain": "atr", "field": mappings[item["field"]], "meaning": "other"}
        for item in trid_evidence
        if item["field"] in mappings
    ]
    evidence.append(
        {
            "domain": "atr",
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
        required_hpml = [
            "/" + field
            for field in ("secured_by_principal_dwelling", "apr", "apor")
            if field in hpml_case["case"]
            and (field != "secured_by_principal_dwelling" or hpml_case["case"][field] is True)
        ]
        if not scoped(hpml_evidence, required_hpml, "hpml"):
            hpml_case, hpml_evidence = {"case": {}}, []
        if hpml_case["case"].get("secured_by_principal_dwelling") is True:
            case["secured_by_dwelling"] = True
            proof = next(item for item in hpml_evidence if item["field"] == "/secured_by_principal_dwelling")
            evidence.append({**proof, "domain": "atr", "field": "/secured_by_dwelling", "meaning": "other"})
        for field in ("apr", "apor"):
            if field in hpml_case["case"]:
                case[field] = hpml_case["case"][field]
                proof = next(item for item in hpml_evidence if item["field"] == "/" + field)
                evidence.append({**proof, "domain": "atr", "meaning": "other"})
    return {"domain": "atr", "state": "ready", "case": case}, evidence
