"""Run the system test against a live API and write the result record.

Run me when: I run the system test. By default it makes a new database, starts the API on a free port, runs each
case and stops the API. Use --url to test a server that is already running.

    python3 test-cases/run.py                      # all cases, new database
    python3 test-cases/run.py --only HP-01 EC-03   # some cases
    python3 test-cases/run.py --report docs/testing/results.md
"""

from __future__ import annotations

import argparse
import socket
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from cases import CASES  # noqa: E402
from harness import Api, Case, CaseResult  # noqa: E402


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


TEST_ADMIN = "u-test-admin2"


def apply_env_fix(db: Path):
    """Test environment fix ENV-1. These are the only writes that the system test makes outside the API.

    1. The reference data has no parameter `institution_address`, and the API can not add a new parameter. Notice
       N-01 reads it, so no notice of action can be sent (issue h09; finding SYS-D03 in the results).
    2. The seed has one administrator, so no parameter change can be approved (IC-7). Add a second one.

    Case EC-11 still reports both gaps. Run with --no-env-fix to see the product as the seed loads it.
    """
    import sqlite3

    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
            (TEST_ADMIN, "Test Administrator Two", '["administrator"]'),
        )
        conn.execute(
            "INSERT OR IGNORE INTO parameter (parameter, scope, value, type, effective_from, mark, source, approved_by,"
            " approved_at) VALUES ('institution_address', 'institution', ?, 'Text', '2026-01-01', 'P',"
            " 'system test ENV-1', 'u-admin', '2026-12-01T00:00:00-06:00')",
            ("1204 S Duff Ave, Ames, IA 50010",),
        )


def start_server(db: Path, env_fix: bool = True) -> tuple[subprocess.Popen, str]:
    if db.exists():
        db.unlink()
    dev = [sys.executable, str(ROOT / "scripts" / "dev.py"), "los"]
    subprocess.run([*dev, "init-db", "--db", str(db)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([*dev, "load", "--db", str(db)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    if env_fix:
        apply_env_fix(db)
    port = free_port()
    log = open(db.with_suffix(".server.log"), "w")  # noqa: SIM115 - the server keeps it open
    proc = subprocess.Popen([*dev, "serve-api", "--db", str(db), "--port", str(port)], cwd=ROOT, stdout=log, stderr=log)
    return proc, f"http://127.0.0.1:{port}"


def run(api: Api, only: list[str]) -> list[CaseResult]:
    results = []
    for case_id, title, fn in CASES:
        if only and case_id not in only:
            continue
        result = CaseResult(case_id, title)
        started = time.time()
        try:
            fn(Case(api, result))
        except AssertionError as exc:
            result.error = f"stopped: {exc}"
        except Exception:  # a fault in the harness or the product: record it and go on
            result.error = traceback.format_exc(limit=3)
        mark = "PASS" if result.passed else "FAIL"
        failed = sum(1 for ch in result.checks if not ch.passed)
        print(f"{mark} {case_id} {title} ({len(result.checks)} checks, {failed} failed, {time.time() - started:.1f} s)")
        for ch in result.checks:
            if not ch.passed:
                print(f"     x {ch.text}\n       {ch.detail}")
        if result.error:
            print("     ! " + result.error.strip().replace("\n", "\n       "))
        results.append(result)
    return results


def write_report(results: list[CaseResult], path: Path, calls: int):
    lines = ["# System test results (generated)", ""]
    lines.append(f"API calls: {calls}. Cases: {len(results)}. Passed: {sum(r.passed for r in results)}.")
    lines.append("")
    lines.append("| Case | Title | Result | Checks | Failed |")
    lines.append("| --- | --- | --- | --- | --- |")
    for r in results:
        failed = sum(1 for ch in r.checks if not ch.passed)
        lines.append(f"| {r.case_id} | {r.title} | {'pass' if r.passed else 'FAIL'} | {len(r.checks)} | {failed} |")
    for r in results:
        lines += ["", f"## {r.case_id}: {r.title}", ""]
        for ch in r.checks:
            lines.append(
                f"- [{'x' if ch.passed else ' '}] {ch.text}" + (f"  \n  Got: `{ch.detail}`" if ch.detail else "")
            )
        for o in r.observations:
            lines.append(f"- Note: {o}")
        if r.error:
            lines.append(f"- Stopped: `{r.error.strip().splitlines()[-1]}`")
    path.write_text("\n".join(lines) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", help="the base URL of a running server (no new database)")
    parser.add_argument("--db", default=str(ROOT / "var" / "system-test.sqlite3"))
    parser.add_argument("--only", nargs="*", default=[])
    parser.add_argument("--report", help="write the result record as Markdown to this file")
    parser.add_argument("--no-env-fix", action="store_true", help="do not add the second administrator (ENV-1)")
    args = parser.parse_args()
    proc = None
    url = args.url
    if not url:
        proc, url = start_server(Path(args.db), env_fix=not args.no_env_fix)
    try:
        api = Api(url)
        api.wait_ready()
        results = run(api, args.only)
    finally:
        if proc:
            proc.terminate()
            proc.wait(timeout=10)
    if args.report:
        write_report(results, Path(args.report), api.calls)
    print(f"\n{sum(r.passed for r in results)} of {len(results)} cases passed; {api.calls} API calls.")
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
