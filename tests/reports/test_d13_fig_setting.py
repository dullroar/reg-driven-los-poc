"""Annual FIG output requires the matching released overview and sealed local layout."""

import shutil
from pathlib import Path

import pytest

from los.reports import hmda
from los.reports.hmda_fig_layout import load_guide, load_scoped_guide
from tests.review.test_d15_policy_release import bind_modified

ROOT = Path(__file__).resolve().parents[2]
KEY = "hmda.fig.overview_by_reporting_year"


def _copy_reference(tmp_path):
    shutil.copytree(ROOT / "data/reference", tmp_path / "data/reference")
    (tmp_path / "docs/institution").mkdir(parents=True)
    shutil.copy2(ROOT / "docs/institution/decisions.csv", tmp_path / "docs/institution/decisions.csv")


@pytest.mark.parametrize("year", [2026, 2027])
def test_runtime_uses_the_supported_annual_overview_without_filing_claim(rt, year):
    guide = load_scoped_guide(rt, year)
    assert guide is not None and guide.year == year
    result = hmda.lar_file(rt, str(year), by="u-compliance", user_roles=["compliance"], draft=True)
    assert result["guide"]["year"] == year
    assert result["draft"] is True
    assert result["content"]
    assert rt.conn.execute("SELECT count(*) FROM hmda_external_submission").fetchone()[0] == 0


def test_adjacent_unsupported_years_stay_held(rt):
    for year in (2025, 2028):
        assert load_scoped_guide(rt, year) is None
        result = hmda.lar_file(rt, str(year), by="u-compliance", user_roles=["compliance"], draft=True)
        assert result["guide"] is None and result["filing_review"] == "unsupported_year"
        assert result["content"] == "" and result["draft"] is True


@pytest.mark.parametrize("kind", ["changed", "missing", "layout", "unbound"])
def test_changed_or_missing_overview_holds_runtime_output(rt, tmp_path, monkeypatch, kind):
    assert load_scoped_guide(rt, 2026) is not None
    if kind == "changed":
        bind_modified(rt, tmp_path, monkeypatch, key=KEY, action="changed")
        _copy_reference(tmp_path)
        rt.reference_dir = tmp_path / "data/reference"
    elif kind in {"missing", "layout"}:
        shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
        shutil.copytree(ROOT / "suite_data", tmp_path / "suite_data")
        _copy_reference(tmp_path)
        if kind == "missing":
            (tmp_path / "suite_data/projections/los.json").unlink()
        else:
            layout = tmp_path / "data/reference/hmda_fig_layout_2026_2027.json"
            layout.write_bytes(layout.read_bytes() + b" ")
        rt.reference_dir = tmp_path / "data/reference"
    else:
        rt.conn.execute("DELETE FROM rdd_binding")
    assert load_scoped_guide(rt, 2026) is None
    assert hmda.lar_text(rt, "2026", [], withheld=False) == ("", [])
    result = hmda.lar_file(rt, "2026", by="u-compliance", user_roles=["compliance"], draft=True)
    assert result["filing_review"] == "source_unavailable" and result["content"] == ""
    if kind == "changed":
        assert load_scoped_guide(rt, 2027) is not None
    # Offline parsing has no release binding and makes no runtime reporting claim.
    assert load_guide(ROOT / "data/reference", 2026) is not None
