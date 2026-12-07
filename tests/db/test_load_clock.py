"""Tests that `los load` sets the demonstration clock from the seed settings (finding F-01, decision D-6)."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

from los.cli import main
from los.db.connection import connect
from los.operations.registry import open_session

FIXTURE_SEED = Path(__file__).resolve().parents[1] / "fixtures" / "seed"
DEMO_NOW = "2027-03-03T09:00:00-06:00"


def settings_of(db):
    conn = connect(db)
    try:
        return {row["key"]: row["value"] for row in conn.execute("SELECT key, value FROM app_setting").fetchall()}
    finally:
        conn.close()


def seed_with_settings(tmp_path, text):
    folder = tmp_path / "seed" / "00-institution"
    folder.mkdir(parents=True)
    (folder / "settings.csv").write_text(text, encoding="utf-8")
    return str(tmp_path / "seed")


def test_a_load_of_the_seed_sets_the_demonstration_clock(tmp_path):
    db = tmp_path / "demo.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    assert settings_of(db)["demo_now"] == DEMO_NOW
    with open_session(db) as rt:
        assert rt.clock.now() == datetime.fromisoformat(DEMO_NOW)
        assert rt.clock.today() == date(2027, 3, 3)


def test_the_seed_rows_are_stamped_with_the_demonstration_clock(tmp_path):
    db = tmp_path / "demo.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    conn = connect(db)
    try:
        stamps = [row[0] for row in conn.execute("SELECT DISTINCT created_at FROM application").fetchall()]
    finally:
        conn.close()
    assert stamps == [DEMO_NOW]


def test_a_seed_folder_with_no_settings_file_leaves_the_clock_unset(tmp_path):
    db = tmp_path / "plain.sqlite3"
    assert main(["load", "--db", str(db), "--seed", str(FIXTURE_SEED)]) == 0
    assert "demo_now" not in settings_of(db)


def test_the_option_no_clock_does_not_set_the_clock(tmp_path):
    db = tmp_path / "real.sqlite3"
    seed = seed_with_settings(tmp_path, f"key,value\ndemo_now,{DEMO_NOW}\nother,text\n")
    assert main(["load", "--db", str(db), "--seed", seed, "--no-clock"]) == 0
    assert settings_of(db) == {"other": "text"}


@pytest.mark.parametrize(
    "text",
    [
        "name,value\ndemo_now,2027-03-03T09:00:00-06:00\n",
        "key,value\ndemo_now,not-a-time\n",
        "key,value\ndemo_now,2027-03-03T09:00:00\n",
        "key,value\n,x\n",
    ],
)
def test_a_wrong_settings_file_stops_the_load(tmp_path, capsys, text):
    seed = seed_with_settings(tmp_path, text)
    assert main(["load", "--db", str(tmp_path / "bad.sqlite3"), "--seed", seed]) == 1
    assert "load failed: settings.csv" in capsys.readouterr().out
