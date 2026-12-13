"""The page of the compliance file."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from los.web.app import create_app
from los.web.routes.compliance_file import _plain
from tests.reports.test_compliance_file import MONITORING_VALUES, book_a_home_loan, deny_a_loan, user_of
from tests.web.conftest import REFERENCE_DIR, sign_in

STYLE = Path(__file__).resolve().parents[2] / "src" / "los" / "web" / "static" / "compliance_file.css"


def page_of(db_path, application_id: str, role: str):
    client = TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)
    sign_in(client, user_of(db_path, role))
    return client.get(f"/applications/{application_id}/compliance-file")


def test_a_booked_loan_shows_each_part(tmp_path):
    db_path, application_id = book_a_home_loan(tmp_path / "booked.sqlite3")
    page = page_of(db_path, application_id, "examiner")
    assert page.status_code == 200, page.text
    for heading in ("Application", "Credit decision", "People", "Monitoring information"):
        assert f"<h2>{heading}</h2>" in page.text
    # Each regime starts with its mark.
    assert len(re.findall(r'<section class="regime"[^>]*>\s*<h2><span class="mark ', page.text)) == 15
    assert '<section class="regime" id="respa">' in page.text
    assert re.search(r'href="/lineage/\d+"', page.text)
    assert re.search(r'href="/communications/[^"]+"', page.text)
    assert "Rowan Example" in page.text
    assert "Decision by a person" in page.text
    assert "No credit narrative is on record." in page.text
    assert "Evidence consistency review" in page.text
    assert "Checks not run" in page.text
    assert "An unresolved citation was not linked by the resolver" in page.text
    assert "250,000.00 USD" in page.text


@pytest.mark.spec("MI-2")
def test_a_denied_loan_shows_no_value_of_the_monitoring_information(tmp_path):
    db_path, application_id = deny_a_loan(tmp_path / "denied.sqlite3")
    for role in ("compliance", "examiner", "loan_officer"):
        page = page_of(db_path, application_id, role)
        assert page.status_code == 200, page.text
        text = page.text.lower()
        for value in MONITORING_VALUES.values():
            assert not re.search(rf"\b{value}\b", text), value
        assert "this page never shows its values" in text
    assert "Large cash reserve." in page.text
    assert "Repayment capacity" in page.text
    assert "US mail" in page.text
    assert "A credit report was part of the decision." in page.text


def test_the_appraiser_and_an_unknown_application_are_refused(tmp_path):
    db_path, application_id = deny_a_loan(tmp_path / "denied.sqlite3")
    assert page_of(db_path, application_id, "appraiser").status_code == 403
    assert page_of(db_path, "nothing", "compliance").status_code == 404


def test_the_print_form_has_no_navigation_and_keeps_rows_whole():
    style = STYLE.read_text(encoding="utf-8")
    printed = style[style.index("@media print") :]
    assert re.search(r"\.site-header[^{]*\{ display: none", printed)
    assert re.search(r"tr \{ break-inside: avoid", printed)


def test_reason_instants_show_the_institution_zone_without_changing_dates():
    assert _plain("At 2027-03-02T01:00:00Z") == "At 2027-03-01 19:00 CST (UTC-06:00)"
    assert _plain("At 2027-03-01T19:00:00-06:00") == "At 2027-03-01 19:00 CST (UTC-06:00)"
    assert _plain("At 2027-11-07T06:30:00Z") == "At 2027-11-07 01:30 CDT (UTC-05:00)"
    assert _plain("At 2027-11-07T07:30:00Z") == "At 2027-11-07 01:30 CST (UTC-06:00)"
    assert _plain("At 2027-03-01T18:00:00") == "At Time zone or date not recorded"
    assert _plain("Due 2027-03-01") == "Due 2027-03-01"
