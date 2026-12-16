"""Pure temporal assessment; source_verified must come from a trusted verifier, never a client field."""

from datetime import datetime, timedelta


def _valid(value):
    return isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None


def timing(evidence, *, initiation_days=30, firm_offer_days=60):
    if not isinstance(evidence, dict) or type(initiation_days) is not int or type(firm_offer_days) is not int:
        return "not_established"
    if initiation_days < 0 or firm_offer_days < 0:
        return "not_established"
    method = evidence.get("method")
    if method not in ("dmdc", "nationwide_cra"):
        return "not_a_safe_harbor_method"
    checked = evidence.get("checked_at")
    response = evidence.get("response_at")
    obligation = evidence.get("obligation_at")
    if not _valid(checked) or not _valid(response) or response < checked:
        return "not_established"
    if obligation is not None and not _valid(obligation):
        return "not_established"
    if method == "dmdc" and obligation is not None and checked > obligation:
        return "prohibited_historic_lookup"
    if obligation is not None and response > obligation:
        return "not_established"
    if evidence.get("source_verified") is not True or evidence.get("record_preserved") is not True:
        return "not_established"
    route = evidence.get("route")
    if route in ("initiation", "account_application", "processing"):
        start = evidence.get("initiation_at")
        if not _valid(start) or (obligation is not None and obligation < start):
            return "not_established"
        if start - timedelta(days=initiation_days) <= checked <= response <= start:
            return "eligible"
        if (
            route == "processing"
            and evidence.get("processing_evidence") is True
            and obligation is not None
            and start <= checked <= response <= obligation
        ):
            return "eligible"
        return "not_established"
    if route == "firm_offer":
        offered = evidence.get("offer_provided_at")
        returned = evidence.get("response_to_offer_at")
        if (
            _valid(offered)
            and _valid(returned)
            and evidence.get("offer_considered_status") is True
            and checked <= response <= offered <= returned <= offered + timedelta(days=firm_offer_days)
            and (obligation is None or returned <= obligation)
        ):
            return "eligible"
    return "not_established"


def qualifying_status(evidence, request_id, party_id):
    """Pure §232.5(b) result for a verified, retained record, never for a staff claim.

    The caller must authenticate the source, retained record, subject and each
    timestamp. Neither the demo bureau nor the staff input endpoint can do so.
    """
    if (
        not isinstance(evidence, dict)
        or not request_id
        or not party_id
        or evidence.get("request_id") != request_id
        or evidence.get("party_id") != party_id
        or not isinstance(evidence.get("source_document_id"), str)
        or not evidence["source_document_id"].strip()
    ):
        return "unknown", "not_established"
    finding = timing(evidence)
    result = evidence.get("result")
    if finding == "eligible" and result in ("covered", "not_covered"):
        return result, finding
    return "unknown", finding if finding != "eligible" else "not_established"
