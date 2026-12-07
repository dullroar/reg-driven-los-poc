#!/usr/bin/env python3
"""Check that a review record answers every finding of a review.

Run me when: a review triage step gate names `scripts/check_review.py`.

Usage: python3 scripts/check_review.py AREA

It reads `plans/archive/los-poc/records/review/AREA.findings.md` and `plans/archive/los-poc/records/review/AREA.tsv`.
A finding is a heading `### R<number> <title>` in the findings file. The record is a tab-separated file with
the header `finding<TAB>verdict<TAB>action`. The check passes when:

- the findings file exists and is not empty (a review with no finding says `No findings.`);
- each finding has exactly one row in the record;
- each verdict is `confirmed`, `rejected` or `spec-issue`, and each row has an action text
  (the fix, the reason for the rejection, or the name of the issue file).

Exit 0 pass, 1 fail. Standard library only.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "plans" / "archive" / "los-poc" / "records" / "review"
VERDICTS = {"confirmed", "rejected", "spec-issue"}


def check(area: str, folder: Path = FOLDER) -> list[str]:
    findings_file, record_file = folder / f"{area}.findings.md", folder / f"{area}.tsv"
    if not findings_file.is_file() or not findings_file.read_text(encoding="utf-8").strip():
        return [f"{findings_file.name} is missing or empty"]
    findings = re.findall(r"^### (R\d+)\b", findings_file.read_text(encoding="utf-8"), flags=re.M)
    if not findings and "No findings." not in findings_file.read_text(encoding="utf-8"):
        return [f"{findings_file.name} has no `### R<number>` heading and does not say `No findings.`"]
    if not record_file.is_file():
        return [f"{record_file.name} is missing"]
    with record_file.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    problems = []
    for finding in findings:
        matches = [row for row in rows if row.get("finding") == finding]
        if len(matches) != 1:
            problems.append(f"{finding}: {len(matches)} rows in the record (must be 1)")
        elif matches[0].get("verdict") not in VERDICTS or not (matches[0].get("action") or "").strip():
            problems.append(f"{finding}: the verdict must be one of {sorted(VERDICTS)} and the action must have text")
    return problems


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    problems = check(argv[0])
    for problem in problems:
        print(problem)
    print(f"review {argv[0]}: {'ok' if not problems else str(len(problems)) + ' problem(s)'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
