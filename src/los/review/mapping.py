"""Describe known review-wire limits without adding facts to the wire."""


def wire_limits(request: dict) -> list[dict]:
    """Return role-neutral limits for mapped cases on the sealed 1.1 wire."""
    if request.get("version") != "1.1":
        return []
    if not any(case.get("domain") == "ybs" and case.get("state") == "ready" for case in request["cases"]):
        return []
    return [{"domain": "ybs", "field": "date_of_birth_or_age", "state": "withheld", "reason": "wire_scope_limit"}]
