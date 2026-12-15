"""Exercise the real local helper only when its operator provides both paths."""

import os

import pytest

from los.review.client import review


@pytest.mark.skipif(
    not (os.environ.get("RDD_REVIEW_PYTHON") and os.environ.get("RDD_REVIEW_ROOT")),
    reason="local review helper is not configured",
)
def test_real_local_review_preserves_role_and_scope(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    officer = review(seeded_rt, "s01-app-1", "s01-cr-1", "loan_officer")
    examiner = review(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    assert officer["availability"] == examiner["availability"] == "available"
    one, two = officer["review"], examiner["review"]
    assert one["input_digest"] == two["input_digest"]
    assert one["decision_digest"] == two["decision_digest"]
    assert one["view"]["kind"] == "loan_officer"
    assert two["view"]["kind"] == "examiner"
    assert len(one["domains"]) == len(two["domains"]) == 18
