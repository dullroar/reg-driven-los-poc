"""The OpenAPI document describes each operation in full, and the API serves it and the Swagger page (F-24)."""

import re
from pathlib import Path

import pytest

from los.api.openapi import ERROR_REF, EXAMPLES, QUERY, build_document
from los.operations import all_operations
from los.operations.registry import check_body
from tests.api.conftest import REFERENCE_DIR

ROOT = Path(__file__).resolve().parents[2]
OPERATIONS = all_operations()


@pytest.fixture(scope="module")
def document() -> dict:
    return build_document(REFERENCE_DIR)


def _entry(document: dict, op) -> dict:
    return document["paths"][f"/api/v1{op.path}"][op.method.lower()]


def test_each_operation_is_in_the_document(document):
    found = {entry["operationId"] for methods in document["paths"].values() for entry in methods.values()}
    assert found == {op.name for op in OPERATIONS}


@pytest.mark.parametrize("op", OPERATIONS, ids=lambda op: op.name)
def test_each_operation_is_described_in_full(document, op):
    entry = _entry(document, op)
    assert entry["summary"] == op.summary
    assert entry["tags"] == [op.name.split(".")[0]]
    assert "Roles:" in entry["description"]
    assert entry["x-los-roles"] == list(op.roles)
    assert entry["x-los-public"] is op.public
    path_parameters = {item["name"]: item for item in entry.get("parameters", []) if item["in"] == "path"}
    assert set(path_parameters) == set(re.findall(r"\{(\w+)\}", op.path))
    for item in path_parameters.values():
        assert item["required"] and item["description"] and item["schema"]
    assert entry["responses"]["200"]["content"]["application/json"]["schema"] == {"type": "object"}
    errors = {status: answer for status, answer in entry["responses"].items() if status != "200"}
    assert errors
    for status, answer in errors.items():
        assert answer["description"]
        if status != "500":
            assert answer["content"]["application/json"]["schema"] == {"$ref": ERROR_REF}
    assert ("401" in errors) is not op.public
    assert entry["security"] == ([] if op.public else [{"X-LOS-User": []}])


@pytest.mark.parametrize("op", [op for op in OPERATIONS if op.body], ids=lambda op: op.name)
def test_each_body_has_a_schema_and_an_example(document, op):
    content = _entry(document, op)["requestBody"]["content"]["application/json"]
    schema = content["schema"]
    assert set(schema["properties"]) == set(op.body)
    assert all("type" in item and item["description"] for item in schema["properties"].values())
    assert schema.get("required", []) == [key for key, kind in op.body.items() if not kind.endswith("?")]
    example = content["example"]
    assert example
    decoded, refusal = check_body(op, example)
    assert refusal is None, refusal.data
    assert decoded


def test_the_examples_and_query_parameters_name_real_things():
    names = {op.name for op in OPERATIONS}
    assert set(EXAMPLES) <= {op.name for op in OPERATIONS if op.body}
    assert set(QUERY) <= names


def test_each_query_value_that_an_operation_reads_is_in_the_document():
    listed = {name for items in QUERY.values() for name, _required, _text in items}
    read = set()
    for path in (ROOT / "src" / "los" / "operations").glob("*.py"):
        read |= set(re.findall(r"call\.query(?:\.get\(|\[)\"(\w+)\"", path.read_text(encoding="utf-8")))
    assert read <= listed


def test_type_names_give_the_schema_of_the_value(document):
    def properties(name: str) -> dict:
        op = next(item for item in OPERATIONS if item.name == name)
        return _entry(document, op)["requestBody"]["content"]["application/json"]["schema"]["properties"]

    amount = properties("fees.charge")["amount"]
    assert amount["type"] == "string"
    assert re.match(amount["pattern"], "1250.50") and not re.match(amount["pattern"], "1,250")
    assert properties("closing.consummate")["consummation_date"]["format"] == "date"
    assert properties("applications.create")["received_at"]["format"] == "date-time"
    assert properties("clock.set")["advance_days"]["type"] == "integer"
    assert properties("clock.set")["clear"]["type"] == "boolean"
    assert properties("facts.record")["values"]["type"] == "object"
    assert properties("underwriting.record_standards")["standards"]["type"] == "array"


def test_the_error_answers_follow_the_operation(document):
    def errors(name: str) -> dict:
        op = next(item for item in OPERATIONS if item.name == name)
        return {status: answer["description"] for status, answer in _entry(document, op)["responses"].items()}

    assert set(errors("system.health")) == {"200", "500"}
    assert {"400", "401", "403", "404", "409", "422"} <= set(errors("decisions.send_notice"))
    assert "`gate_blocked`" in errors("fees.charge")["409"]
    assert "`restricted`" in errors("monitoring.get")["403"]
    assert "`control`" in errors("notices.preview")["403"]
    assert "409" not in errors("applications.list")


def test_the_description_names_the_roles_in_words_and_uses_the_docstring(document):
    op = next(item for item in OPERATIONS if item.name == "closing.consummate")
    description = _entry(document, op)["description"]
    assert "Roles: Closer." in description
    assert op.handler.__doc__.split()[0] in description


def test_the_header_is_a_claim(document):
    scheme = document["components"]["securitySchemes"]["X-LOS-User"]
    assert (scheme["type"], scheme["in"], scheme["name"]) == ("apiKey", "header", "X-LOS-User")
    assert "not authentication" in scheme["description"]


def test_the_api_serves_the_document(api, document):
    response = api.client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    assert response.json() == document


def test_the_api_serves_the_swagger_page_and_its_files(api):
    page = api.client.get("/api/docs")
    assert page.status_code == 200
    assert "/api/v1/openapi.json" in page.text
    for url in re.findall(r"(?:src|href)=\"([^\"]+)\"", page.text):
        assert url.startswith("/") and not url.startswith("//"), url
        assert api.client.get(url).status_code == 200, url
