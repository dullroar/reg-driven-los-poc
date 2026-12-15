"""Check that a changed file cannot display a stale review."""

from los.review import client


def test_change_during_child_call_hides_response(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")

    def mutate(_request):
        seeded_rt.conn.execute("INSERT INTO app_setting (key, value) VALUES ('synthetic-check', 'changed')")
        return b"synthetic response"

    monkeypatch.setattr(client, "exchange", mutate)
    monkeypatch.setattr(client, "validate_response", lambda *args, **kwargs: {"synthetic": True})
    result = client.review(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    assert result == {"availability": "stale", "policy_alignment": "not_verified"}


def test_held_llim_sets_policy_mismatch(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    original = client.snapshot

    def held(*args, **kwargs):
        request = original(*args, **kwargs)
        request["cases"] = [
            {"domain": "llim", "state": "stale", "reason": "stale"} if case["domain"] == "llim" else case
            for case in request["cases"]
        ]
        return request

    monkeypatch.setattr(client, "snapshot", held)
    monkeypatch.setattr(client, "exchange", lambda *args, **kwargs: b"synthetic response")
    monkeypatch.setattr(client, "validate_response", lambda *args, **kwargs: {"synthetic": True})
    result = client.review(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    assert result["availability"] == "available"
    assert result["policy_alignment"] == "mismatch"
