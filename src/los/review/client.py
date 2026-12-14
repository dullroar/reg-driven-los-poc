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
        encoded = canonical(request)
        projected = any(
            item["domain"] == "hpml" and item["field"] == "/apor" and item["source_type"] == "derived"
            for item in request["evidence"]
        )
        raw = exchange(encoded, march_fixture=True) if projected else exchange(encoded)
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
        answer = {"availability": "available", "policy_alignment": "not_verified", "review": response}
        if projected:
            answer["scenario"] = "march-2027-synthetic"
        return answer
    except (SnapshotUnavailable, TransportError, ResponseError, OSError, ValueError):
        return {"availability": "unavailable", "policy_alignment": "not_verified"}
