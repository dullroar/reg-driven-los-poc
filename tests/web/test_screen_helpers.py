"""The shared screen helpers: filters, `can`, marks, navigation, errors and the text test (F-07, F-11, F-13, F-15)."""

import re
from decimal import Decimal

import pytest
from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.testclient import TestClient

import los.deadlines.notice_clocks  # noqa: F401
import los.workflow.events  # noqa: F401 - registers the loader of the event types before the fixture loads the data
from los.operations import open_session
from los.web.app import create_app
from los.web.deps import TEMPLATES, UserDep, helpers_for
from los.workflow.events import record_event
from tests.web.conftest import REFERENCE_DIR, sign_in
from tests.web.screen_text import screen_problems, visible_text


@pytest.fixture
def show(db_path):
    """`show(source, user=..., **values)` renders a template text as a page of that user."""
    app = create_app(db_path, REFERENCE_DIR)
    asked: dict = {}

    @app.get("/probe")
    async def probe(request: Request, _user: UserDep):
        with helpers_for(request):
            return HTMLResponse(TEMPLATES.env.from_string(asked["source"]).render(**asked["values"]))

    client = TestClient(app, follow_redirects=False)

    def render(source: str, user: str = "u-officer", **values) -> str:
        asked.update(source=source, values=values)
        sign_in(client, user)
        response = client.get("/probe")
        assert response.status_code == 200, response.text
        return response.text

    return render


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('{{ "in_person" | label("application.channel") }}', "In person"),
        ('{{ none | label("application.channel") }}', "Not recorded"),
        ('{{ "no_such_code" | label("application.channel") }}', "No such code"),
        ('{{ "loan_officer" | role_label }}', "Loan Officer"),
        ('{{ "underwriter" | role_label }}', "Credit Analyst"),
        ('{{ "u-officer" | user_name }}', "Olivia Oakridge"),
        ('{{ "nobody" | user_name }}', "Not found"),
        ('{{ "" | user_name }}', "Not recorded"),
        ('{{ "party:s01-party-1" | name }}', "Rowan Meadowbrook"),
        ('{{ "party:none" | name }}', "Not found"),
        ("{{ none | name }}", "Not recorded"),
        ('{{ "250000" | money }}', "250,000.00 USD"),
        ("{{ 0 | money }}", "0.00 USD"),
        ('{{ "-1234567.5" | money }}', "-1,234,567.50 USD"),
        ("{{ none | money }}", "Not recorded"),
        ('{{ "6.625" | rate }}', "6.625 %"),
        ('{{ "7" | rate }}', "7.000 %"),
        ('{{ "" | rate }}', "Not recorded"),
        ('{{ "2027-03-03T09:00:12.345678-06:00" | date }}', "2027-03-03"),
        ("{{ none | date }}", "Not recorded"),
        ('{{ "2027-03-03T09:00:12.345678-06:00" | datetime }}', "2027-03-03 09:00 CST (UTC-06:00)"),
        ('{{ "2027-03-03" | datetime }}', "2027-03-03"),
        ("{{ true | yes_no }}", "Yes"),
        ('{{ "N" | yes_no }}', "No"),
        ('{{ "Unknown" | yes_no }}', "Not known"),
        ("{{ none | yes_no }}", "Not known"),
        ("{{ none | or_not_recorded }}", "Not recorded"),
        ('{{ "" | or_not_recorded }}', "Not recorded"),
        ("{{ 0 | or_not_recorded }}", "0"),
        ('{{ "M" | class_label }}', "Legal requirement"),
        ('{{ "E" | class_label }}', "Election"),
        ('{{ "D" | class_label }}', "Derived"),
        ('{{ "O" | class_label }}', "Internal"),
    ],
)
def test_each_filter(show, source, expected):
    assert show(source) == expected


def test_money_takes_a_decimal(show):
    assert show("{{ value | money }}", value=Decimal("1000.005")) == "1,000.01 USD"


def test_a_filter_works_in_an_imported_macro(show):
    source = '{% macro who(id) %}{{ id | user_name }}{% endmacro %}{{ who("u-officer") }}'
    assert show(source) == "Olivia Oakridge"


def test_spec_ref_shows_the_name_and_a_link(show):
    assert show('{{ "DL-01" | spec_ref }}') == 'Deliver or mail Loan Estimate (<a href="/trace/DL-01">DL-01</a>)'
    assert show('{{ "ZZ-99" | spec_ref }}') == "Not found"
    assert show("{{ none | spec_ref }}") == "Not recorded"


@pytest.mark.parametrize(
    ("user", "name", "expected"),
    [
        ("u-officer", "applications.create", "True"),
        ("u-closer", "applications.create", "False"),
        ("u-closer", "loans.book", "True"),
        ("u-exam", "loans.book", "False"),
        ("u-officer", "applications.get", "True"),
        ("u-officer", "underwriting.get", "False"),
        ("u-appraiser", "applications.get", "False"),
        ("u-appraiser", "users.list", "True"),
    ],
)
def test_can_follows_the_roles_of_the_operation(show, user, name, expected):
    assert show(f'{{{{ can("{name}") }}}}', user=user) == expected


@pytest.mark.parametrize(
    ("mark", "text", "shape"),
    [
        ("out_of_compliance", "Out of compliance", "<rect"),
        ("attention", "Attention", "<polygon"),
        ("in_compliance", "In compliance", "<circle"),
        ("not_applicable", "Does not apply", "<line"),
    ],
)
def test_each_compliance_mark_has_a_shape_a_colour_and_a_text(show, mark, text, shape):
    html = show(f'{{{{ compliance_mark("{mark}") }}}}')
    assert shape in html and "<svg" in html
    assert f'class="mark mark-{mark.replace("_", "-")}"' in html
    assert visible_text(html) == text
    assert f".mark-{mark.replace('_', '-')}" in TestClient(create_app()).get("/static/los.css").text


def test_the_header_shows_the_role_label(client):
    sign_in(client, "u-uw1")
    header = re.search(r"<header.*</header>", client.get("/").text, re.S).group(0)
    assert "Credit Analyst" in header
    assert "underwriter" not in header


def entries(page: str) -> list[str]:
    nav = re.search(r'<nav aria-label="Main">.*?</nav>', page, re.S).group(0)
    return re.findall(r"<a [^>]*>([^<]+)</a>", nav)


def test_home_is_first_in_the_navigation(client):
    sign_in(client, "u-admin")
    found = entries(client.get("/").text)
    assert found[0] == "Home"
    assert {"Administration", "Applications", "Compliance dashboard", "Specification"} <= set(found)


def test_a_number_in_a_nav_entry_gives_the_order(client):
    client.app.state.nav = [
        *client.app.state.nav,
        ("Early", "/early", (), "", 1),
        ("Late", "/late", (), "", 900),
    ]
    sign_in(client, "u-officer")
    found = entries(client.get("/").text)
    assert found[:2] == ["Home", "Early"]
    assert found[-1] == "Late"
    assert "Applications" in found[2:-1]


def test_nav_entries_keep_their_optional_number():
    from types import SimpleNamespace

    from los.web.app import _collect_nav

    module = SimpleNamespace(NAV=[("A", "/a", ()), ("B", "/b", ["x"], "text"), ("C", "/c", (), "", 5)])
    assert _collect_nav([module]) == [
        ("A", "/a", (), "", 100),
        ("B", "/b", ("x",), "text", 100),
        ("C", "/c", (), "", 5),
    ]


def test_an_empty_channel_gives_one_clear_error(client):
    sign_in(client, "u-officer")
    page = client.post("/applications/new", data={"v_channel": ""})
    assert page.status_code in (400, 422)
    text = visible_text(page.text)
    assert text.count("Channel: select a value.") == 1
    assert "code set" not in text
    assert "application.channel" not in text


@pytest.mark.parametrize(
    ("kind", "raw", "expected"),
    [
        (
            "select",
            "application.channel: 'x' is not a code of the code set a.b.",
            "Name: select a value from the list.",
        ),
        ("number", "Money: 'twelve' is not a number", "Name: enter a number."),
        ("date", "credit_request.maturity_date: Date: 'x' is not valid", "Name: enter a date."),
        ("text", "this field is required", "Name: enter a value."),
        ("select", "this field is required", "Name: select a value."),
        ("text", "party.legal_name has a value: give a reason for the change.", "Name: give a reason for the change."),
        ("text", "Name: enter a value.", "Name: enter a value."),
    ],
)
def test_a_field_message_names_the_label_and_says_what_to_do(kind, raw, expected):
    from los.web.forms import plain_message

    assert plain_message("Name", kind, raw) == expected


def test_a_blocker_shows_the_name_and_no_code(client, db_path):
    sign_in(client, "u-officer")
    assert client.post("/applications/s01-app-1/determinations/run").status_code == 303
    with open_session(db_path) as rt:
        record_event(rt, "s01-app-1", "EV-03", by="u-officer")
    form = {"credit_request_id": "s01-cr-1", "fee_type": "appraisal", "amount": "450.00"}
    page = client.post("/applications/s01-app-1/fees", data=form)
    assert page.status_code == 409, page.text
    block = re.search(r'<div class="error" role="alert">.*?</div>', page.text, re.S).group(0)
    assert 'class="blockers"' in block
    assert "Rule: Imposing any fee" in block and 'href="/trace/G-01"' in block
    assert not re.search(r"\bG\d\d_[A-Z_]+", block)


def test_error_403_names_the_roles_that_can_open_the_page(client):
    sign_in(client, "u-officer")
    page = client.get("/applications/s01-app-1/closing")
    assert page.status_code == 403
    assert "These roles can open it: Closer." in page.text


def test_error_403_of_an_operation_shows_role_labels(client):
    sign_in(client, "u-appraiser")
    page = client.get("/applications")
    assert page.status_code == 403
    assert "These roles can open it: " in page.text
    assert "Loan Officer" in page.text
    assert screen_problems(page.text) == []


def test_the_text_test_passes_a_clean_page():
    page = """<html><head><style>.a_b {}</style></head><body><script>var x_y = None;</script>
    <p>Amount: 250,000.00 USD on 2027-03-03 09:00. Rate 6.625 %.</p>
    <p>Citation: 12 CFR 1026.19(e); 12 CFR 1022.72 to 1022.74; § 1026.35(b).</p>
    <a href="/e/party/0123456789abcdef0123456789abcdef" data-x="a_b">Rowan Meadowbrook</a>
    <pre data-raw><span>in_person None 2027-03-03T09:00:00</span><br>True</pre></body></html>"""
    assert screen_problems(page) == []


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("Channel: in_person", "a code in snake_case: in_person"),
        ("G03_STATUS", "a code in snake_case: G03_STATUS"),
        ("Party 0123456789abcdef0123456789abcdef", "an ID of 32 characters"),
        ("Decided by: None", "a Python value: None"),
        ("Signs: True", "a Python value: True"),
        ("Signs: False", "a Python value: False"),
        ("Received 2027-03-03T09:00:12.5-06:00", "a time with seconds"),
        ("Amount 250000.00", "an amount with no separator of thousands: 250000.00"),
        ("Amount 250000 USD", "an amount with no separator of thousands: 250000"),
        ("Open the deal", 'do not use "deal"'),
    ],
)
def test_the_text_test_finds_each_problem(text, problem):
    found = screen_problems(f"<p data-note='x'>{text}</p><br>")
    assert any(item.startswith(problem) for item in found), found


def test_the_text_test_checks_again_after_a_raw_element():
    assert screen_problems("<div data-raw><p>a_b</p></div><p>c_d</p>") == ["a code in snake_case: c_d"]
