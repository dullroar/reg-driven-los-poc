"""Shared source checks for independent review projections."""

from datetime import datetime


def scoped_evidence(evidence, request_ref, fields, domain, now):
    """Require one versioned source per selected field for this request and domain."""
    if not isinstance(evidence, list):
        return False
    if any(
        not isinstance(item, dict)
        or item.get("domain") != domain
        or item.get("request_ref") != request_ref
        or item.get("subject_ref") != request_ref
        for item in evidence
    ):
        return False
    for field in fields:
        found = [item for item in evidence if item.get("field") == field]
        if len(found) != 1 or not all(
            isinstance(found[0].get(name), str) and found[0][name] for name in ("source_ref", "source_version")
        ):
            return False
        try:
            effective = datetime.fromisoformat(found[0]["effective_at"].replace("Z", "+00:00"))
            recorded = datetime.fromisoformat(found[0]["recorded_at"].replace("Z", "+00:00"))
            if effective.utcoffset() is None or recorded.utcoffset() is None or not effective <= recorded <= now:
                return False
        except (KeyError, TypeError, ValueError, AttributeError):
            return False
    return True
