"""Tests for scripts/check_docs.py and scripts/check_ci.py, on small trees in a temporary folder."""

from pathlib import Path

import pytest


@pytest.fixture
def docs_check(script):
    return script("scripts/check_docs.py")


@pytest.fixture
def ci_check(script):
    return script("scripts/check_ci.py")


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


SOURCE = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"
PAGE = """# A page

Read `src/los/calc.py` first.

Source: `src/los/calc.py`

```python
def add(a, b):
    return a + b
```

Source: `src/los/calc.py`

```python
def sub(a, b):
    return a - b
```

Source: `src/los/calc.py`

```python
    return a + b


def sub(a, b):
```

## Exercise

Change `add` and predict which test fails.
"""


def walkthrough_tree(module, root: Path) -> None:
    write(root, "src/los/calc.py", SOURCE)
    for page in module.PAGES:
        write(root, f"docs/walkthrough/{page}.md", PAGE)
    write(
        root, "docs/walkthrough/README.md", "# Walkthrough\n\n" + "\n".join(f"- {page}" for page in module.PAGES) + "\n"
    )


def test_walkthrough_valid_tree_passes(docs_check, tmp_path):
    walkthrough_tree(docs_check, tmp_path)
    assert docs_check.check_walkthrough(tmp_path) == []


def test_walkthrough_excerpt_must_be_exact(docs_check, tmp_path):
    walkthrough_tree(docs_check, tmp_path)
    page = f"docs/walkthrough/{docs_check.PAGES[0]}.md"
    write(tmp_path, page, PAGE.replace("return a - b", "return b - a"))
    problems = docs_check.check_walkthrough(tmp_path)
    assert len(problems) == 1 and "not an exact excerpt" in problems[0]


def test_walkthrough_finds_missing_page_path_exercise_and_plan_link(docs_check, tmp_path):
    walkthrough_tree(docs_check, tmp_path)
    (tmp_path / "docs" / "walkthrough" / f"{docs_check.PAGES[1]}.md").unlink()
    bad = (
        PAGE.replace("## Exercise", "## Practice") + "\nSee `src/los/none.py` and [the plan](../../plans/x/plan.md).\n"
    )
    write(tmp_path, f"docs/walkthrough/{docs_check.PAGES[2]}.md", bad)
    text = "\n".join(docs_check.check_walkthrough(tmp_path))
    assert "the page is missing" in text
    assert "no section `## Exercise`" in text
    assert "`src/los/none.py` does not exist" in text
    assert "into plans/" in text


def test_walkthrough_needs_three_excerpts(docs_check, tmp_path):
    walkthrough_tree(docs_check, tmp_path)
    write(tmp_path, f"docs/walkthrough/{docs_check.PAGES[0]}.md", "# Title\n\n## Exercise\n\nNone.\n")
    assert any("a page needs 3" in line for line in docs_check.check_walkthrough(tmp_path))


def reader_tree(root: Path, matrix: list[str]) -> None:
    write(
        root,
        "README.md",
        "# P\n\nNot legal advice. MIT license.\n\n## Quick start\n\nuv sync, los init-db, los load, los serve\n"
        "\nNo screens: los serve-api\n",
    )
    write(
        root,
        "docs/README.md",
        "# Documents\n\narchitecture.md extending.md demo-script.md batch-waves.md traceability.md api.md\n",
    )
    write(root, "docs/architecture.md", "# A\n\n```mermaid\nflowchart TD\n```\n")
    write(root, "docs/extending.md", "# E\n")
    write(root, "docs/demo-script.md", "# D\n")
    write(root, "docs/batch-waves.md", "# B\n")
    write(root, "docs/api.md", "# The API\n")
    write(root, "docs/traceability.md", "# T\n\n" + "\n".join(matrix) + "\n")


def test_reader_valid_tree_passes(docs_check, tmp_path):
    matrix = ["| ID | Title |", "| AR-01 | Primary purpose |"]
    reader_tree(tmp_path, matrix)
    assert docs_check.check_reader(tmp_path, matrix) == []


def test_reader_finds_each_fault(docs_check, tmp_path):
    matrix = ["| ID | Title |", "| AR-01 | Primary purpose |"]
    reader_tree(tmp_path, matrix)
    write(tmp_path, "README.md", "# P\n\n## Start\n\nuv sync\n")
    write(tmp_path, "docs/architecture.md", "# A\n\nSee `plans/los-poc/architecture.md`.\n")
    write(tmp_path, "docs/new-guide.md", "# N\n")
    (tmp_path / "docs" / "extending.md").unlink()
    text = "\n".join(docs_check.check_reader(tmp_path, [*matrix, "| AR-02 | Dwelling flags |"]))
    for expected in (
        "no section `## Quick start`",
        "does not name `los serve`",
        "with no screens (`los serve-api`)",
        "not legal advice",
        "MIT",
        "no Mermaid diagram",
        "into plans/",
        "no line for new-guide.md",
        "docs/extending.md: the document is missing",
        "1 line(s) differ",
    ):
        assert expected in text


@pytest.mark.parametrize(
    "command",
    (
        "scripts/dev.py run -- python scripts/gen_api_docs.py --check",
        "scripts/gen_data_dictionary.py --check",
        "scripts/dev.py run -- python tools/capture_screens.py --check",
    ),
)
def test_workflow_of_the_repository_checks_the_generated_documents(ci_check, command):
    workflow = (ci_check.ROOT / ci_check.WORKFLOW).read_text(encoding="utf-8")
    assert f"- run: python3 {command}" in [line.strip() for line in workflow.splitlines()]


def test_ci_workflow_is_checked(ci_check, tmp_path):
    assert ci_check.check(tmp_path) == [f"{ci_check.WORKFLOW}: the file is missing"]
    good = (ci_check.ROOT / ci_check.WORKFLOW).read_text(encoding="utf-8")
    write(tmp_path, ci_check.WORKFLOW, good)
    assert ci_check.check(tmp_path) == []
    write(tmp_path, ci_check.WORKFLOW, good.replace("groups=4", "groups=2"))
    assert ci_check.check(tmp_path) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("  pull_request:", "  pull_request_target:"),
        ("  contents: read", "  contents: write"),
        ("    needs: [prepare, controls, shard]", "    needs: [prepare, shard]"),
        ("    if: ${{ always() }}", "    if: ${{ success() }}"),
        ("      fail-fast: false", "      fail-fast: true"),
        ("      - run: python3 scripts/check_issues.py", "      # - run: python3 scripts/check_issues.py"),
        ("      - run: python3 scripts/check_issues.py", "      - run: echo skipped"),
        (
            "      - run: python3 scripts/check_issues.py",
            "      - run: python3 scripts/check_issues.py\n        continue-on-error: true",
        ),
        ("    needs: prepare", "    needs: controls"),
        (
            "            ${{ runner.temp }}/ci-evidence/catalog.json",
            "            ${{ runner.temp }}/ci-evidence/other.json",
        ),
        ("          if-no-files-found: error", "          if-no-files-found: warn"),
        ("          merge-multiple: true", "          merge-multiple: false"),
        (
            "      - name: Verify the full inventory",
            "      - if: ${{ false }}\n        name: Verify the full inventory",
        ),
        (
            "      - run: python3 scripts/dev.py lint",
            "      # - run: python3 scripts/dev.py lint\n      - run: echo lint",
        ),
    ],
)
def test_ci_workflow_rejects_mutations(ci_check, tmp_path, old, new):
    good = (ci_check.ROOT / ci_check.WORKFLOW).read_text(encoding="utf-8")
    assert old in good
    write(tmp_path, ci_check.WORKFLOW, good.replace(old, new, 1))
    assert ci_check.check(tmp_path)


def test_ci_workflow_rejects_control_in_wrong_job(ci_check, tmp_path):
    good = (ci_check.ROOT / ci_check.WORKFLOW).read_text(encoding="utf-8")
    command = "      - run: python3 scripts/check_issues.py\n"
    without = good.replace(command, "", 1)
    before, shard = without.split("  shard:\n", 1)
    moved = before + "  shard:\n" + shard.replace("    steps:\n", "    steps:\n" + command, 1)
    write(tmp_path, ci_check.WORKFLOW, moved)
    assert "significant line" in ci_check.check(tmp_path)[0]


def test_ci_workflow_reports_missing_and_extra_lines(ci_check, tmp_path):
    good = (ci_check.ROOT / ci_check.WORKFLOW).read_text(encoding="utf-8")
    lines = good.splitlines(keepends=True)
    write(tmp_path, ci_check.WORKFLOW, "".join(lines[:-1]))
    assert "missing significant lines" in ci_check.check(tmp_path)[0]
    write(tmp_path, ci_check.WORKFLOW, good + "      - run: echo extra\n")
    assert "extra significant lines" in ci_check.check(tmp_path)[0]
