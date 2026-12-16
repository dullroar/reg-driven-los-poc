"""Reader entry points retain the released directory and usable setup."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_executive_overview_names_all_released_domains_and_authorities():
    readme = (ROOT / "README.md").read_text()
    assert "https://github.com/dullroar/rdd-foundation" in readme
    assert "https://github.com/dullroar/rdd-playbook" in readme
    assert "https://github.com/dullroar/compliance_poc" in readme
    text = (ROOT / "docs/executive-overview.md").read_text()
    directory = json.loads((ROOT / "suite_data/contracts/directory.json").read_text())
    for row in directory["domains"]:
        assert f"{row['heading']} — {row['name']}" in text
        assert row["authority_url"] in text
    assert "AUD — Cross-Regime Audit" in text
    assert directory["auditor"]["policy_url"] in text
    assert "TILA / Reg Z" in text


def test_setup_and_executive_entry_points():
    readme = (ROOT / "README.md").read_text()
    guide = (ROOT / "GETTING_STARTED.md").read_text()
    for path in (
        "GETTING_STARTED.md",
        "docs/executive-overview.md",
        "docs/executive-briefing.pptx",
        "docs/executive-briefing.md",
    ):
        assert f"]({path})" in readme
        assert (ROOT / path).is_file()
    for command in (
        "uv sync",
        "los init-db",
        "los load",
        "los serve",
        "los serve-api",
        "los api call",
        "scripts/dev.py check",
        "test-cases/run.py",
    ):
        assert command in guide
    for term in ("RDD_REVIEW_ROOT", "RDD_REVIEW_PYTHON", "reset", "unavailable", "Foundation"):
        assert term in guide
    assert "```mermaid" in readme
