"""The compliance file over HTTP, with no screen."""

import pytest

from los.db.connection import connect
from tests.reports.test_compliance_file import MONITORING_VALUES, api_of, book_a_home_loan, deny_a_loan, user_of


def path_of(application_id: str) -> str:
    return f"/applications/{application_id}/compliance-file"


def count_rows(db_path) -> dict[str, int]:
    conn = connect(db_path)
    try:
        tables = ("fact", "event", "determination", "deadline", "communication", "access_log")
        return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables}
    finally:
        conn.close()


@pytest.mark.operation("compliance_file.get")
def test_a_booked_loan_has_its_compliance_file(tmp_path):
    db_path, application_id = book_a_home_loan(tmp_path / "booked.sqlite3")
    response = api_of(db_path).get(path_of(application_id), user_of(db_path, "compliance"))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["head"]["status"] == "booked"
    assert len(body["regimes"]) == 15
    assert any(item["regime_id"] == "respa" for item in body["regimes"])
    assert body["decision"]["items"][0]["decision"] == "approve"
    assert body["people"]["released_funds"]


@pytest.mark.operation("compliance_file.get")
@pytest.mark.spec("MI-2")
def test_staff_and_the_examiner_read_a_denied_loan_and_nothing_changes(tmp_path):
    db_path, application_id = deny_a_loan(tmp_path / "denied.sqlite3")
    api = api_of(db_path)
    before = count_rows(db_path)
    for role in ("loan_officer", "underwriter", "compliance", "examiner"):
        response = api.get(path_of(application_id), user_of(db_path, role))
        assert response.status_code == 200, response.text
        assert response.json()["decision"]["items"][0]["decision"] == "deny"
        assert not any(value in response.text for value in MONITORING_VALUES.values())
    assert count_rows(db_path) == before
    refused = api.get(path_of(application_id), user_of(db_path, "appraiser"))
    assert refused.status_code == 403
    assert api.get(path_of("nothing"), user_of(db_path, "compliance")).status_code == 404
    assert api.get(path_of(application_id)).status_code == 401
