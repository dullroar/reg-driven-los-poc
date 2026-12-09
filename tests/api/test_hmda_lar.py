"""The HMDA register file and the list of quarters over HTTP, with no screen."""

import pytest

import los.services.valuation  # noqa: F401 - registers the loaders before the fixture loads the data
from tests.api.test_reports import COMPLIANCE, OFFICER, determine, take_action

EXAMINER = "u-exam"
FILE = "/reports/hmda-file/2027"


def a_final_action(api) -> None:
    take_action(api)
    determine(api, "AR-08", "reportable", collect_demographics=True)


def lock_the_year(api) -> None:
    for number in range(1, 5):
        locked = api.post(f"/reports/hmda/2027Q{number}/lock", {}, COMPLIANCE)
        assert locked.status_code == 200, locked.text


@pytest.mark.operation("hmda.quarters")
def test_the_quarters_of_a_year_with_rows(api):
    assert api.get("/reports/hmda-quarters", COMPLIANCE).json() == {"items": []}
    a_final_action(api)
    items = api.get("/reports/hmda-quarters", EXAMINER).json()["items"]
    assert [item["quarter"] for item in items] == ["2027Q1", "2027Q2", "2027Q3", "2027Q4"]
    assert [item["row_count"] for item in items] == [1, 0, 0, 0]
    assert not any(item["locked"] for item in items)


@pytest.mark.operation("hmda.lar_file")
@pytest.mark.spec("080", "G-08")
def test_an_open_quarter_gives_only_a_draft_file(api):
    a_final_action(api)
    refused = api.get(FILE, COMPLIANCE)
    assert refused.status_code == 409
    assert "2027Q1" in refused.json()["error"]["message"]
    draft = api.get(FILE, COMPLIANCE, draft="true")
    assert draft.status_code == 200, draft.text
    body = draft.json()
    assert (body["file_name"], body["line_count"]) == ("hmda-lar-2027-DRAFT.txt", 2)
    assert [len(line.split("|")) for line in body["content"].splitlines()] == [15, 110]
    gap = next(item for item in body["gaps"] if item["requirement"] == "107")
    assert (gap["record"], gap["field_number"], gap["name"]) == (2, 5, "Loan Type")
    assert gap["reason"].startswith("The HMDA loan type")


@pytest.mark.operation("hmda.lar_file")
@pytest.mark.spec("080")
def test_a_locked_year_gives_the_file_to_compliance_and_to_the_examiner(api):
    lock_the_year(api)
    for user in (COMPLIANCE, EXAMINER):
        body = api.get(FILE, user).json()
        assert (body["file_name"], body["draft"], body["line_count"]) == ("hmda-lar-2027-DRAFT.txt", True, 1)
        assert body["locked"] and body["redacted"] == (user == EXAMINER)
        assert body["guide"]["year"] == 2027 and body["filing_review"] == "edits_pending"
        assert body["content"].startswith("1|")
        assert body["gaps"]


@pytest.mark.operation("hmda.lar_file")
def test_the_file_refuses_another_role_and_a_bad_year(api):
    assert api.get(FILE, OFFICER).json()["error"]["code"] == "role"
    bad = api.get("/reports/hmda-file/soon", COMPLIANCE)
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "invalid_fact"


@pytest.mark.operation("hmda.lar_file")
def test_hmda_unsupported_year_has_no_guessed_file(api):
    response = api.get("/reports/hmda-file/2030", COMPLIANCE, draft="true")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["guide"] is None and body["filing_review"] == "unsupported_year"
    assert body["content"] == "" and body["line_count"] == 0
    assert body["draft"] and not body["locked"] and not body["redacted"]
    assert api.get("/reports/hmda-file/2030", OFFICER, draft="true").status_code == 403
    examiner = api.get("/reports/hmda-file/2030", EXAMINER, draft="true")
    assert examiner.status_code == 200 and examiner.json()["redacted"]
