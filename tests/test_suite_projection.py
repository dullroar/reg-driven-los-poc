"""Checks for the native compatibility projection and its historical inputs."""

import importlib.util
import json
import shutil
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

import los.rules  # noqa: F401
from los import suite_data
from los.calendars import BD_G, BD_P, Calendars, is_business_day
from los.db.loader import load_reference
from los.deadlines.engine import deadlines_of
from los.deadlines.notice_clocks import warnings
from los.params import Params, load_parameters
from los.reports.regimes import regime_statuses
from los.rules.base import DictSource, RuleContext, evaluate
from los.runtime import runtime_for
from los.services import scorecard
from los.workflow.events import record_event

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


def test_projected_review_lead_reaches_warning_and_regime_report(projection, conn, catalog, clock):
    path = projection / "suite_data/projections/los.json"
    registry = json.loads(path.read_bytes())
    setting = next(item for item in registry["settings"] if item["key"] == "policy.native.deadline_warning_lead_days")
    setting["rows"][0]["value"] = "7"
    path.write_bytes(suite_data._canonical(registry))
    reference = projection / "data/reference"
    base = reference / "parameters/base.csv"
    original = base.read_bytes()
    with pytest.raises(ValueError, match="reference projection mismatch"):
        suite_data.project_reference(projection)
    suite_data.project_reference(projection, write=True)
    assert base.read_bytes() == original.replace(
        b"deadline_warning_lead_days,institution,5,", b"deadline_warning_lead_days,institution,7,"
    )

    load_reference(conn, reference)
    load_parameters(conn, reference)
    rt = runtime_for(conn, catalog, clock, reference)
    stamp = clock.now().isoformat()
    conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('APP1', ?, 'setup')", (stamp,))
    event = record_event(rt, "APP1", "state_changed", by="setup", payload={})
    conn.execute(
        "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at,"
        " status, class, note, created_at) VALUES ('APP1', 'DL-08', ?, 'APP1', '2027-03-08', 'open', 'M', '', ?)",
        (event.event_id, stamp),
    )
    warnings(rt, "APP1")
    mandatory, internal = sorted(deadlines_of(rt, "APP1"), key=lambda item: item.cls)
    assert (mandatory.cls, mandatory.due_at) == ("M", date(2027, 3, 8))
    assert (internal.cls, internal.due_at) == ("O", date(2027, 3, 1))
    ecoa = next(item for item in regime_statuses(rt, "APP1") if item.regime_id == "ecoa")
    assert any(reason.rule == "DL-08" and "deadline is near" in reason.text for reason in ecoa.reasons)
    setting["selector"] = "origination_date"
    path.write_bytes(suite_data._canonical(registry))
    with pytest.raises(ValueError, match="invalid P-10 setting metadata"):
        suite_data.project_reference(projection, write=True)


class _ProjectedSource(DictSource):
    """A rule source whose parameters come from the loaded database, as in the product."""

    def __init__(self, conn, facts, children, parents):
        super().__init__(facts, children, parents, {}, {})
        self._params_reader = Params(conn)

    def param(self, name, as_of):
        found = self._params_reader.get(name, as_of)
        return None if found is None else (found[0], str(found[1]))


def _ar15(conn, exposures, as_of, requests=("1000000.00",), missing_borrower=False):
    """Run AR-15 for borrower A. With `missing_borrower`, borrower B has no recorded exposure."""
    facts = {("application_party", "AP1"): {"role": "applicant"}}
    parents = {("application_party", "AP1", "party"): "A"}
    children = {("application", "APP1", "application_party"): ["AP1"], ("application", "APP1", "credit_request"): []}
    if missing_borrower:
        facts[("application_party", "AP2")] = {"role": "borrower"}
        parents[("application_party", "AP2", "party")] = "B"
        children[("application", "APP1", "application_party")].append("AP2")
    facts[("party", "A")] = {"existing_exposure": Decimal(exposures)}
    for number, amount in enumerate(requests, start=1):
        facts[("credit_request", f"CR{number}")] = {"requested_amount": Decimal(amount)}
        children[("application", "APP1", "credit_request")].append(f"CR{number}")
    ctx = RuleContext(_ProjectedSource(conn, facts, children, parents), as_of)
    return evaluate("AR-15", ctx, "APP1")


def _set_hold_limit(projection, **row_changes):
    path = projection / "suite_data/projections/los.json"
    registry = json.loads(path.read_bytes())
    setting = next(item for item in registry["settings"] if item["key"] == "policy.native.internal_hold_limit_pct")
    setting["rows"][0].update(row_changes)
    path.write_bytes(suite_data._canonical(registry))


def test_projected_hold_limit_reaches_ar15_warning_only(projection, conn):
    reference = projection / "data/reference"
    base = reference / "parameters/base.csv"
    original = base.read_bytes()
    suite_data.project_reference(projection)
    _set_hold_limit(projection, value="12")
    with pytest.raises(ValueError, match="reference projection mismatch"):
        suite_data.project_reference(projection)
    suite_data.project_reference(projection, write=True)
    assert base.read_bytes() == original.replace(
        b"internal_hold_limit_pct,institution,10,", b"internal_hold_limit_pct,institution,12,"
    )
    # Load the projected 12 percent value (24,000,000), then check the outcome and the amounts.
    load_parameters(conn, reference)
    changed = {}
    for as_of in (date(2025, 12, 31), date(2026, 1, 1), date(2027, 3, 1)):
        changed[as_of] = _ar15(conn, "21000000.00", as_of)
    # Before the effective date the parameter is absent and the rule cannot decide.
    assert changed[date(2025, 12, 31)].outcome == "indeterminate"
    for as_of in (date(2026, 1, 1), date(2027, 3, 1)):
        result = changed[as_of]
        assert result.outcome == "within_limit"
        assert result.details["over_internal_hold_limit"] is False  # 12 percent of 200,000,000 is 24,000,000
        assert result.details["borrower_total"] == "22000000.00"
        assert result.details["limit"] == "30000000.00"
    # The released 10 percent value (20,000,000) gives a warning for the same total and the same outcome.
    assert Decimal(changed[date(2027, 3, 1)].details["borrower_total"]) > Decimal("20000000.00")

    # Lower-bound branch: borrower A is over the limit and borrower B has no recorded exposure.
    # The released 10 percent value is 20,000,000; the synthetic 20 percent value is 40,000,000.
    def lower_bound(value):
        _set_hold_limit(projection, value=value)
        suite_data.project_reference(projection, write=True)
        conn.execute("DELETE FROM parameter")
        load_parameters(conn, reference)
        return _ar15(conn, "31000000.00", date(2027, 3, 1), requests=(), missing_borrower=True)

    released_result = lower_bound("10")
    synthetic_result = lower_bound("20")
    for result in (released_result, synthetic_result):
        assert result.outcome == "over_limit"
        assert result.details["total_is_lower_bound"] is True
        assert result.details["borrower_total"] == "31000000.00"
        assert result.details["limit"] == "30000000.00"
        assert result.missing_facts == ("party:B:existing_exposure",)
    assert released_result.details["over_internal_hold_limit"] is True
    assert synthetic_result.details["over_internal_hold_limit"] is False


def test_released_hold_limit_warns_over_ten_percent(projection, conn):
    suite_data.project_reference(projection, write=True)
    load_parameters(conn, projection / "data/reference")
    result = _ar15(conn, "21000000.00", date(2027, 3, 1))
    assert result.outcome == "within_limit"
    assert result.details["over_internal_hold_limit"] is True
    assert result.details["limit"] == "30000000.00"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"value": "-1"}, "invalid P-9 decimal value"),
        ({"value": "100.01"}, "percent range"),
        ({"value": "ten"}, "invalid P-9 decimal value"),
        ({"value": "10%"}, "invalid P-9 decimal value"),
        ({"value": 10}, "invalid P-9 decimal value"),
        ({"status": "unknown"}, "unknown or has an unsupported window"),
        ({"end": "2027-01-01"}, "unknown or has an unsupported window"),
        ({"start": "2026-02-01"}, "native metadata does not match"),
        ({"start": "not-a-date"}, "effective date"),
    ],
)
def test_malformed_hold_limit_cannot_replace_the_checked_parameter(projection, change, message):
    base = projection / "data/reference/parameters/base.csv"
    original = base.read_bytes()
    _set_hold_limit(projection, **change)
    with pytest.raises(ValueError, match=message):
        suite_data.project_reference(projection, write=True)
    assert base.read_bytes() == original


@pytest.mark.parametrize("field", ["selector", "unit", "type", "scope", "kind"])
def test_hold_limit_metadata_must_match(projection, field):
    path = projection / "suite_data/projections/los.json"
    registry = json.loads(path.read_bytes())
    setting = next(item for item in registry["settings"] if item["key"] == "policy.native.internal_hold_limit_pct")
    setting[field] = "changed"
    path.write_bytes(suite_data._canonical(registry))
    with pytest.raises(ValueError, match="invalid P-9 setting metadata"):
        suite_data.project_reference(projection, write=True)


def _set_scorecard(projection, name, **row_changes):
    path = projection / "suite_data/projections/los.json"
    registry = json.loads(path.read_bytes())
    setting = next(item for item in registry["settings"] if item["key"] == f"policy.native.{name}")
    setting["rows"][0].update(row_changes)
    path.write_bytes(suite_data._canonical(registry))


def _scorecard_result(projection, conn, catalog, clock, score, amount="200000.00"):
    """Load the projected files, read the limits with the service reader and recommend."""
    reference = projection / "data/reference"
    conn.execute("DELETE FROM parameter")
    load_parameters(conn, reference)
    rt = runtime_for(conn, catalog, clock, reference)
    limits = scorecard.read_limits(rt)
    assert limits is not None
    borrower = scorecard.Borrower(party_id="P1", individual=True, score=score)
    return limits, scorecard.recommend(Decimal(amount), [borrower], limits).result


def test_released_scorecard_file_equals_the_projection(projection):
    suite_data.project_reference(projection)
    path = "data/reference/parameters/d04-scorecard.csv"
    assert (projection / path).read_bytes() == (ROOT / path).read_bytes()
    assert (ROOT / path).read_bytes() == (ROOT / "suite_data/native/los" / path).read_bytes()


@pytest.mark.parametrize(
    ("name", "value", "score", "amount", "released", "changed"),
    [
        ("scorecard_enabled", "false", 800, "200000.00", "approve", "not_scored"),
        ("scorecard_max_amount", "150000.00", 800, "200000.00", "approve", "not_scored"),
        ("scorecard_approve_min_score", "790", 750, "200000.00", "approve", "refer"),
        ("scorecard_refer_min_score", "700", 680, "200000.00", "refer", "decline"),
    ],
)
def test_projected_scorecard_setting_changes_the_recommendation(
    projection, conn, catalog, clock, name, value, score, amount, released, changed
):
    path = projection / "data/reference/parameters/d04-scorecard.csv"
    original = path.read_bytes()
    suite_data.project_reference(projection)
    limits, result = _scorecard_result(projection, conn, catalog, clock, score, amount)
    assert (limits, result) == (
        scorecard.Limits(True, Decimal("250000.00"), 720, 660),
        released,
    )
    _set_scorecard(projection, name, value=value)
    with pytest.raises(ValueError, match="reference projection mismatch"):
        suite_data.project_reference(projection)
    suite_data.project_reference(projection, write=True)
    assert path.read_bytes() != original
    assert _scorecard_result(projection, conn, catalog, clock, score, amount)[1] == changed


@pytest.mark.parametrize(
    ("name", "change", "message"),
    [
        ("scorecard_enabled", {"value": "yes"}, "invalid P-15 boolean value"),
        ("scorecard_enabled", {"value": True}, "invalid P-15 boolean value"),
        ("scorecard_max_amount", {"value": "250000"}, "invalid P-15 decimal value"),
        ("scorecard_max_amount", {"value": "-1.00"}, "invalid P-15 decimal value"),
        ("scorecard_approve_min_score", {"value": "72.5"}, "invalid P-15 integer value"),
        ("scorecard_refer_min_score", {"value": "abc"}, "invalid P-15 integer value"),
        ("scorecard_refer_min_score", {"value": 660}, "invalid P-15 integer value"),
        ("scorecard_enabled", {"status": "unknown"}, "unknown or has an unsupported window"),
        ("scorecard_max_amount", {"end": "2027-01-01"}, "unknown or has an unsupported window"),
        ("scorecard_approve_min_score", {"start": "2026-01-01"}, "native metadata does not match"),
        ("scorecard_refer_min_score", {"start": "not-a-date"}, "effective date"),
    ],
)
def test_malformed_scorecard_setting_cannot_replace_the_checked_file(projection, name, change, message):
    path = projection / "data/reference/parameters/d04-scorecard.csv"
    original = path.read_bytes()
    _set_scorecard(projection, name, **change)
    with pytest.raises(ValueError, match=message):
        suite_data.project_reference(projection, write=True)
    assert path.read_bytes() == original


@pytest.mark.parametrize("field", ["selector", "unit", "type", "scope", "kind"])
@pytest.mark.parametrize("name", ["scorecard_enabled", "scorecard_max_amount", "scorecard_approve_min_score"])
def test_scorecard_metadata_must_match(projection, name, field):
    path = projection / "suite_data/projections/los.json"
    registry = json.loads(path.read_bytes())
    setting = next(item for item in registry["settings"] if item["key"] == f"policy.native.{name}")
    setting[field] = "changed"
    path.write_bytes(suite_data._canonical(registry))
    with pytest.raises(ValueError, match="invalid P-15 setting metadata"):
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
    receipt = json.loads((ROOT / "src/los/rdd_reader_deltas.json").read_text(encoding="utf-8"))
    for group in receipt["groups"]:
        if group["status"] == "verified":
            target = tmp_path / group["focused_test"]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / group["focused_test"], target)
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
