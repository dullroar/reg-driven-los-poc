"""Tests of the runtime object, the discovery and the start-up hooks."""

import sys

import pytest

import los
from los import runtime
from los.db.connection import connect
from los.db.loader import load_reference
from los.db.schema import init_db
from los.params import load_parameters
from los.runtime import close_runtime, discover, on_startup, open_runtime
from tests.conftest import REFERENCE_DIR


@pytest.fixture
def db_file(tmp_path, catalog):
    path = tmp_path / "los.sqlite3"
    conn = connect(path)
    init_db(conn, catalog)
    load_reference(conn, REFERENCE_DIR)
    load_parameters(conn, REFERENCE_DIR)
    conn.close()
    return path


def test_open_runtime_on_a_loaded_database(db_file, clock):
    rt = open_runtime(db_file, clock=clock, reference_dir=REFERENCE_DIR)
    try:
        assert rt.clock is clock
        assert rt.store is not None
        assert rt.catalog.entities
        assert rt.calendars is not None
        assert rt.reference_dir == REFERENCE_DIR
        assert rt.conn.execute("SELECT count(*) FROM code_set").fetchone()[0] > 0
    finally:
        close_runtime(rt)


def test_startup_hook_runs_once_for_each_open(db_file, clock):
    calls = []
    hook = on_startup(lambda rt: calls.append(rt))
    try:
        on_startup(hook)  # a second add does not duplicate the hook
        rt = open_runtime(db_file, clock=clock, reference_dir=REFERENCE_DIR)
        close_runtime(rt)
        assert calls == [rt]
    finally:
        runtime.STARTUP.remove(hook)


def test_rt_fixtures(conn, rt, seeded_rt):
    assert rt.conn is conn
    assert rt.params is not None
    assert seeded_rt is rt


def test_discover_imports_rules_modules():
    discover()
    assert "los.rules.ar01_primary_purpose" in sys.modules


def test_discover_names_a_broken_module(tmp_path, monkeypatch):
    package = tmp_path / "brokenpkg"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "bad.py").write_text("raise ImportError('boom')\n")
    monkeypatch.setattr(los, "__path__", [str(package)], raising=True)
    monkeypatch.setattr(runtime, "_discovered", False)
    monkeypatch.syspath_prepend(str(tmp_path))
    with pytest.raises(RuntimeError, match=r"los\.bad"):
        discover()


@pytest.mark.parametrize("fixture_module", ["tests.api.conftest", "tests.web.conftest"])
def test_seeded_fixture_templates_and_copies_are_isolated(tmp_path, fixture_module):
    """A changed copy cannot change a later copy or an independent template."""
    from importlib import import_module

    from tests.conftest import copy_database

    module = import_module(fixture_module)
    first_template = tmp_path / "first-template.sqlite3"
    second_template = tmp_path / "second-template.sqlite3"
    module._initialize_template(first_template)
    module._initialize_template(second_template)
    first_copy = tmp_path / "first-copy.sqlite3"
    later_copy = tmp_path / "later-copy.sqlite3"
    other_copy = tmp_path / "other-copy.sqlite3"
    copy_database(first_template, first_copy)
    changed = connect(first_copy)
    try:
        assert changed.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert changed.execute("SELECT count(*) FROM app_user").fetchone()[0] > 0
        now = changed.execute("SELECT value FROM app_setting WHERE key = 'demo_now'").fetchone()[0]
        assert now == module.NOW.isoformat()
        changed.execute("INSERT INTO app_setting (key, value) VALUES ('isolation_probe', 'changed')")
    finally:
        changed.close()
    copy_database(first_template, later_copy)
    copy_database(second_template, other_copy)
    for path in (first_template, second_template, later_copy, other_copy):
        conn = connect(path)
        try:
            assert conn.execute("SELECT value FROM app_setting WHERE key = 'isolation_probe'").fetchone() is None
        finally:
            conn.close()
