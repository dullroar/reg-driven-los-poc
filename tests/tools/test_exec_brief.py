"""Adversarial checks of visible directory and hyperlink binding."""

import importlib.util
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("check_exec_brief", ROOT / "scripts/check_exec_brief.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def fixture(tmp_path):
    for name in (
        "suite_data/contracts/directory.json",
        "docs/executive-overview.md",
        "docs/executive-briefing.md",
        "docs/executive-briefing.pptx",
    ):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    return tmp_path


def mutate_zip(path, member, before, after):
    with zipfile.ZipFile(path) as src:
        entries = {name: src.read(name) for name in src.namelist()}
    assert before in entries[member]
    entries[member] = entries[member].replace(before, after, 1)
    with zipfile.ZipFile(path, "w") as dst:
        for name, data in entries.items():
            dst.writestr(name, data)


def test_complete_deck_and_text(tmp_path):
    assert checker.validate(fixture(tmp_path)) == []


def test_missing_expansion_fails(tmp_path):
    root = fixture(tmp_path)
    path = root / "docs/executive-overview.md"
    changed = path.read_text().replace("ELIG — Borrower Eligibility and Scope of Financing", "ELIG — Eligibility")
    path.write_text(changed)
    assert any("elig" in e for e in checker.validate(root))


def test_mismatched_deck_link_fails(tmp_path):
    root = fixture(tmp_path)
    mutate_zip(
        root / "docs/executive-briefing.pptx",
        "ppt/slides/_rels/slide13.xml.rels",
        b"https://www.ecfr.gov/current/title-12/part-613",
        b"https://example.org/wrong",
    )
    assert any("elig" in e for e in checker.validate(root))


def test_hidden_directory_slide_fails(tmp_path):
    root = fixture(tmp_path)
    mutate_zip(root / "docs/executive-briefing.pptx", "ppt/slides/slide13.xml", b"<p:sld ", b'<p:sld show="0" ')
    assert any("hidden slide" in e for e in checker.validate(root))
