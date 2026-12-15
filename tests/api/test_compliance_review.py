"""Exercise the scoped HTTP entry point without changing loan state."""

import pytest

from los.db.connection import connect

PATH = "/applications/s01-app-1/credit-requests/s01-cr-1/compliance-review"


@pytest.mark.operation("compliance_review.get")
def test_unavailable_is_private_read_only_and_no_store(api, db_path, user_with, monkeypatch):
    monkeypatch.delenv("RDD_REVIEW_PYTHON", raising=False)
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    conn = connect(db_path)
    try:
        before = conn.execute("SELECT count(*) FROM fact").fetchone()[0]
        answer = api.get(PATH, user_with("examiner"))
        assert answer.status_code == 200
        assert answer.headers["cache-control"] == "no-store"
        assert answer.json() == {"availability": "unavailable", "policy_alignment": "not_verified"}
        assert conn.execute("SELECT count(*) FROM fact").fetchone()[0] == before
    finally:
        conn.close()


@pytest.mark.operation("compliance_review.get")
def test_wrong_request_other_roles_and_caller_options_are_denied(api, user_with):
    assert api.get(PATH).status_code == 401
    assert api.get(PATH, user_with("underwriter")).status_code == 403
    assert api.get(PATH, user_with("examiner"), role="loan_officer").status_code == 403
    wrong = PATH.replace("s01-cr-1", "s06-cr-1")
    assert api.get(wrong, user_with("examiner")).status_code == 404
    assert api.get(PATH, user_with("loan_officer")).status_code == 403
