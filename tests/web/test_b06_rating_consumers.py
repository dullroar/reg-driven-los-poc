"""Nominal class displays do not claim actual exposure classification."""

from fastapi.testclient import TestClient

from los.db.connection import connect
from los.web.app import create_app
from tests.reports.test_compliance_file import book_a_home_loan, user_of
from tests.web.conftest import REFERENCE_DIR, sign_in
from tests.web.screen_text import visible_text


def test_rating_examiner_report_and_snapshot_use_stored_grade(tmp_path):
    path, app = book_a_home_loan(tmp_path / "rating-booked.sqlite3")
    conn = connect(path)
    try:
        row = conn.execute(
            "SELECT id FROM loan WHERE credit_request_id IN (SELECT id FROM credit_request WHERE application_id=?)",
            (app,),
        ).fetchone()
        loan = row[0]
        before = tuple(conn.execute("SELECT * FROM origination_snapshot WHERE loan_id=?", (loan,)).fetchone())
    finally:
        conn.close()
    client = TestClient(create_app(path, REFERENCE_DIR), follow_redirects=False)
    sign_in(client, user_of(path, "examiner"))
    report = visible_text(client.get(f"/applications/{app}/compliance-file").text)
    snapshot = visible_text(client.get(f"/applications/{app}/loans/{loan}/snapshot").text)
    assert "Current demo nominal class" in report and "Acceptable" in report
    assert "Current demo nominal class" in snapshot and "Acceptable" in snapshot
    assert "current demo nominal class at the authority ceiling" in report
    assert "not the assessed exposure classification" in report
    assert "not the assessed exposure classification" in snapshot
    conn = connect(path)
    try:
        after = tuple(conn.execute("SELECT * FROM origination_snapshot WHERE loan_id=?", (loan,)).fetchone())
    finally:
        conn.close()
    assert after == before


def test_rating_delegation_ceiling_is_not_a_borrower_class(client, user_with):
    sign_in(client, user_with("administrator"))
    page = visible_text(client.get("/admin/delegations").text)
    assert "Nominal class at ceiling" in page
    assert "Ceiling classes describe authority limits, not borrowers" in page


def test_rating_scorecard_points_are_not_pd_grade(client, user_with):
    sign_in(client, user_with("underwriter"))
    page = visible_text(client.get("/applications/s01-app-1/decision").text)
    assert "The credit score and the risk rating are different" in page


def test_rating_nominal_lookup_reuses_one_catalog_read_and_rejects_missing(monkeypatch):
    from types import SimpleNamespace

    from los.operations.registry import Outcome
    from los.web import deps

    calls = []
    request = SimpleNamespace(state=SimpleNamespace())

    def read(_request, name, **kwargs):
        calls.append((name, kwargs))
        return Outcome(200, {"items": [{"code": "11", "label": "Grade 11", "nominal_class": "Substandard, viable"}]})

    monkeypatch.setattr(deps, "operate", read)
    with deps.helpers_for(request):
        assert deps.nominal_from_recorded("11") == "Substandard, viable"
        assert deps.nominal_from_recorded(11) == "Substandard, viable"
        assert deps.nominal_from_recorded("011") is None
        assert deps.nominal_from_recorded(None) is None
        assert deps.nominal_from_recorded(True) is None
    assert len(calls) == 1


def test_rating_catalog_exposes_nominal_only_on_grade_set(client):
    response = client.get("/api/v1/catalog/code-sets/credit_decision.risk_rating", headers={"X-LOS-User": "u-comp"})
    grade = response.json()["items"]
    assert {item["code"]: item["nominal_class"] for item in grade}["12"] == "Substandard, nonviable"
    other = client.get("/api/v1/catalog/code-sets/AppStatus", headers={"X-LOS-User": "u-comp"}).json()["items"]
    assert all("nominal_class" not in item for item in other)
