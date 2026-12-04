"""The specification, traceability and decision operations over HTTP, with no screen."""

import pytest


@pytest.mark.operation("spec.document")
def test_document_has_the_part_two_heading(api, user_with):
    response = api.get("/spec", user_with("loan_officer"))
    assert response.status_code == 200
    body = response.json()
    assert "## Part II" in body["markdown"]
    assert any(item["title"].startswith("Part II") and item["anchor"] for item in body["headings"])


@pytest.mark.operation("spec.trace")
def test_trace_lists_ids_with_state(api, user_with):
    response = api.get("/trace", user_with("loan_officer"))
    assert response.status_code == 200
    items = {item["spec_id"]: item for item in response.json()["items"]}
    assert items["AR-03"]["state"] == "done"
    assert "src/los/rules/ar03_reg_z_coverage.py" in items["AR-03"]["code"]


@pytest.mark.operation("spec.trace_item")
def test_trace_item_reaches_text_code_and_test(api, user_with):
    response = api.get("/trace/AR-03", user_with("loan_officer"))
    assert response.status_code == 200
    body = response.json()
    assert body["text"]
    code = {item["file"]: item for item in body["code"]}
    assert "src/los/rules/ar03_reg_z_coverage.py" in code
    assert code["src/los/rules/ar03_reg_z_coverage.py"]["markers"][0]["text"]
    assert body["tests"]


@pytest.mark.operation("spec.trace_item")
def test_trace_item_unknown_id_is_404(api, user_with):
    response = api.get("/trace/ZZ-99", user_with("loan_officer"))
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.operation("spec.decisions")
def test_decisions_have_the_notice_and_a_source(api, user_with):
    response = api.get("/institution/decisions", user_with("loan_officer"))
    assert response.status_code == 200
    body = response.json()
    assert next(iter(body)) == "notice"
    assert "counsel" in body["notice"]
    by_id = {item["id"]: item for item in body["items"]}
    assert by_id["OI-01"]["sources"][0]["url"].startswith("https://")
