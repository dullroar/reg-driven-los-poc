# Run me when: I need a bounded paired replay of individual decision-evidence witnesses.
"""Replay named local witnesses; partial scopes are not an acceptance or coverage result."""

import argparse
import contextlib
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
configured_venv = Path(os.environ.get("UV_PROJECT_ENVIRONMENT") or ".venv")
if not configured_venv.is_absolute():
    configured_venv = ROOT / configured_venv
if __name__ == "__main__" and Path(sys.prefix).resolve() != configured_venv.resolve():
    os.execv(
        sys.executable,
        [sys.executable, str(ROOT / "scripts/dev.py"), "run", "--", "python", __file__, *sys.argv[1:]],
    )

from verify_rdd_join import _reviewer_identity  # noqa: E402

# Each script owns its exact assertions and fixed sanitized output. The holds
# describe evidence it does not establish, even when the script succeeds.
WITNESSES = (
    (
        "D01",
        "verify_rdd_d01_prompt.py",
        "json_object",
        "The standalone screen covers one operational completion, decision-day send and later attested receipt.",
    ),
    (
        "D02",
        "tests/deadlines/test_rdd_rights.py",
        "pytest",
        "The dated source and courtesy cases each record receipt. Other recipients and the 2027 legal rule stay held.",
    ),
    (
        "D03",
        "verify_rdd_d03.py",
        "json_object",
        "Notice content and specific reasons require separate message proof; completion timing remains held.",
    ),
    (
        "D04",
        "verify_rdd_d04_withdrawal.py",
        "json_object",
        "Actual withdrawal and paper fallback are recorded. Paired same-day order and any queued notice stay held.",
    ),
    (
        "D05",
        "verify_rdd_territory_peer.py",
        "json_object",
        "A synthetic charter and one peer notice do not establish every institution or concurrence.",
    ),
    (
        "D06",
        "verify_rdd_d06_age.py",
        "json_object",
        "Private booked age retains its origination date. Native Young and signed normal-year income remain held.",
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
        "D17",
        "verify_rdd_d17_atr.py",
        "json_object",
        "Changed terms require a new review. Native fractional APR and APOR inputs remain unavailable.",
    ),
    (
        "D19",
        "verify_rdd_d19.py",
        "d19",
        "Historical synthetic calendar cases do not establish all dates or borrower transactions.",
    ),
    (
        "D20",
        "verify_rdd_d20_comparison.py",
        "json_object",
        "The booked cases cover pricing and distinct receipt scopes. Broader cross-regime comparisons remain held.",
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

# These existing test hooks exercise actual local operations. Reviewer aliases
# make the optional D14/D18 checks mandatory in this paired runner.
WITNESSES += (
    (
        "D13",
        "tests/api/test_d13_reporting_year.py,tests/api/test_rdd_year_end.py",
        "pytest",
        "LOS-only synthetic reporting and submission attestation; no external filing or native year-end evidence.",
    ),
    (
        "D14",
        "tests/api/test_d14_action_originator.py",
        "pytest",
        "LOS open/locked correction with paired privacy rejection; the native LAR identifier cannot cross the wire.",
    ),
    (
        "D15",
        "tests/api/test_d15_operations.py,tests/review/test_d15_policy_release.py",
        "pytest",
        "LOS-only fictional worksheet and independent screen; source completeness, repayment and ELIG remain held.",
    ),
    (
        "D16",
        "tests/api/test_d16_boundaries.py",
        "pytest",
        "Recorded LOS dollars reach the separate synthetic LLIM arithmetic check. Portfolio completeness remains held.",
    ),
    (
        "D18",
        "tests/review/test_d18_score_receipts.py",
        "pytest",
        "Synthetic LOS recipient receipt with paired unavailable FCRA decision-stage evaluation; "
        "delivery obligations remain unproved.",
    ),
    (
        "D21",
        "tests/test_d21_retention_scope.py",
        "pytest",
        "The LOS report checks class floors, recorded dates and preservation. Paired retention evidence stays held.",
    ),
    (
        "D22",
        "tests/services/test_d22_stock_scope.py",
        "pytest",
        "LOS checks scoped stock costs and repricing. Settled purchases and current holdings remain unproved.",
    ),
)
SCOPES = {
    "D01": "los_recorded_acts_with_standalone_review",
    "D02": "los_only",
    "D06": "los_private_age_with_paired_missing_evidence",
    "D13": "los_only",
    "D14": "los_with_paired_privacy_guard",
    "D15": "los_only",
    "D16": "los_amounts_with_standalone_synthetic_arithmetic",
    "D17": "los_reviewed_terms_with_paired_unavailable",
    "D18": "los_with_paired_unavailable",
    "D21": "los_only",
    "D22": "los_only",
}


def _git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True, timeout=10).strip()


def _validate_output(kind, output):
    if kind.startswith("json_"):
        parsed = json.loads(output)
        if kind == "json_object" and (not isinstance(parsed, dict) or not parsed):
            raise ValueError("expected a nonempty object")
        if kind == "json_array" and (not isinstance(parsed, list) or not parsed):
            raise ValueError("expected a nonempty array")
    elif kind == "pytest":
        if not re.search(r"\b[1-9][0-9]* passed\b", output) or re.search(
            r"\b(?:skipped|deselected|xfailed|xpassed)\b", output
        ):
            raise ValueError("test witness did not pass without skips")
    elif kind == "d07":
        lines = output.splitlines()
        if len(lines) != 3 or [line.partition(" ")[0] for line in lines] != ["complete", "review", "missing"]:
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


def _result_digest(kind, output):
    """Omit pytest's variable wall-clock duration from the sanitized result hash."""
    if kind == "pytest":
        output = re.sub(r" in [0-9]+(?:\.[0-9]+)?s(?=\s|$)", " in <elapsed>", output)
    return hashlib.sha256(output.encode()).hexdigest()


def _run_witness(script, timeout):
    """Bound the entire local process group, including any private-loopback server."""
    env = os.environ.copy()
    for prefix in ("RDD_D14_REVIEWER", "RDD_D16_REVIEWER", "RDD_D18_REVIEWER"):
        env[prefix] = env["RDD_REVIEW_ROOT"]
        env[prefix + "_REVISION"] = env["RDD_REVIEW_REVISION"]
        env[prefix + "_PYTHON"] = env["RDD_REVIEW_PYTHON"]
    command = (
        [sys.executable, "-m", "pytest", "-o", "addopts=", "-q", "-rA", *script.split(",")]
        if script.startswith("tests/")
        else [sys.executable, str(ROOT / "scripts" / script)]
    )
    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
        env=env,
    )
    try:
        stdout, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise
    return process.returncode, stdout


def run_witnesses(*, timeout=240, only=None):
    """Run the fixed witness inventory and retain the CLI result contract."""
    results = []
    for decision, script, kind, hold in WITNESSES:
        if only and decision not in only:
            continue
        print(f"{decision}: running {script}", file=sys.stderr, flush=True)
        try:
            returncode, stdout = _run_witness(script, timeout)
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
                    "result_sha256": _result_digest(kind, stdout),
                    **({"evidence_scope": SCOPES[decision]} if decision in SCOPES else {}),
                }
            )
        except subprocess.TimeoutExpired:
            results.append(
                {"decision": decision, "witness": script, "state": "failed", "reason": "witness_timeout", "hold": hold}
            )
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            results.append(
                {
                    "decision": decision,
                    "witness": script,
                    "state": "failed",
                    "reason": "unexpected_output",
                    "hold": hold,
                }
            )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--los-revision", required=True, help="exact clean LOS commit to verify")
    parser.add_argument("--timeout", type=int, default=240, help="per-witness timeout in seconds (1-600)")
    parser.add_argument(
        "--only",
        action="append",
        choices=[row[0] for row in WITNESSES],
        help="run only these decision IDs; may be repeated",
    )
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
    results = run_witnesses(timeout=args.timeout, only=args.only)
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
