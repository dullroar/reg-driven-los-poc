# Run me when: I need a bounded paired replay of individual decision-evidence witnesses.
"""Replay named local witnesses; partial scopes are not an acceptance or coverage result."""

import argparse
import contextlib
import hashlib
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

from verify_rdd_join import _reviewer_identity

ROOT = Path(__file__).resolve().parents[1]
# Each script owns its exact assertions and fixed sanitized output. The holds
# describe evidence it does not establish, even when the script succeeds.
WITNESSES = (
    (
        "D03",
        "verify_rdd_d03.py",
        "json_object",
        "Notice content and specific reasons require separate message proof; completion timing remains held.",
    ),
    (
        "D05",
        "verify_rdd_territory_peer.py",
        "json_object",
        "A synthetic charter and one peer notice do not establish every institution or concurrence.",
    ),
    (
        "D07",
        "verify_rdd_d07.py",
        "d07",
        "Direct-owner attribution is limited; age and wider ownership remain unresolved.",
    ),
    (
        "D08",
        "verify_rdd_d08.py",
        "json_object",
        "A post-booking correction does not establish earlier appraisal delivery.",
    ),
    (
        "D09",
        "verify_rdd_escrow_account.py",
        "json_array",
        "A non-HPML account is not an exemption or a positive HPML escrow finding.",
    ),
    (
        "D10",
        "verify_rdd_d10.py",
        "json_object",
        "The booked non-HPML case does not establish positive HPML geography or all resale paths.",
    ),
    (
        "D11",
        "verify_rdd_flood.py",
        "json_array",
        "Notice content, servicer evidence and general legal reasonableness remain open.",
    ),
    (
        "D12",
        "verify_rdd_flood_contents.py",
        "json_array",
        "Separate allocations do not prove insurance sufficiency, policy status or missing contents.",
    ),
    (
        "D19",
        "verify_rdd_d19.py",
        "d19",
        "Historical synthetic calendar cases do not establish all dates or borrower transactions.",
    ),
    (
        "D23",
        "verify_rdd_d23.py",
        "d23",
        "Redacted collection context does not establish monitoring answers or complete reporting.",
    ),
    (
        "D24",
        "verify_rdd_mla_people.py",
        "json_array",
        "Opaque people records are not covered-borrower results or a complete MLA determination.",
    ),
    (
        "D25",
        "verify_rdd_hvcre_dates.py",
        "json_object",
        "The small-loan witness and standalone date probe do not resolve material change, capital or other exclusions.",
    ),
)


def _git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True, timeout=10).strip()


def _validate_output(kind, output):
    if kind.startswith("json_"):
        parsed = json.loads(output)
        if kind == "json_object" and (not isinstance(parsed, dict) or not parsed):
            raise ValueError("expected a nonempty object")
        if kind == "json_array" and (not isinstance(parsed, list) or not parsed):
            raise ValueError("expected a nonempty array")
    elif kind == "d07":
        lines = output.splitlines()
        if len(lines) != 3 or [line.split()[0] for line in lines] != ["complete", "review", "missing"]:
            raise ValueError("unexpected D07 result")
    elif kind == "d19":
        if output.splitlines() != [
            "on_time satisfied",
            "late not_satisfied",
            "mailed satisfied",
            "missing_cd unable_to_determine",
            "office_closed satisfied",
            "office_open not_satisfied",
        ]:
            raise ValueError("unexpected D19 result")
    elif kind == "d23":
        if (
            output.strip()
            != "Written request, video and non-video context, absent co-applicant and wire isolation verified."
        ):
            raise ValueError("unexpected D23 result")
    else:
        raise ValueError("unknown output format")


def _run_witness(script, timeout):
    """Bound the entire local process group, including any private-loopback server."""
    process = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts" / script)],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise
    return process.returncode, stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--los-revision", required=True, help="exact clean LOS commit to verify")
    parser.add_argument("--timeout", type=int, default=240, help="per-witness timeout in seconds (1-600)")
    args = parser.parse_args()
    if not 1 <= args.timeout <= 600:
        parser.error("timeout must be between 1 and 600 seconds")
    if (
        len(args.los_revision) != 40
        or _git("rev-parse", "HEAD") != args.los_revision
        or _git("status", "--porcelain", "--untracked-files=all")
    ):
        raise ValueError("LOS checkout must be clean and match the exact requested revision")
    if not os.environ.get("RDD_REVIEW_REVISION") or not os.environ.get("RDD_REVIEW_PYTHON"):
        raise ValueError("set RDD_REVIEW_ROOT, RDD_REVIEW_REVISION and RDD_REVIEW_PYTHON to the clean paired reviewer")
    reviewer, lock = _reviewer_identity()
    if json.loads((ROOT / "suite.lock.json").read_bytes()).get("contract_version") != "1.1":
        raise ValueError("this replay requires the primary 1.1 contract")
    results = []
    for decision, script, kind, hold in WITNESSES:
        print(f"{decision}: running {script}", file=sys.stderr, flush=True)
        try:
            returncode, stdout = _run_witness(script, args.timeout)
            if returncode:
                results.append(
                    {
                        "decision": decision,
                        "witness": script,
                        "state": "failed",
                        "reason": "witness_exit_nonzero",
                        "hold": hold,
                    }
                )
                continue
            _validate_output(kind, stdout)
            results.append(
                {
                    "decision": decision,
                    "witness": script,
                    "state": "partial",
                    "hold": hold,
                    "result_sha256": hashlib.sha256(stdout.encode()).hexdigest(),
                }
            )
        except subprocess.TimeoutExpired:
            results.append(
                {"decision": decision, "witness": script, "state": "failed", "reason": "witness_timeout", "hold": hold}
            )
        except (ValueError, TypeError, json.JSONDecodeError):
            results.append(
                {
                    "decision": decision,
                    "witness": script,
                    "state": "failed",
                    "reason": "unexpected_output",
                    "hold": hold,
                }
            )
    if (
        _git("rev-parse", "HEAD") != args.los_revision
        or _git("status", "--porcelain", "--untracked-files=all")
        or _reviewer_identity() != (reviewer, lock)
    ):
        raise ValueError("paired inputs changed during replay")
    print(
        json.dumps(
            {
                "scope": "decision_witnesses_partial",
                "los_revision": args.los_revision,
                "reviewer_revision": reviewer,
                "lock_sha256": lock,
                "witnesses": results,
            },
            sort_keys=True,
        )
    )
    return 1 if any(row["state"] == "failed" for row in results) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"decision witness replay failed: {type(exc).__name__}", file=sys.stderr)
        sys.exit(1)
