"""The command `los demo`: one command that makes the demonstration database and serves the product (F-23)."""

import os
import shutil
import sqlite3
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from los.cli import main
from los.commands import demo_data, serve
from los.operations import call_operation, open_session

PORTFOLIO_APPLICATIONS = 18

# Run `los demo` in a new process. In the place of the server, print a value that the screens sign.
SERVE_IN_A_NEW_PROCESS = """
import sys
import uvicorn

def fake_run(app, **options):
    from los.web.deps import sign
    print("SIGNED " + sign("u-officer"))

uvicorn.run = fake_run
from los.cli import main
sys.exit(main(["demo", "--db", sys.argv[1]]))
"""


@pytest.fixture(autouse=True)
def environment(monkeypatch):
    """The command sets the session key in the environment. Put the old environment back after each test."""
    monkeypatch.setenv("LOS_SESSION_KEY", "key-from-before-the-test")
    monkeypatch.delenv("LOS_DB", raising=False)


@pytest.fixture(scope="module")
def prepared(tmp_path_factory):
    """One database that `los demo --prepare-only` made. A test that changes data uses a copy."""
    db = tmp_path_factory.mktemp("demo_command") / "new folder" / "demo.sqlite3"
    assert main(["demo", "--db", str(db), "--prepare-only"]) == 0
    return db


@pytest.fixture
def copy(prepared, tmp_path):
    db = tmp_path / "demo.sqlite3"
    shutil.copy(prepared, db)
    return db


@pytest.fixture
def served(monkeypatch):
    """Record each start of the server. No server starts."""
    starts = []

    def fake_run(args):
        starts.append((args.db, args.host, args.port))
        return 0

    monkeypatch.setattr(serve, "run", fake_run)
    return starts


def key_file(db: Path) -> Path:
    return db.with_name(db.name + ".key")


def applications(db: Path) -> int:
    with open_session(db) as session:
        outcome = call_operation(session, "u-comp", "applications.list")
    assert outcome.ok, outcome.data
    return len(outcome.data["items"])


def test_the_database_has_the_portfolio_and_the_seed_applications(prepared, tmp_path):
    seed_only = tmp_path / "seed.sqlite3"
    assert main(["load", "--db", str(seed_only)]) == 0
    assert applications(seed_only) > 0
    assert applications(prepared) == applications(seed_only) + PORTFOLIO_APPLICATIONS


def test_the_folder_holds_only_the_database_and_the_key(prepared):
    assert sorted(path.name for path in prepared.parent.iterdir()) == ["demo.sqlite3", "demo.sqlite3.key"]


def test_only_the_owner_reads_the_key(prepared):
    assert stat.S_IMODE(key_file(prepared).stat().st_mode) == 0o600
    assert len(key_file(prepared).read_text(encoding="utf-8").strip()) == 64


def test_a_second_run_changes_nothing_and_never_prints_the_key(prepared, capsys):
    data = prepared.read_bytes()
    key = key_file(prepared).read_text(encoding="utf-8")
    assert main(["demo", "--db", str(prepared), "--prepare-only"]) == 0
    assert prepared.read_bytes() == data
    assert key_file(prepared).read_text(encoding="utf-8") == key
    output = capsys.readouterr()
    assert key.strip() not in output.out + output.err
    assert "Open http://127.0.0.1:8000/start" in output.out


def test_prepare_only_does_not_serve(copy, served):
    assert main(["demo", "--db", str(copy), "--prepare-only"]) == 0
    assert served == []


def test_the_command_serves_with_the_key_of_the_file(copy, served, capsys):
    assert main(["demo", "--db", str(copy), "--host", "0.0.0.0", "--port", "8123"]) == 0
    assert served == [(str(copy), "0.0.0.0", 8123)]
    key = key_file(copy).read_text(encoding="utf-8").strip()
    assert os.environ["LOS_SESSION_KEY"] == key
    output = capsys.readouterr().out
    assert "Open http://0.0.0.0:8123/start" in output
    assert key not in output


def test_a_restart_does_not_sign_the_users_out(copy):
    def start() -> str:
        result = subprocess.run(
            [sys.executable, "-c", SERVE_IN_A_NEW_PROCESS, str(copy)], capture_output=True, text=True, check=True
        )
        return next(line for line in result.stdout.splitlines() if line.startswith("SIGNED "))

    assert start() == start()


def test_an_empty_key_file_gets_a_new_key(copy):
    key_file(copy).write_text("", encoding="utf-8")
    assert main(["demo", "--db", str(copy), "--prepare-only"]) == 0
    assert len(key_file(copy).read_text(encoding="utf-8").strip()) == 64
    assert stat.S_IMODE(key_file(copy).stat().st_mode) == 0o600


def test_the_default_database_comes_from_the_environment(copy, monkeypatch):
    monkeypatch.setenv("LOS_DB", str(copy))
    data = copy.read_bytes()
    assert main(["demo", "--prepare-only"]) == 0
    assert copy.read_bytes() == data
    assert key_file(copy).is_file()


def test_the_default_database_is_in_var(copy, monkeypatch, served, tmp_path):
    (tmp_path / "var").mkdir()
    shutil.copy(copy, tmp_path / "var" / "demo.sqlite3")
    monkeypatch.chdir(tmp_path)
    assert main(["demo"]) == 0
    assert served == [("var/demo.sqlite3", "127.0.0.1", 8000)]
    assert (tmp_path / "var" / "demo.sqlite3.key").is_file()


def test_reset_makes_the_database_again_and_keeps_the_key(copy):
    conn = sqlite3.connect(copy)
    conn.execute("CREATE TABLE tester_mark (id INTEGER)")
    conn.commit()
    conn.close()
    key_file(copy).write_text("a" * 64, encoding="utf-8")
    assert main(["demo", "--db", str(copy), "--reset", "--prepare-only"]) == 0
    conn = sqlite3.connect(copy)
    assert conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'tester_mark'").fetchone() is None
    conn.close()
    assert key_file(copy).read_text(encoding="utf-8") == "a" * 64


@pytest.mark.parametrize("reset", [False, True])
def test_a_failed_build_leaves_no_part_of_a_database(tmp_path, monkeypatch, served, reset):
    db = tmp_path / "demo.sqlite3"
    if reset:
        db.write_bytes(b"the old database")
    monkeypatch.setattr(demo_data, "run", lambda args: 1)
    assert main(["demo", "--db", str(db), *(["--reset"] if reset else [])]) == 1
    assert served == []
    if reset:
        assert db.read_bytes() == b"the old database"
    assert [path.name for path in tmp_path.iterdir()] == ([db.name] if reset else [])
