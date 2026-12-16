"""Call the local reviewer and reject stale or unverified output."""

from datetime import datetime

from los.review.contract import ResponseError, canonical, validate_response
from los.review.hpml import MARCH_FIXTURE_REQUEST
from los.review.mapping import wire_limits
from los.review.snapshot import SnapshotUnavailable, snapshot
from los.review.transport import TransportError, exchange


def review(rt, application_id: str, request_id: str, role: str) -> dict:
    """Return a limited result if the helper or its trusted input is unavailable."""
    try:
        version = rt.conn.execute("PRAGMA data_version").fetchone()[0]
        changes = rt.conn.total_changes
        request = snapshot(rt, application_id, request_id, role)
        encoded = canonical(request)
        marker = rt.conn.execute("SELECT value FROM app_setting WHERE key=?", (MARCH_FIXTURE_REQUEST,)).fetchone()
        cutoff = datetime.fromisoformat(request["as_of"])
        synthetic = marker is not None and marker["value"] == request_id and (cutoff.year, cutoff.month) == (2027, 3)
        raw = exchange(encoded, march_fixture=True) if synthetic else exchange(encoded)
        response = validate_response(
            raw, request, expected_bundle=request["bundle_digest"], expected_config=request["config_digest"]
        )
        if rt.conn.execute("PRAGMA data_version").fetchone()[0] != version or rt.conn.total_changes != changes:
            return {"availability": "stale", "policy_alignment": "not_verified"}
        # This rechecks the release and the selected facts with the same cutoff.
        current = snapshot(rt, application_id, request_id, role, as_of=cutoff)
        if current["input_digest"] != request["input_digest"]:
            return {"availability": "stale", "policy_alignment": "not_verified"}
        llim_held = any(
            case.get("domain") == "llim" and case.get("state") == "stale" and case.get("reason") == "stale"
            for case in request["cases"]
        )
        answer = {
            "availability": "available",
            "policy_alignment": "mismatch" if llim_held else "not_verified",
            "review": response,
        }
        limits = wire_limits(request)
        if limits:
            answer["wire_limits"] = limits
        if synthetic:
            answer["scenario"] = "march-2027-synthetic"
        return answer
    except (SnapshotUnavailable, TransportError, ResponseError, OSError, ValueError):
        return {"availability": "unavailable", "policy_alignment": "not_verified"}
