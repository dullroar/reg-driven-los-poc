#!/usr/bin/env python3
"""Check that the test workflow runs every check that keeps the code and the specification together.

Run me when: I changed `.github/workflows/test.yml`.

Continuous integration is the last control: it runs for every pull request, with no agent in the loop. This
check reads the workflow file as text and fails when:

- a required command is not in it (the linter and the tests, the catalog, parameter, rule-read, issue and
  API parity checks, the two strict traceability commands, the copy record of the specification, a smoke
  load);
- it asks for more than read permission, uses a secret, or runs on `pull_request_target`.

Usage: check_ci.py [--root DIR]. Standard library only. It changes nothing.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ".github/workflows/test.yml"
REQUIRED = (
    "scripts/dev.py check",
    "scripts/check_catalog.py",
    "scripts/check_parameters.py",
    "scripts/check_rule_reads.py",
    "scripts/check_issues.py",
    "scripts/check_api_parity.py",
    "scripts/trace.py coverage --strict",
    "scripts/trace.py reqs --strict",
    "scripts/spec_sync.py check",
    "los init-db",
    "los load",
)
FORBIDDEN = ("pull_request_target", "secrets.", "contents: write", "id-token: write", "packages: write")


def check(root: Path) -> list[str]:
    path = root / WORKFLOW
    if not path.is_file():
        return [f"{WORKFLOW}: the file is missing"]
    # Comment lines do not count: a command that is commented out does not run.
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#")]
    text = "\n".join(lines)
    problems = [
        f"{WORKFLOW}: the command `{command}` is not in the workflow" for command in REQUIRED if command not in text
    ]
    problems += [f"{WORKFLOW}: `{word}` is not allowed in this workflow" for word in FORBIDDEN if word in text]
    if "contents: read" not in text:
        problems.append(f"{WORKFLOW}: it must set `permissions:` with `contents: read`")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    problems = check(args.root.resolve())
    for line in problems:
        print(line)
    print(f"check_ci: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
