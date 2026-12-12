"""The specification, traceability and decision operations over HTTP, with no screen."""

import pytest

from los.operations import spec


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


def test_trace_cache_tracks_inputs_and_isolates_results(tmp_path, monkeypatch):
    import shutil
    from types import SimpleNamespace

    root = tmp_path
    for folder in ("scripts", "docs/spec", "src", "tests", "data/reference"):
        (root / folder).mkdir(parents=True)
    shutil.copyfile(spec.TRACE_SCRIPT, root / "scripts/trace.py")
    specification = root / "docs/spec/regulation-driven-loan-origination-requirements.md"
    specification.write_text("#### AR-03 First\n", encoding="utf-8")
    source = root / "src/marker.py"
    source.write_text('implements("AR-03")\n', encoding="utf-8")
    monkeypatch.setattr(spec, "ROOT", root)
    monkeypatch.setattr(spec, "TRACE_SCRIPT", root / "scripts/trace.py")
    monkeypatch.setattr(spec, "SPEC_FILE", specification)
    monkeypatch.setattr(spec, "DEFERRED_FILE", root / "docs/spec/deferred.csv")
    monkeypatch.setattr(spec, "_TRACE_CACHE", None)
    original = spec._trace_or_not_found
    builds = []

    def load():
        builds.append(1)
        return original()

    monkeypatch.setattr(spec, "_trace_or_not_found", load)
    first = spec.spec_trace(None)
    first["items"][0]["code"].clear()
    assert spec.spec_trace(None)["items"][0]["code"] == ["src/marker.py"]
    assert len(builds) == 1
    source.write_text('implements("AR-04")\n', encoding="utf-8")
    assert len(spec._trace_signature()) > 3
    assert spec._trace_signature() != spec._TRACE_CACHE[0]
    assert spec.spec_trace(None)["items"][0]["code"] == []
    source.unlink()
    spec.spec_trace(None)
    assert len(builds) == 3
    call = SimpleNamespace(path={"spec_id": "AR-03"})
    assert "First" in spec.spec_trace_item(call)["text"]
    specification.write_text("#### AR-03 Changed\n", encoding="utf-8")
    assert "Changed" in spec.spec_trace_item(call)["text"]
    reference = root / "data/reference/example.csv"
    reference.write_text("spec_id\nAR-03\n", encoding="utf-8")
    assert spec.spec_trace(None)["items"][0]["code"] == ["data/reference/example.csv"]
    reference.unlink()
    assert spec.spec_trace(None)["items"][0]["code"] == []
    test_file = root / "tests/test_marker.py"
    test_file.write_text('spec("AR-03")\n', encoding="utf-8")
    assert spec.spec_trace(None)["items"][0]["tests"] == ["tests/test_marker.py"]
    deferred = root / "docs/spec/deferred.csv"
    deferred.write_text("id,reason\nAR-03,later\n", encoding="utf-8")
    assert spec.spec_trace(None)["items"][0]["state"] == "deferred: later"
    signature = spec._trace_signature()
    cache_dir = root / "src/__pycache__"
    cache_dir.mkdir()
    (cache_dir / "unrelated.pyc").write_bytes(b"unrelated")
    assert spec._trace_signature() == signature
    script = root / "scripts/trace.py"
    script_text = script.read_text(encoding="utf-8")
    script.write_text(script_text + "\n# changed\n", encoding="utf-8")
    assert spec._trace_signature() != signature
    spec.spec_trace(None)
    script.unlink()
    with pytest.raises(spec.NotFound):
        spec.spec_trace(None)
    script.write_text(script_text, encoding="utf-8")
    specification.unlink()
    with pytest.raises(spec.NotFound):
        spec.spec_trace(None)


def test_trace_cache_retries_when_inputs_change_during_build(monkeypatch):
    from types import SimpleNamespace

    version = [0]
    builds = []
    monkeypatch.setattr(spec, "_TRACE_CACHE", None)
    monkeypatch.setattr(spec, "_trace_signature", lambda: (version[0],))

    def build():
        builds.append(version[0])
        if version[0] == 0:
            version[0] = 1
        return builds[-1]

    monkeypatch.setattr(spec, "_trace_or_not_found", lambda: SimpleNamespace(Trace=build))
    assert spec._cached_trace()[1] == 1
    assert spec._cached_trace()[1] == 1
    assert builds == [0, 1]


def test_trace_cache_stops_when_inputs_keep_changing(monkeypatch):
    from types import SimpleNamespace

    version = iter(range(10))
    monkeypatch.setattr(spec, "_TRACE_CACHE", None)
    monkeypatch.setattr(spec, "_trace_signature", lambda: (next(version),))
    monkeypatch.setattr(spec, "_trace_or_not_found", lambda: SimpleNamespace(Trace=lambda: object()))
    with pytest.raises(RuntimeError, match="inputs changed"):
        spec._cached_trace()


def test_concurrent_trace_build_does_not_publish_an_old_result(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from types import SimpleNamespace

    version = [0]
    started, proceed = Event(), Event()
    builds = []
    monkeypatch.setattr(spec, "_TRACE_CACHE", None)
    monkeypatch.setattr(spec, "_trace_signature", lambda: (version[0],))

    def build():
        current = version[0]
        builds.append(current)
        if current == 0:
            started.set()
            assert proceed.wait(5)
        return current

    monkeypatch.setattr(spec, "_trace_or_not_found", lambda: SimpleNamespace(Trace=build))
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(spec._cached_trace)
        assert started.wait(5)
        version[0] = 1
        second = pool.submit(spec._cached_trace)
        proceed.set()
        assert first.result()[1] == second.result()[1] == 1
    assert builds == [0, 1]
