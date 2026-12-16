"""Check identities and preserved boundaries in the interpretation crosswalk."""

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _table_rows(path: str, pattern: str) -> dict[str, list[str]]:
    rows = {}
    for line in (ROOT / path).read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if cells and re.fullmatch(pattern, cells[0]):
            assert cells[0] not in rows, f"duplicate row: {cells[0]}"
            rows[cells[0]] = cells
    return rows


def test_original_los_seeds_keep_native_identity_and_baseline_status():
    with (ROOT / "suite_data/inventory/issues.csv").open(encoding="utf-8", newline="") as stream:
        seeds = {row["seed_id"]: row for row in csv.DictReader(stream) if row["repository"] == "reg-driven-los-poc"}
    rows = _table_rows("docs/spec/rdd-suite.md", r"LOS-\d{3}")
    assert len(seeds) == 63
    assert set(rows) == set(seeds)
    for seed_id, seed in seeds.items():
        row = rows[seed_id]
        issue = seed["heading_or_file_id"]
        assert f"[{issue}](issues/{issue}.md)" in row[1]
        assert seed["baseline_status"] in row[1]
        issue_text = (ROOT / "docs/spec/issues" / f"{issue}.md").read_text(encoding="utf-8")
        native_ids = re.search(r"(?m)^spec_ids: (.*)$", issue_text)
        assert native_ids
        for native_id in re.findall(r"[A-Z]{1,3}-R?\d+[a-z]?|\d{3}", native_ids.group(1)):
            assert native_id in row[1]
        assert _step_path(row[2]).is_file()
        assert len(row) == 5
        assert row[3] and row[4]
        assert seed["lender_decision"] in row[1]


def _step_path(number: str) -> Path:
    locations = [ROOT / "plans/rdd-origination/steps", ROOT / "plans/archive/rdd-origination/steps"]
    present = [path for path in locations if path.is_dir()]
    assert len(present) == 1
    steps = present[0]
    matches = list(steps.glob(f"{number}.md" if "-" in number else f"{number}-*.md"))
    assert len(matches) == 1
    step_id = re.search(r"(?m)^id: (\S+)$", matches[0].read_text(encoding="utf-8"))
    assert step_id and step_id.group(1) == matches[0].stem
    assert (
        sum(
            bool(re.search(rf"(?m)^id: {re.escape(step_id.group(1))}$", path.read_text(encoding="utf-8")))
            for path in steps.glob("*.md")
        )
        == 1
    )
    return matches[0]


def test_all_decisions_have_fixture_owner_and_fallback():
    rows = _table_rows("docs/institution/rdd-decisions.md", r"D\d{2}")
    assert set(rows) == {f"D{i:02d}" for i in range(1, 26)}
    projection = json.loads((ROOT / "suite_data/projections/los.json").read_text(encoding="utf-8"))
    keys = {setting["key"] for setting in projection["settings"]}
    for cells in rows.values():
        assert len(cells) == 4
        assert all(cells[1:])
        assert re.match(r"\d{2}[a-z]?(?:, \d{2}[a-z]?)?\b", cells[3])
        assert any(key.startswith(f"lender.{cells[0].lower()}.") for key in keys)


def test_held_interpretations_and_history_are_explicit():
    text = (ROOT / "docs/spec/rdd-suite.md").read_text(encoding="utf-8")
    for term in ("AR-05", "DL-15", "N-05", "P-16", "MI-2", "AUD-AMOUNT", "AUD-DATES"):
        assert term in text
    assert "Compliance held both for missing applicable limit" in text
    assert "local provisional baseline selects 2.500 and `not_hpml`" in text
    assert "local baseline selects 1.500 and `hpml`" in text
    assert "fixtures describe the planned" in text
    decisions = (ROOT / "docs/institution/rdd-decisions.md").read_text(encoding="utf-8")
    assert "OI-10's historical blanket exclusions do not remove MLA or origination escrow" in decisions
    assert "does not rewrite historic facts" in decisions
