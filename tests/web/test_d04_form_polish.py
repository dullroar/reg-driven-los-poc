"""Regression tests for the D04 screen changes."""

from tests.web.conftest import sign_in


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
    env.filters["date"] = lambda value: "formatted " + value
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
