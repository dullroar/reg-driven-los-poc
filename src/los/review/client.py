"""Call the local reviewer and reject stale or unverified output."""

from los.review.contract import ResponseError, canonical, validate_response
from los.review.snapshot import SnapshotUnavailable, snapshot
from los.review.transport import TransportError, exchange


def review(rt, application_id: str, request_id: str, role: str) -> dict:
    """Return a limited result if the helper or its trusted input is unavailable."""
    try:
        version = rt.conn.execute("PRAGMA data_version").fetchone()[0]
        changes = rt.conn.total_changes
        request = snapshot(rt, application_id, request_id, role)
        raw = exchange(canonical(request))
        response = validate_response(
            raw, request, expected_bundle=request["bundle_digest"], expected_config=request["config_digest"]
        )
        if rt.conn.execute("PRAGMA data_version").fetchone()[0] != version or rt.conn.total_changes != changes:
            return {"availability": "stale", "policy_alignment": "not_verified"}
        # This rechecks the release and the selected facts with the same cutoff.
        from datetime import datetime

        current = snapshot(rt, application_id, request_id, role, as_of=datetime.fromisoformat(request["as_of"]))
        if current["input_digest"] != request["input_digest"]:
            return {"availability": "stale", "policy_alignment": "not_verified"}
        return {"availability": "available", "policy_alignment": "not_verified", "review": response}
    except (SnapshotUnavailable, TransportError, ResponseError, OSError, ValueError):
        return {"availability": "unavailable", "policy_alignment": "not_verified"}
