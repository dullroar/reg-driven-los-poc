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
import sqlite3
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

# Import the additional case modules to register their cases in the shared catalog.
import cycle4_clock_register  # noqa: E402, F401
import cycle4_duties  # noqa: E402, F401
import cycle4_regulatory  # noqa: E402, F401
import cycle5_credit  # noqa: E402, F401
import cycle5_hvcre  # noqa: E402, F401
import cycle5_rating  # noqa: E402, F401
import cycle6_consumer  # noqa: E402, F401
import cycle8_trid_atr  # noqa: E402, F401
import cycle9_scores  # noqa: E402, F401
import cycle10_audit_transfer  # noqa: E402, F401
from cases import CASES  # noqa: E402
from harness import Api, Case, CaseResult  # noqa: E402


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(db: Path) -> tuple[subprocess.Popen, str]:
    if db.exists():
        db.unlink()
    dev = [sys.executable, str(ROOT / "scripts" / "dev.py"), "los"]
    subprocess.run([*dev, "init-db", "--db", str(db)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([*dev, "load", "--db", str(db)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    # Fictional carry-forwards of the native 6.550 fixture for dated Q3/Q4 system cases.
    # These observations exist only in this fresh test database and are not market data.
    with sqlite3.connect(db) as conn:
        conn.executemany(
            "INSERT INTO apor (table_date, rate_type, term_years, apor) VALUES (?, ?, ?, ?)",
            [("2027-07-05", "fixed", 30, "6.550"), ("2027-10-04", "fixed", 30, "6.550")],
        )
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
            lines.append(f"- Note: {o.rstrip()}")
        if r.error:
            lines.append(f"- Stopped: `{r.error.strip().splitlines()[-1]}`")
    path.write_text("\n".join(lines) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", help="the base URL of a running server (no new database)")
    parser.add_argument("--db", default=str(ROOT / "var" / "system-test.sqlite3"))
    parser.add_argument("--only", nargs="*", default=[])
    parser.add_argument("--report", help="write the result record as Markdown to this file")
    args = parser.parse_args()
    proc = None
    url = args.url
    if not url:
        proc, url = start_server(Path(args.db))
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
