#!/usr/bin/env python3
"""Check the specification issue files in `docs/spec/issues/`.

Run me when: I wrote or closed a specification issue, or a gate names `scripts/check_issues.py`.

A step that finds a gap, an error or an unclear text in the specification writes one issue file (the form is in
`plans/archive/los-poc/architecture.md`, section 15). A specification revision step later closes each issue.

Usage:
  python3 scripts/check_issues.py            every issue file has valid front matter and the four sections
  python3 scripts/check_issues.py --closed   also: no issue is `open`, and each closed issue has a
                                             `## Resolution` section

Exit 0 when all files pass, 1 when one fails. No issue files is a pass. Standard library only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISSUES = ROOT / "docs" / "spec" / "issues"
KINDS = {"gap", "contradiction", "error", "unclear", "improvement"}
STATUSES = {"open", "applied", "rejected", "deferred"}
SECTIONS = ("## What the specification says", "## The problem", "## What this step did", "## Proposed change")


def front_matter(text: str) -> dict[str, str]:
    if not text.startswith("---\n") or "\n---" not in text[4:]:
        return {}
    block = text[4 : text.index("\n---", 4)]
    return dict(re.findall(r"^([a-z_]+):\s*(.*)$", block, flags=re.M))


def problems(path: Path, closed: bool) -> list[str]:
    text = path.read_text(encoding="utf-8")
    meta = front_matter(text)
    found = []
    if meta.get("id") != path.stem:
        found.append("`id` must be the file name without `.md`")
    if meta.get("kind") not in KINDS:
        found.append(f"`kind` must be one of {sorted(KINDS)}")
    if meta.get("status") not in STATUSES:
        found.append(f"`status` must be one of {sorted(STATUSES)}")
    if not re.search(r"[A-Z]{1,3}-R?\d+|\d{3}|§", meta.get("spec_ids", "")):
        found.append("`spec_ids` must name an ID or a section of the specification")
    found += [f"section missing: {title}" for title in SECTIONS if title not in text]
    if closed and meta.get("status") == "open":
        found.append("the issue is still open")
    if closed and meta.get("status") in STATUSES - {"open"} and "## Resolution" not in text:
        found.append("a closed issue needs a `## Resolution` section")
    return found


def main(argv: list[str]) -> int:
    closed = "--closed" in argv
    files = sorted(ISSUES.glob("*.md")) if ISSUES.exists() else []
    bad = 0
    for path in files:
        for problem in problems(path, closed):
            print(f"{path.relative_to(ROOT)}: {problem}")
            bad += 1
    print(f"{len(files)} issue file(s), {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
