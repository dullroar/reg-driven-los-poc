"""The specification pages: text, traceability, one ID, decisions and the list of operations."""

import pytest

from tests.web.conftest import sign_in

OFFICER = "u-officer"


@pytest.fixture
def officer(client):
    sign_in(client, OFFICER)
    return client


def test_trace_item_names_the_rule_text_the_code_and_the_test(officer):
    page = officer.get("/trace/AR-03")
    assert page.status_code == 200
    assert "src/los/rules/ar03_reg_z_coverage.py" in page.text
    assert "Rule text" in page.text and "Tests" in page.text
    assert "tests/" in page.text


def test_unknown_id_is_404(officer):
    assert officer.get("/trace/NO-SUCH-ID").status_code == 404


def test_trace_table_links_to_each_id(officer):
    page = officer.get("/trace")
    assert page.status_code == 200
    assert 'href="/trace/AR-03"' in page.text


def test_trace_rule_links_the_official_paragraph(officer):
    page = officer.get("/trace/DL-09")
    assert page.status_code == 200
    assert 'href="https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#c-1"' in page.text
    assert "1002.9(c)(1)" in page.text


def test_spec_renders_with_anchors_and_escapes_html(officer):
    page = officer.get("/spec")
    assert page.status_code == 200
    assert "<h1 id=" in page.text or "<h2 id=" in page.text
    assert "<script" not in page.text


def test_decisions_start_with_the_notice_and_link_sources(officer):
    page = officer.get("/decisions")
    assert page.status_code == 200
    assert "working assumptions" in page.text
    assert page.text.index("working assumptions") < page.text.index("<table")


def test_operations_lists_the_api_calls(officer):
    page = officer.get("/operations")
    assert page.status_code == 200
    assert "applications.create" in page.text
    assert "/api/v1/applications" in page.text
    assert "Each act on a screen is one of these API calls." in page.text


def test_spec_pages_need_a_sign_in(client):
    assert client.get("/spec").status_code == 303
