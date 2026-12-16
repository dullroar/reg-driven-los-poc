#!/usr/bin/env python3
"""Check that the reader documents are complete and true to the repository.

Run me when: I changed `README.md`, a file in `docs/walkthrough/`, or one of the reader documents in `docs/`.

A document that names a file that does not exist, or that shows code that is not in the repository, teaches
the reader something false. This check reads the documents and compares them with the files.

Commands:
  walkthrough   The pages of `docs/walkthrough/`. Each page of the fixed list exists, has a title, has an
                exercise section and three or more excerpts. Each path in backticks exists. Each excerpt is real:
                a line `Source: \\`path\\`` followed by a code block whose lines are in that file, in one piece.
  reader        `README.md`, `GETTING_STARTED.md`, `docs/README.md`, `docs/architecture.md`, `docs/extending.md`,
                `docs/demo-script.md`, `docs/batch-waves.md`, `docs/traceability.md`, `docs/api.md`. Each exists.
                Each path in backticks exists. `GETTING_STARTED.md` holds the quick start (`uv sync`, `los init-db`,
                `los load`, `los serve`) and headless API command (`los serve-api`), while `README.md` links to
                `GETTING_STARTED.md`, states that the project is not legal advice, and names the license.
                The index lists every document.
                The architecture has a diagram. The traceability table is equal to `scripts/trace.py matrix`.
                (The table of operations in `docs/api.md` has its own check: `check_api_parity.py --docs`.)

Both commands refuse a link or a path into `plans/`: a finished plan moves to an archive, and the link dies.

Usage: check_docs.py walkthrough|reader [--root DIR]. Standard library only. It changes nothing.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = (
    "01-fact-pattern 02-one-rule-ar03 03-a-deadline-dl01 04-a-gate-g05 05-a-notice-n01 06-restricted-data "
    "07-a-change-in-the-law"
).split()
READER = (
    "README.md GETTING_STARTED.md docs/README.md docs/architecture.md docs/extending.md docs/demo-script.md "
    "docs/batch-waves.md docs/traceability.md docs/api.md"
).split()
QUICK_START = ("uv sync", "los init-db", "los load", "los serve")
HEADLESS = "los serve-api"  # the command that serves the API with no screens
PATH_TEXT = re.compile(r"`((?:src|tests|data|docs|scripts|tools)/[\w./-]+)`")
SOURCE_LINE = re.compile(r"^Source: `([\w./-]+)`")
MIN_EXCERPTS = 3


def paths_problems(root: Path, name: str, text: str) -> list[str]:
    """Each path in backticks must exist. A path can end with `/` (a folder) or hold `<...>` (a pattern: skipped)."""
    found = []
    for path in sorted(set(PATH_TEXT.findall(text))):
        if not (root / path).exists():
            found.append(f"{name}: the path `{path}` does not exist")
    if re.search(r"\]\((?:\.\./)*plans/|`plans/", text):
        found.append(f"{name}: a link or a path into plans/ (the plan folder moves when the plan is archived)")
    return found


def excerpts(text: str) -> list[tuple[str, list[str], int]]:
    """Return (source path, the lines of the code block, line number) for each excerpt of a page."""
    lines = text.splitlines()
    found = []
    for index, line in enumerate(lines):
        match = SOURCE_LINE.match(line)
        if not match:
            continue
        start = index + 1
        while start < len(lines) and not lines[start].strip():
            start += 1
        if start >= len(lines) or not lines[start].startswith("```"):
            found.append((match.group(1), [], index + 1))
            continue
        end = start + 1
        while end < len(lines) and not lines[end].startswith("```"):
            end += 1
        found.append((match.group(1), lines[start + 1 : end], index + 1))
    return found


def is_excerpt(block: list[str], source: str) -> bool:
    """True when the block is in the source as one piece. Space at the end of a line does not count."""
    wanted = [line.rstrip() for line in block]
    while wanted and not wanted[-1]:
        wanted.pop()
    have = [line.rstrip() for line in source.splitlines()]
    if not wanted:
        return False
    return any(have[i : i + len(wanted)] == wanted for i in range(len(have) - len(wanted) + 1))


def check_walkthrough(root: Path) -> list[str]:
    folder = root / "docs" / "walkthrough"
    problems = []
    for name in ["README", *PAGES]:
        path = folder / f"{name}.md"
        label = f"docs/walkthrough/{name}.md"
        if not path.is_file():
            problems.append(f"{label}: the page is missing")
            continue
        text = path.read_text(encoding="utf-8")
        problems += paths_problems(root, label, text)
        if not text.startswith("# "):
            problems.append(f"{label}: the first line must be the title (`# ...`)")
        if name == "README":
            problems += [f"{label}: does not name the page {page}" for page in PAGES if page not in text]
            continue
        if not re.search(r"^## Exercise", text, re.M):
            problems.append(f"{label}: no section `## Exercise`")
        found = excerpts(text)
        if len(found) < MIN_EXCERPTS:
            problems.append(f"{label}: {len(found)} excerpt(s) with a `Source:` line; a page needs {MIN_EXCERPTS}")
        for source, block, line in found:
            file = root / source
            if not file.is_file():
                problems.append(f"{label}:{line}: the source `{source}` does not exist")
            elif not block:
                problems.append(f"{label}:{line}: no code block follows the `Source:` line")
            elif not is_excerpt(block, file.read_text(encoding="utf-8")):
                problems.append(f"{label}:{line}: the code block is not an exact excerpt of `{source}`")
    return problems


def trace_matrix(root: Path) -> list[str]:
    """Return the lines of `scripts/trace.py matrix` for the repository at root."""
    spec = importlib.util.spec_from_file_location("trace_for_docs", root / "scripts" / "trace.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        module.cmd_matrix(module.Trace())
    return out.getvalue().splitlines()


def check_reader(root: Path, matrix: list[str] | None = None) -> list[str]:
    problems = []
    texts = {}
    for name in READER:
        path = root / name
        if not path.is_file():
            problems.append(f"{name}: the document is missing")
            continue
        texts[name] = path.read_text(encoding="utf-8")
        problems += paths_problems(root, name, texts[name])
    readme = texts.get("README.md", "")
    if readme:
        if "GETTING_STARTED.md" not in readme:
            problems.append("README.md: it must link to `GETTING_STARTED.md` for technical setup")
        if "not legal advice" not in readme.lower():
            problems.append("README.md: it must say that the project is not legal advice")
        if "MIT" not in readme:
            problems.append("README.md: it must name the license (MIT)")
    guide = texts.get("GETTING_STARTED.md", "")
    if guide:
        if not re.search(r"^## Quick start", guide, re.M):
            problems.append("GETTING_STARTED.md: no section `## Quick start`")
        problems += [
            f"GETTING_STARTED.md: the quick start does not name `{command}`"
            for command in QUICK_START
            if command not in guide
        ]
        if HEADLESS not in guide:
            problems.append(f"GETTING_STARTED.md: it must say how to run the product with no screens (`{HEADLESS}`)")
    index = texts.get("docs/README.md", "")
    if index:
        for entry in sorted((root / "docs").iterdir()):
            if entry.name != "README.md" and (entry.is_dir() or entry.suffix == ".md") and entry.name not in index:
                problems.append(f"docs/README.md: no line for {entry.name}")
    architecture = texts.get("docs/architecture.md", "")
    if architecture and "```mermaid" not in architecture:
        problems.append("docs/architecture.md: no Mermaid diagram of the layers")
    traceability = texts.get("docs/traceability.md", "")
    if traceability:
        have = set(traceability.splitlines())
        missing = [line for line in (matrix if matrix is not None else trace_matrix(root)) if line not in have]
        if missing:
            problems.append(
                f"docs/traceability.md: {len(missing)} line(s) differ from `python3 scripts/trace.py matrix`; "
                f"the first is: {missing[0][:100]}"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=("walkthrough", "reader"))
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    problems = check_walkthrough(root) if args.command == "walkthrough" else check_reader(root)
    for line in problems:
        print(line)
    print(f"check_docs {args.command}: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
