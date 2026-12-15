"""The offline decision catalog fails closed on ambiguous metadata."""

import json
from datetime import date

import pytest

from los.rdd_continuity import load_continuity_overlay, select_continuity_overlay


def test_catalog_validation_and_half_open_selection(tmp_path):
    directory = tmp_path / "docs"
    directory.mkdir()
    path = directory / "rdd-continuity-decisions.json"
    row = {
        "key": "example",
        "row_id": "example-1",
        "effective_start": "2026-01-01",
        "effective_end": "2027-07-01",
        "value": "1",
        "authority_class": "institutional_policy",
        "citation": "Example policy",
        "source_url": "https://www.ecfr.gov/current/title-12",
        "verified_snapshot_date": "2026-12-15",
        "extrapolation_method": "None",
        "counsel_review_required_before_production": True,
        "rationale": "Demo decision.",
    }
    path.write_text(json.dumps([row]))
    rows = load_continuity_overlay(tmp_path)
    assert select_continuity_overlay(rows, "example", date(2027, 6, 30)) == row
    assert select_continuity_overlay(rows, "example", date(2027, 7, 1)) is None
    path.write_text(json.dumps([row, dict(row, row_id="example-2")]))
    with pytest.raises(ValueError, match="overlapping"):
        load_continuity_overlay(tmp_path)
    path.write_text(json.dumps([dict(row, source_url="https://example.com")]))
    with pytest.raises(ValueError, match="source"):
        load_continuity_overlay(tmp_path)


def test_catalog_covers_pinned_law_and_unknown_settings():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    settings = json.loads((root / "suite_data/config/lending.json").read_text())["settings"]
    required = {s["key"] for s in settings if s["kind"] == "law" or any(r["status"] == "unknown" for r in s["rows"])}
    assert required <= {row["key"] for row in load_continuity_overlay(root)}


def test_selected_sources_and_mla_dates():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rows = load_continuity_overlay(root)
    mla = [r for r in rows if r["key"].startswith("mla.")]
    assert len(mla) == 5
    assert all(r["effective_start"] == "2016-10-03" and r["verified_snapshot_date"].startswith("2026-") for r in mla)
    proxies = [r for r in rows if r["authority_class"] == "cpi_extrapolation"]
    assert len(proxies) == 2
    assert all(r["source_url"] == "https://www.bls.gov/news.release/archives/cpi_12102026.htm" for r in proxies)
    grace = next(r for r in rows if r["key"] == "atr.qm.small_creditor.asset_threshold.grace")
    assert grace["source_url"].endswith("/FR-2026-01-07/pdf/2026-00085.pdf")
