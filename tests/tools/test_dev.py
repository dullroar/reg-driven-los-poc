"""Check the full-gate runner and direct test forwarding."""

import pytest


@pytest.fixture
def dev(script, monkeypatch):
    monkeypatch.delenv("LOS_TEST_JUNIT_DIR", raising=False)
    return script("scripts/dev.py")


@pytest.mark.parametrize(("processes", "parallel"), [(None, ["-n", "auto"]), ("10", ["-n", "10"]), ("1", [])])
def test_check_runs_each_group_once_in_order(monkeypatch, dev, processes, parallel):
    calls = []
    if processes is None:
        monkeypatch.delenv("LOS_TEST_PROCESSES", raising=False)
    else:
        monkeypatch.setenv("LOS_TEST_PROCESSES", processes)
    monkeypatch.setattr(dev, "lint", lambda: calls.append("lint") or 0)
    monkeypatch.setattr(dev, "uv_run", lambda args: calls.append(args) or 0)

    assert dev.main(["check"]) == 0
    assert calls == [
        "lint",
        ["pytest", "tests/test_catalog.py"],
        ["pytest", *parallel, "--ignore=tests/test_catalog.py"],
    ]


@pytest.mark.parametrize("exit_code", [1, 5])
def test_check_stops_on_failed_or_empty_catalog(monkeypatch, dev, exit_code):
    calls = []
    monkeypatch.setattr(dev, "lint", lambda: calls.append("lint") or 0)
    monkeypatch.setattr(dev, "uv_run", lambda args: calls.append(args) or exit_code)

    assert dev.main(["check"]) == exit_code
    assert calls == ["lint", ["pytest", "tests/test_catalog.py"]]


def test_check_stops_on_failed_lint(monkeypatch, dev):
    calls = []
    monkeypatch.setattr(dev, "lint", lambda: 1)
    monkeypatch.setattr(dev, "uv_run", lambda args: calls.append(args) or 0)

    assert dev.main(["check"]) == 1
    assert calls == []


def test_test_forwards_targets_and_options(monkeypatch, dev):
    calls = []
    monkeypatch.setattr(dev, "uv_run", lambda args: calls.append(args) or 0)
    args = ["tests/tools/test_dev.py::test_check_stops_on_failed_lint", "-x", "-n", "2"]

    assert dev.main(["test", *args]) == 0
    assert calls == [["pytest", *args]]


def test_check_writes_separate_reports_and_removes_stale_ones(monkeypatch, dev, tmp_path):
    calls = []
    catalog = tmp_path / "catalog.xml"
    remaining = tmp_path / "remaining.xml"
    for report in (catalog, remaining):
        report.write_text("old result", encoding="utf-8")

    monkeypatch.setenv("LOS_TEST_JUNIT_DIR", str(tmp_path))
    monkeypatch.setenv("LOS_TEST_PROCESSES", "1")
    monkeypatch.setattr(dev, "lint", lambda: 0)
    monkeypatch.setattr(dev, "uv_run", lambda args: calls.append(args) or 0)

    assert dev.main(["check"]) == 0
    assert calls == [
        ["pytest", "tests/test_catalog.py", f"--junitxml={catalog}"],
        ["pytest", "--ignore=tests/test_catalog.py", f"--junitxml={remaining}"],
    ]
    assert not catalog.exists()
    assert not remaining.exists()
