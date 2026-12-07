"""`scripts/gen_api_docs.py` writes the two copies of the API description, and finds a stale copy."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def gen():
    spec = importlib.util.spec_from_file_location("gen_api_docs", ROOT / "scripts" / "gen_api_docs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def root(tmp_path, gen) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "api.md").write_text(f"# API\n\nBefore.\n\n{gen.BEGIN}\nold\n{gen.END}\n\nAfter.\n")
    return tmp_path


def test_it_writes_the_two_files_and_then_the_check_passes(gen, root):
    assert gen.main(["--check", "--root", str(root)]) == 1
    assert gen.main(["--root", str(root)]) == 0
    assert gen.main(["--check", "--root", str(root)]) == 0
    text = (root / "docs" / "openapi.json").read_text()
    assert text == json.dumps(json.loads(text), indent=2, sort_keys=True) + "\n"
    page = (root / "docs" / "api.md").read_text()
    assert page.startswith(f"# API\n\nBefore.\n\n{gen.BEGIN}\n| Operation |")
    assert page.endswith(f"{gen.END}\n\nAfter.\n")
    assert "| `system.health` | GET | `/api/v1/health` | no user needed |" in page


@pytest.mark.parametrize("name", ["openapi.json", "api.md"])
def test_the_check_finds_a_stale_file_and_writes_nothing(gen, root, name, capsys):
    gen.main(["--root", str(root)])
    path = root / "docs" / name
    stale = path.read_text().replace("system.health", "system.old")
    path.write_text(stale)
    assert gen.main(["--check", "--root", str(root)]) == 1
    assert path.read_text() == stale
    assert f"docs/{name}" in capsys.readouterr().out


def test_a_page_with_no_markers_is_a_problem(gen, root, capsys):
    (root / "docs" / "api.md").write_text("# API\n")
    assert gen.main(["--root", str(root)]) == 1
    assert "marker" in capsys.readouterr().out
