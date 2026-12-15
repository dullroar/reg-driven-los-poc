#!/usr/bin/env python3
"""Run the project tools (tests, lint, the `los` command) through `uv`, the same way on every machine.

Run me when: I must test, lint, format or start the project, or a step gate names `scripts/dev.py`.

Usage:
  python3 scripts/dev.py sync                 install the locked dependencies in `.venv`
  python3 scripts/dev.py test [PYTEST ARGS]   run pytest (all tests, or the paths and options given)
  python3 scripts/dev.py lint                 ruff check and ruff format --check (changes nothing)
  python3 scripts/dev.py fmt                  ruff format and ruff check --fix (changes files)
  python3 scripts/dev.py check                lint, then catalog tests and all remaining tests
  python3 scripts/dev.py los [ARGS]           run the `los` command of this project
  python3 scripts/dev.py run -- CMD [ARGS]    run any command in the project environment

Why this script exists: a plan step runs in its own Git worktree, and agents may run only a short list of
commands. `python3 scripts/dev.py ...` is on that list. The script calls `uv run --frozen`, which makes the
`.venv` of the worktree from `uv.lock` when it is absent. Nothing is installed outside `.venv`.

`check` uses `LOS_TEST_PROCESSES` to set the number of test processes (default: `auto`).
Set it to `1` for a serial run. `test` takes pytest arguments as given.
Set `LOS_TEST_JUNIT_DIR` to save separate catalog and remaining-test reports.

Standard library only. It never changes `pyproject.toml` or `uv.lock`: a new dependency is an operator action.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def find_uv() -> str | None:
    """Return the path of `uv`: from PATH, or from the usual user install folder."""
    found = shutil.which("uv")
    if found:
        return found
    candidate = Path.home() / ".local" / "bin" / "uv"
    return str(candidate) if candidate.exists() else None


def uv_run(command: list[str]) -> int:
    """Run one command in the project environment and return its exit code."""
    uv = find_uv()
    if uv is None:
        print("dev.py: `uv` is not installed. See https://docs.astral.sh/uv/ and README.md.", file=sys.stderr)
        return 2
    env = dict(os.environ)
    # A virtual environment of another project must not leak into this one.
    env.pop("VIRTUAL_ENV", None)
    return subprocess.run([uv, "run", "--frozen", *command], cwd=ROOT, env=env, check=False).returncode


def lint() -> int:
    return uv_run(["ruff", "check", "."]) or uv_run(["ruff", "format", "--check", "."])


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    task, rest = argv[0], argv[1:]
    if task == "sync":
        return uv_run(["python", "-c", "import los; print('environment ready, los', los.__version__)"])
    if task == "test":
        return uv_run(["pytest", *rest])
    if task == "lint":
        return lint()
    if task == "fmt":
        return uv_run(["ruff", "format", "."]) or uv_run(["ruff", "check", "--fix", "."])
    if task == "check":
        processes = os.environ.get("LOS_TEST_PROCESSES", "auto")
        parallel = [] if processes == "1" else ["-n", processes]
        catalog = ["pytest", "tests/test_catalog.py"]
        remaining = ["pytest", *parallel, "--ignore=tests/test_catalog.py"]
        if report_dir := os.environ.get("LOS_TEST_JUNIT_DIR"):
            for group, command in (("catalog", catalog), ("remaining", remaining)):
                report = ROOT / report_dir / f"{group}.xml"
                report.unlink(missing_ok=True)
                command.append(f"--junitxml={report}")
        return lint() or uv_run(catalog) or uv_run(remaining)
    if task == "los":
        return uv_run(["los", *rest])
    if task == "run":
        command = rest[1:] if rest[:1] == ["--"] else rest
        if not command:
            print("dev.py: `run` needs a command", file=sys.stderr)
            return 2
        return uv_run(command)
    print(f"dev.py: unknown task '{task}'. Run `python3 scripts/dev.py --help`.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
