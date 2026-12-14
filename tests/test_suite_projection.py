"""Checks for the native compatibility projection and its historical inputs."""

import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from los import suite_data

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def projection(tmp_path, monkeypatch):
    for name in ("projections", "inventory", "native/los/data/reference"):
        shutil.copytree(ROOT / "suite_data" / name, tmp_path / "suite_data" / name)
    shutil.copytree(ROOT / "data/reference", tmp_path / "data/reference")
    (tmp_path / "docs/institution").mkdir(parents=True)
    shutil.copy2(ROOT / "docs/institution/decisions.csv", tmp_path / "docs/institution/decisions.csv")
    # Release verification is tested by the import suite; these tests isolate projection checks.
    monkeypatch.setattr(suite_data, "verify_release", lambda root: None)
    return tmp_path


def test_projection_detects_drift_and_restores_exported_file(projection):
    assert suite_data.project_reference(projection) == 86
    path = projection / "data/reference/annual_tables.csv"
    original = path.read_bytes()
    path.write_bytes(original + b"dirty\n")
    with pytest.raises(ValueError, match="reference projection mismatch"):
        suite_data.project_reference(projection)
    assert suite_data.project_reference(projection, write=True) == 86
    assert path.read_bytes() == original
    path.unlink()
    assert suite_data.project_reference(projection, write=True) == 86
    assert path.read_bytes() == original


def test_extra_file_and_historical_drift_are_rejected(projection):
    extra = projection / "data/reference/extra.csv"
    extra.write_text("bad\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unexpected or missing reference files"):
        suite_data.project_reference(projection)
    extra.unlink()
    path = projection / "data/reference/delegations.csv"
    path.write_bytes(path.read_bytes().replace(b"u-appr1", b""))
    with pytest.raises(ValueError, match="historical input mismatch"):
        suite_data.project_reference(projection, write=True)


def test_selection_uses_half_open_edges_and_does_not_guess():
    settings = [
        {
            "key": "x",
            "unit": "USD",
            "rows": [
                {"start": "2026-01-01", "end": "2027-01-01", "status": "known", "value": "5.00"},
                {"start": "2027-01-01", "end": "2028-01-01", "status": "unknown", "value": None},
            ],
        }
    ]
    select = suite_data.select_setting
    assert select(settings, "x", date(2026, 12, 31), unit="USD") == "5.00"
    assert select(settings, "x", date(2027, 1, 1), unit="USD") is None
    assert select(settings, "x", date(2028, 1, 1), unit="USD") is None
    with pytest.raises(ValueError, match="unit mismatch"):
        select(settings, "x", date(2026, 1, 1), unit="percent")
    settings[0]["rows"][1]["start"] = "2026-12-31"
    with pytest.raises(ValueError, match="ambiguous"):
        select(settings, "x", date(2026, 12, 31), unit="USD")


def test_selection_of_shipped_ongoing_row():
    settings = json.loads((ROOT / "suite_data/projections/los.json").read_text())["settings"]
    assert suite_data.select_setting(settings, "policy.native.ybs_small_max_income", date(2027, 1, 1), unit="USD") == (
        "350000.00"
    )
    setting = next(s for s in settings if s["key"] == "policy.native.ybs_small_max_income")
    setting["rows"][0]["end"] = "unknown"
    assert suite_data.select_setting(settings, setting["key"], date(2027, 1, 1), unit="USD") is None
