"""Project scoped action and mortgage facts without exposing credit reports."""

from los.review.snapshot import _ref


def action_case(ecoa, eligibility, trid, request_ref, now, secret):
    """Do not infer use of a report, scores, notice content or adverse basis."""
    if ecoa is None:
        return None
    action, source_evidence = ecoa
    source = action["case"]
    case = {
        "case_id": request_ref,
        "review_date": source["review_date"],
        "decision_date": source["decision_date"],
        "action": source["decision_type"],
    }
    mappings = {"/review_date": "/review_date", "/decision_date": "/decision_date", "/decision_type": "/action"}
    notice = source.get("notice") if source["decision_type"] == "denied" else source.get("counteroffer")
    notice_date = "date" if source["decision_type"] == "denied" else "notice_date"
    notice_path = "/notice/date" if source["decision_type"] == "denied" else "/counteroffer/notice_date"
    if notice and notice_date in notice:
        case["action_communicated_date"] = notice[notice_date]
        mappings[notice_path] = "/action_communicated_date"
    evidence = [
        {**item, "domain": "fcra", "field": mappings[item["field"]], "meaning": "other"}
        for item in source_evidence
        if item["field"] in mappings
    ]
    evidence.append(
        {
            "domain": "fcra",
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
    if eligibility is not None:
        eligibility_case, eligibility_evidence = eligibility
        if eligibility_case["case"].get("borrower_type") == "individual":
            case["applicant_is_consumer"] = True
            item = next(e for e in eligibility_evidence if e["field"] == "/borrower_type")
            evidence.append({**item, "domain": "fcra", "field": "/applicant_is_consumer", "meaning": "other"})
    if trid is not None:
        trid_case, trid_evidence = trid
        facts = trid_case["case"]
        case["credit_type"] = "closed_end"
        mappings = {"/closed_end": "/credit_type", "/consummation_date": "/consummation_date"}
        case["consummation_date"] = facts["consummation_date"]
        if facts.get("consumer_purpose") is True:
            case["primary_purpose"] = "consumer"
            mappings["/consumer_purpose"] = "/primary_purpose"
        evidence.extend(
            {**item, "domain": "fcra", "field": mappings[item["field"]], "meaning": "other"}
            for item in trid_evidence
            if item["field"] in mappings
        )
    return {"domain": "fcra", "state": "ready", "case": case}, evidence
