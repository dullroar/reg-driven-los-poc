"""Checks for the native compatibility projection and its historical inputs."""

import importlib.util
import json
import shutil
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from los import suite_data
from los.calendars import BD_G, BD_P, Calendars, is_business_day
from los.params import Params, load_parameters

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def projection(tmp_path, monkeypatch):
    for name in ("projections", "inventory", "config", "native/los/data/reference"):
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


def test_trid_precise_calendar_uses_the_released_legal_date_column(projection):
    assert suite_data.project_reference(projection) == 86
    calendars = Calendars.from_reference(projection / "data/reference")
    friday = date(2026, 7, 3)
    saturday = date(2026, 7, 4)
    assert is_business_day(friday, BD_P, calendars)
    assert not is_business_day(friday, BD_G, calendars)
    assert not is_business_day(saturday, BD_P, calendars)

    path = projection / "suite_data/projections/los.json"
    data = json.loads(path.read_text())
    setting = next(item for item in data["settings"] if item["key"] == "trid.precise.legal_holidays")
    setting["rows"][0]["value"].remove(saturday.isoformat())
    setting["rows"][0]["value"].append(friday.isoformat())
    path.write_bytes(suite_data._canonical(data))
    with pytest.raises(ValueError, match="TRID legal holiday dates disagree"):
        suite_data.project_reference(projection, write=True)


@pytest.mark.parametrize("suffix", ["creditor_open_days", "holidays_closures", "precise_calendar_separate"])
@pytest.mark.parametrize("mutation", ["projection_only", "both_changed", "missing"])
def test_d19_default_requires_each_supported_source_row(projection, suffix, mutation):
    key = "lender.d19." + suffix
    assert suite_data.project_reference(projection) == 86
    paths = [projection / "suite_data/projections/los.json"]
    if mutation == "both_changed":
        paths.append(projection / "suite_data/config/lending.json")
    for path in paths:
        data = json.loads(path.read_bytes())
        if mutation == "missing":
            data["settings"] = [item for item in data["settings"] if item["key"] != key]
        else:
            item = next(item for item in data["settings"] if item["key"] == key)
            item["rows"][0]["value"] = "changed unsupported default"
        path.write_bytes(suite_data._canonical(data))
    with pytest.raises(ValueError, match="D19 default"):
        suite_data.project_reference(projection, write=True)


def test_calendar_reference_reader_remains_available_without_any_release(tmp_path):
    reference = tmp_path / "reference"
    reference.mkdir()
    shutil.copy2(ROOT / "data/reference/holidays.csv", reference / "holidays.csv")
    shutil.copy2(ROOT / "data/reference/office_closed.csv", reference / "office_closed.csv")
    calendars = Calendars.from_reference(reference)
    assert not is_business_day(date(2026, 7, 3), BD_G, calendars)
    assert is_business_day(date(2026, 7, 3), BD_P, calendars)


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


def test_optional_catalog_fragment_requires_schema_columns(projection):
    path = projection / "data/reference/system_tables.d/rdd.csv"
    path.write_text("table,column,description\nevent,source,Source of event\n", encoding="utf-8")
    assert suite_data.project_reference(projection) == 86
    path.write_text("table,column,description,threshold\nevent,source,Source of event,10\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid schema fragment"):
        suite_data.project_reference(projection)


def test_ybs_local_fragment_is_named_and_sealed_native_catalog_stays_checked(projection):
    local = projection / "data/reference/attributes.d/rdd-ybs.csv"
    assert suite_data.project_reference(projection) == 86
    original = local.read_bytes()
    local.write_bytes(original.replace(b"entity,attribute,", b"entity,wrong,"))
    with pytest.raises(ValueError, match="invalid schema fragment"):
        suite_data.project_reference(projection)
    local.write_bytes(original)
    sealed = projection / "data/reference/attributes.d/a11-ybs-scope.csv"
    sealed.write_bytes(sealed.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="reference projection mismatch"):
        suite_data.project_reference(projection)


@pytest.mark.parametrize(
    ("name", "original", "changed", "expected"),
    [
        ("ybs_young_max_age", "35", "34", 34),
        ("ybs_beginning_max_years", "10", "9", 9),
        ("ybs_small_max_income", "350000.00", "360000.00", Decimal("360000.00")),
    ],
)
def test_p5_registry_value_changes_only_the_projected_value(projection, conn, name, original, changed, expected):
    path = projection / "suite_data/projections/los.json"
    registry = json.loads(path.read_text(encoding="utf-8"))
    setting = next(item for item in registry["settings"] if item["key"] == f"policy.native.{name}")
    setting["rows"][0]["value"] = changed
    path.write_bytes(suite_data._canonical(registry))
    native = projection / "data/reference/parameters/base.csv"
    old = native.read_bytes()
    with pytest.raises(ValueError, match="reference projection mismatch"):
        suite_data.project_reference(projection)
    suite_data.project_reference(projection, write=True)
    assert native.read_bytes() == old.replace(
        f"{name},regulatory,{original},".encode(), f"{name},regulatory,{changed},".encode()
    )
    load_parameters(conn, projection / "data/reference")
    params = Params(conn)
    assert params.get(name, date(2023, 12, 31)) is None
    assert params.get(name, date(2024, 1, 1))[0] == expected
    assert params.get(name, date(2027, 1, 1))[0] == expected
    setting["rows"][0]["end"] = "unknown"
    path.write_bytes(suite_data._canonical(registry))
    with pytest.raises(ValueError, match="unsupported window"):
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


def test_inventory_detects_new_source_and_strict_refuses_unconverted(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("check_rdd_coverage", ROOT / "scripts/check_rdd_coverage.py")
    check_rdd_coverage = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check_rdd_coverage)
    for name in ("inventory", "projections"):
        shutil.copytree(ROOT / "suite_data" / name, tmp_path / "suite_data" / name)
    shutil.copytree(ROOT / "src/los", tmp_path / "src/los", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "data/reference", tmp_path / "data/reference")
    shutil.copytree(ROOT / "tests/api", tmp_path / "tests/api", ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / "docs").mkdir()
    monkeypatch.setattr(check_rdd_coverage, "ROOT", tmp_path)
    monkeypatch.setattr(check_rdd_coverage, "verify_release", lambda root: None)
    monkeypatch.setattr("sys.argv", ["check_rdd_coverage.py", "--write"])
    assert check_rdd_coverage.main() == 0
    monkeypatch.setattr("sys.argv", ["check_rdd_coverage.py", "--strict"])
    assert check_rdd_coverage.main() == 1
    registry = tmp_path / "suite_data/projections/los.json"
    data = json.loads(registry.read_text(encoding="utf-8"))
    decision = next(setting for setting in data["settings"] if setting["key"].startswith("lender."))
    decision["scope"] = "changed"
    registry.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["check_rdd_coverage.py", "--inventory"])
    assert check_rdd_coverage.main() == 1
    shutil.copy2(ROOT / "suite_data/projections/los.json", registry)
    rule = next((tmp_path / "src/los/rules").glob("ar*.py"))
    rule.write_text(rule.read_text(encoding="utf-8") + "\n# A formatting-only change.\n", encoding="utf-8")
    assert check_rdd_coverage.main() == 0
    (tmp_path / "src/los/rules/ar99_new.py").write_text("THRESHOLD = 37\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["check_rdd_coverage.py", "--inventory"])
    assert check_rdd_coverage.main() == 1
    monkeypatch.setattr("sys.argv", ["check_rdd_coverage.py", "--write"])
    assert check_rdd_coverage.main() == 1


def test_inventory_validates_an_explicit_mapped_reader():
    spec = importlib.util.spec_from_file_location("check_rdd_coverage", ROOT / "scripts/check_rdd_coverage.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    row = {
        "kind": "setting",
        "key": "example",
        "path": "example",
        "sha256": "a",
        "evidence": "",
        "reader": "src/los/workflow/decision.py:_eligible_delegations",
        "test": "tests/api/test_parameters.py:test_delegations_list_money_as_text",
        "status": "mapped",
        "owner": "reviewer",
        "reason": "Evidence reviewed.",
    }
    assert module.validate_mapping(ROOT, [row], [row]) == 0
    row["test"] = "tests/api/test_parameters.py:no_such_test"
    with pytest.raises(ValueError, match="invalid mapped test"):
        module.validate_mapping(ROOT, [row], [row])
