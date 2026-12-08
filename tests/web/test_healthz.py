"""The health check is honest: it fails when the product cannot load the specification files."""

import pytest

from los.operations import names, spec
from los.operations.registry import call_operation, open_session
from tests.web.conftest import REFERENCE_DIR


@pytest.fixture(autouse=True)
def no_cached_titles():
    names._spec_titles.cache_clear()
    yield
    names._spec_titles.cache_clear()


def test_healthz_is_ok_with_all_files(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("name", ["TRACE_SCRIPT", "SPEC_FILE", "DEFERRED_FILE", "DECISIONS_FILE", "TESTS_DIR"])
def test_healthz_fails_when_a_file_is_absent(client, monkeypatch, tmp_path, name):
    monkeypatch.setattr(spec, name, tmp_path / "absent")
    response = client.get("/healthz")
    assert response.status_code == 503
    assert response.json()["status"] == "error"
    assert str(tmp_path) not in response.text


def test_healthz_fails_when_the_trace_script_cannot_load(client, monkeypatch, tmp_path):
    broken = tmp_path / "trace.py"
    broken.write_text("import a_module_that_does_not_exist\n", encoding="utf-8")
    monkeypatch.setattr(spec, "TRACE_SCRIPT", broken)
    assert client.get("/healthz").status_code == 503


def test_a_rule_title_is_an_error_not_not_found(db_path, user_with, monkeypatch, tmp_path):
    monkeypatch.setattr(spec, "TRACE_SCRIPT", tmp_path / "absent.py")
    with open_session(db_path, REFERENCE_DIR) as session, pytest.raises(spec.SpecificationFilesMissing):
        call_operation(session, user_with("loan_officer"), "names.resolve", query={"refs": "spec:AR-16"})


def test_the_trace_page_still_says_that_the_files_are_absent(db_path, user_with, monkeypatch, tmp_path):
    monkeypatch.setattr(spec, "TRACE_SCRIPT", tmp_path / "absent.py")
    with open_session(db_path, REFERENCE_DIR) as session:
        outcome = call_operation(session, user_with("loan_officer"), "spec.trace_item", path={"spec_id": "AR-16"})
    assert outcome.status == 404
    assert outcome.data["error"]["message"] == "the specification files are not in this installation"
