"""Regression tests for the D04 screen changes."""

import pytest

from tests.web.conftest import sign_in
from tests.web.test_closing import approved as booking_approved  # noqa: F401


def test_change_user_keeps_sign_out(client, user_with):
    sign_in(client, user_with("loan_officer"))
    page = client.get("/")
    assert 'href="/sign-in"' in page.text
    assert "Change user" in page.text
    assert 'action="/sign-out"' in page.text


def test_choose_is_the_first_empty_form_option(client, user_with):
    sign_in(client, user_with("loan_officer"))
    page = client.get("/applications/new")
    assert '<option value="">Choose</option>' in page.text


def test_no_date_for_empty_date_cell():
    from jinja2 import Environment, FileSystemLoader

    env = Environment(loader=FileSystemLoader("src/los/web/templates"))
    env.filters["date_cell"] = lambda value: "formatted " + value if value else "No date set"
    env.filters["spec_ref"] = str
    template = env.get_template("reports/items.html")
    row = {"date": None, "kind": "Notice", "applications": [], "subject": "", "details": []}
    assert "<td>No date set</td>" in template.render(items=[row])
    row["date"] = "2026-12-11"
    assert "<td>formatted 2026-12-11</td>" in template.render(items=[row])


def test_confirm_hmda_actions(client, db_path, user_with):
    from tests.web.test_reports import reportable_final_action

    sign_in(client, user_with("compliance"))
    reportable_final_action(client, db_path)
    page = client.get("/reports/hmda/2027Q1")
    assert page.status_code == 200
    assert page.text.count('type="checkbox" required') == 2


def test_sorted_application_numbers():
    from los.web.routes.applications import _application_number_key

    items = [{"application_number": "A-2027-0010"}, {"application_number": "A-2027-0002"}]
    assert [item["application_number"] for item in sorted(items, key=_application_number_key)] == [
        "A-2027-0002",
        "A-2027-0010",
    ]


def test_collapse_only_adjacent_determination_events():
    from los.web.routes.compliance import _event_groups

    events = [
        {"event_type": kind}
        for kind in ("determinations_changed", "determinations_changed", "EV-01", "determinations_changed")
    ]
    groups = _event_groups(events)
    assert [len(group) for group in groups] == [2, 1, 1]


def test_collapse_dashboard_total_to_one_count(client, user_with):
    sign_in(client, user_with("compliance"))
    page = client.get("/compliance/dashboard")
    assert page.status_code == 200
    assert page.text.count("Applications in this list:") == 1


def test_pick_list_demo_classification_values():
    from los.web.routes.closing import CLASS_CHOICES

    assert ("RC-C 3", "RC-C 3") in CLASS_CHOICES["call_report_category"]
    assert ("residential_real_estate", "Residential real estate") in CLASS_CHOICES["cecl_segment"]


def test_pick_list_coverage_type(client, user_with):
    sign_in(client, user_with("loan_officer"))
    page = client.get("/applications/s01-app-1/add/collateral/s01-col-1/insurance_policy")
    assert page.status_code == 200
    assert '<select id="v_coverage_type"' in page.text
    assert '<option value="flood">Flood</option>' in page.text
    assert '<option value="hazard">Hazard</option>' in page.text


def test_rate_type_fixed_and_adjustable_fields(client, user_with):
    sign_in(client, user_with("loan_officer"))
    url = "/applications/s01-app-1/credit-requests/s01-cr-1/pricing"
    fixed = client.get(url, params={"rate_type": "fixed"}).text
    assert 'name="v_rate_type" value="fixed"' in fixed
    assert 'name="v_note_rate"' in fixed
    assert 'name="v_index_name"' not in fixed
    adjustable = client.get(url, params={"rate_type": "adjustable"}).text
    assert 'name="v_index_name"' in adjustable
    assert 'name="v_margin"' in adjustable


def test_exclusions_page_lists_documented_reason(client, db_path, user_with):
    from tests.web.test_reports import reportable_final_action

    reportable_final_action(client, db_path)
    sign_in(client, user_with("compliance"))
    response = client.post(
        "/reports/hmda/2027Q1/exclusions", data={"credit_request_id": "s01-cr-1", "reason": "Example reason"}
    )
    assert response.status_code == 303
    page = client.get("/reports/hmda/exclusions")
    assert page.status_code == 200
    assert "Example reason" in page.text
    assert 'href="/applications/s01-app-1"' in page.text


def test_rate_type_revisit_after_standard_pricing_post(client, user_with):
    sign_in(client, user_with("loan_officer"))
    url = "/applications/s01-app-1/credit-requests/s01-cr-1/pricing"
    saved = client.post(url, data={"v_note_rate": "6.500", "v_rate_type": "fixed", "v_rate_set_date": "2027-03-01"})
    assert saved.status_code == 303
    page = client.get(url)
    assert 'name="v_rate_type" value="fixed"' in page.text
    assert 'name="v_note_rate"' in page.text


def test_no_date_cell_preserves_unknown_zone():
    from los.web.deps import date_cell, datetime_cell

    assert date_cell(None, None) == "No date set"
    assert datetime_cell(None, "") == "No date set"
    assert datetime_cell(None, "2027-03-01T09:00:00") == "Time zone or date not recorded"
    assert date_cell(None, "2027-03-01") == "2027-03-01"


@pytest.mark.usefixtures("booking_approved")
def test_pick_list_booking_preserves_submitted_raw_code(client):
    from tests.web.test_closing import (
        BOOKING,
        CLOSER,
        DISBURSEMENTS,
        REL,
        TERMS,
        authorize,
        consummate,
        disbursement_id,
    )

    loan_id = consummate(client)
    authorize(client, loan_id)
    sign_in(client, REL)
    assert client.post(f"{DISBURSEMENTS}/{disbursement_id(client)}/release").status_code == 303
    sign_in(client, CLOSER)
    page = client.get(BOOKING)
    assert 'name="call_report_category"' in page.text
    assert '<option value="RC-C 3">RC-C 3</option>' in page.text
    assert '<option value="farm_real_estate">Farm real estate</option>' in page.text
    fields = {f"term_{name}": value for name, value in TERMS.items()}
    fields.update(
        gl_loan="1100", call_report_category="Existing code", cecl_segment="existing_segment", risk_weight="100"
    )
    fields["term_rate"] = "5.500"
    refused = client.post(f"{BOOKING}/{loan_id}", data=fields)
    assert refused.status_code == 409
    assert '<option value="Existing code" selected>Existing code</option>' in refused.text
    assert '<option value="existing_segment" selected>existing segment</option>' in refused.text
