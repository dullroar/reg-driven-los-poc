#!/usr/bin/env python3
"""Run me when: I witness or replay the explicitly scoped local RDD PoC."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
configured_venv = Path(os.environ.get("UV_PROJECT_ENVIRONMENT") or ".venv")
if not configured_venv.is_absolute():
    configured_venv = ROOT / configured_venv
if __name__ == "__main__" and Path(sys.prefix).resolve() != configured_venv.resolve():
    os.execv(
        sys.executable, [sys.executable, str(ROOT / "scripts/dev.py"), "run", "--", "python", __file__, *sys.argv[1:]]
    )
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import httpx  # noqa: E402
import uvicorn  # noqa: E402

from los.api.app import create_api_app  # noqa: E402
from los.catalog import load_catalog  # noqa: E402
from los.clock import FixedClock  # noqa: E402
from los.db.connection import connect  # noqa: E402
from los.db.loader import load_reference, load_seed  # noqa: E402
from los.db.schema import init_db  # noqa: E402
from los.facts import FactStore  # noqa: E402
from los.operations.registry import all_operations, open_session  # noqa: E402
from los.params import load_parameters  # noqa: E402
from los.review.contract import canonical  # noqa: E402
from los.review.snapshot import snapshot  # noqa: E402
from tests.api.conftest import REFERENCE_DIR, SEED_DIR, Api  # noqa: E402
from tests.api.test_rdd_escrow_evidence import clock, fact  # noqa: E402
from tests.api.test_rdd_ybs_experience import prepare, save, value  # noqa: E402

SUMMARY = ROOT / "test-cases/results/cycle-11-poc-summary.md"
MATRIX = ROOT / "test-cases/results/cycle-11-poc-matrix.csv"
APP, REQUEST = "s01-app-1", "s01-cr-1"
REVIEW_PATH = f"/applications/{APP}/credit-requests/{REQUEST}/compliance-review"


def _checked(response, expected=200):
    if response.status_code != expected:
        raise ValueError(f"synthetic setup or review returned HTTP {response.status_code}")
    return response


def _database_digest(path):
    connection = connect(path)
    try:
        return hashlib.sha256(connection.serialize()).hexdigest()
    finally:
        connection.close()


@contextmanager
def _http(database, app_factory=create_api_app):
    """Run the production ASGI app on a private loopback socket."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(32)
    server = uvicorn.Server(
        uvicorn.Config(app_factory(database, REFERENCE_DIR), log_level="critical", access_log=False)
    )
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 15
        while not server.started:
            if not thread.is_alive() or time.monotonic() >= deadline:
                raise ValueError("local HTTP server did not start")
            time.sleep(0.02)
        with httpx.Client(base_url=f"http://127.0.0.1:{sock.getsockname()[1]}", timeout=15, trust_env=False) as client:
            yield Api(client, database)
    finally:
        server.should_exit = True
        thread.join(timeout=15)
        sock.close()
        if thread.is_alive():
            raise ValueError("local HTTP server did not stop")


def _reviewer_identity():
    root = Path(os.environ["RDD_REVIEW_ROOT"])
    if not root.is_absolute() or not root.is_dir():
        raise ValueError("invalid reviewer root")

    def git(*args):
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True, timeout=10)
        return result.stdout.decode("ascii").strip()

    if git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("reviewer checkout is not clean")
    revision = git("rev-parse", "HEAD")
    if len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        raise ValueError("invalid reviewer revision")
    pin = os.environ.get("RDD_REVIEW_REVISION", "e39d194dec13d3c3709f9cfea752b2922b0a28a9")
    if revision != pin:
        raise ValueError("reviewer revision differs from the PoC pin")
    local = (ROOT / "suite.lock.json").read_bytes()
    if (root / "suite.lock.json").read_bytes() != local:
        raise ValueError("reviewer and LOS locks differ")
    return revision, hashlib.sha256(local).hexdigest()


def _witness_hash():
    """Hash runtime inputs, excluding witness results and plan status."""
    paths = [
        ROOT / name
        for name in (
            "src/los",
            "data/reference",
            "data/review",
            "suite_data",
            "suite.lock.json",
            "uv.lock",
            "pyproject.toml",
            "tests/fixtures/seed",
            "tests/conftest.py",
            "tests/api",
            "scripts/verify_rdd_join.py",
        )
    ]
    digest = hashlib.sha256()
    files = []
    for item in paths:
        if item.is_symlink() or not item.exists():
            raise ValueError("missing or unsafe witness input")
        if item.is_dir():
            files.extend(p for p in item.rglob("*") if "__pycache__" not in p.parts and (p.is_file() or p.is_symlink()))
        else:
            files.append(item)
    for path in sorted(files):
        if path.is_symlink():
            raise ValueError("unsafe witness input")
        name = path.relative_to(ROOT).as_posix().encode()
        data = path.read_bytes()
        digest.update(len(name).to_bytes(8, "big"))
        digest.update(name)
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(hashlib.sha256(data).digest())
    return digest.hexdigest()


def _native_witness(request, http_response, expected=None, *, march_fixture=False):
    """Reassemble the same input locally and expose only the selected rule outcomes."""
    if expected is None:
        expected = {"hpml": {"HPML-SPREAD": "applies"}, "ybs": {"YBS-PERSON-BEGINNING-EXPERIENCE": "eligible"}}
    program = (
        "import contextlib,io,json,sys\n"
        "with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):\n"
        " from compliance_common import review_views\n"
        " options={'march_fixture':True} if sys.argv[2]=='march' else {}\n"
        " response,decisions,_=review_views.assemble(sys.stdin.buffer.read(),**options)\n"
        "wanted=json.loads(sys.argv[1])\n"
        "rules={d:{r['rule_id']:r['outcome'] for r in decisions[d]['rules'] if r['rule_id'] in names}\n"
        " for d,names in wanted.items()}\n"
        "print(json.dumps({'input_digest':response['input_digest'],'decision_digest':response['decision_digest'],"
        "'decisions_digest':response['decisions_digest'],'rules':rules},sort_keys=True,separators=(',',':')))\n"
    )
    environment = {"PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1"}
    result = subprocess.run(
        [os.environ["RDD_REVIEW_PYTHON"], "-c", program, json.dumps(expected), "march" if march_fixture else ""],
        input=canonical(request),
        capture_output=True,
        cwd=os.environ["RDD_REVIEW_ROOT"],
        env=environment,
        timeout=10,
        check=True,
    )
    if len(result.stdout) > 4096 or len(result.stderr) > 4096:
        raise ValueError("native witness output exceeds its bound")
    proof = json.loads(result.stdout)
    if any(proof[key] != http_response[key] for key in ("input_digest", "decision_digest", "decisions_digest")):
        raise ValueError("native witness differs from the HTTP decision")
    if proof["rules"] != expected:
        raise ValueError("native rule outcomes differ from the synthetic expectations")
    return proof["rules"]


def _prepare(api, database):
    """Use real evidence acts, then scaffold the synthetic consummation.

    The fixture creates a loan and executed terms directly. It does not claim
    that the LOS closing gates ran or that this is a booked workflow proof.
    """
    _checked(api.post(f"/applications/{APP}/assignment", {"assigned_officer_user_id": "u-officer"}, "u-officer"))
    clock(api, "2026-10-07T09:00:00-05:00")
    with open_session(database, REFERENCE_DIR) as rt:
        now = rt.clock.now()
        rt.conn.execute(
            "INSERT INTO pricing_terms (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            ("poc-synthetic-pricing", REQUEST, now.isoformat(), "u-officer"),
        )
        for field, val, source in (
            ("rate_type", "fixed", "staff_observed"),
            ("rate_set_date", date(2026, 10, 7), "staff_observed"),
            ("apr", Decimal("9.000"), "system_derived"),
        ):
            rt.store.set("pricing_terms", "poc-synthetic-pricing", field, val, source=source, collected_by="u-officer")
    doc = prepare(api)
    _checked(fact(api, "party", "s01-party-1", {"produces_agricultural_products": "Y"}, supporting_document_id=doc))
    experience = value(api, doc)
    experience.update(earliest_start="2018-01-01", latest_start="2018-02-01")
    _checked(save(api, experience, doc))
    clock(api, "2027-03-20T09:00:00-06:00")
    with open_session(database, REFERENCE_DIR) as rt:
        now = rt.clock.now()
        rt.conn.execute(
            "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            ("poc-synthetic-loan", REQUEST, now.isoformat(), "u-officer"),
        )
        rt.store.set(
            "loan", "poc-synthetic-loan", "consummated_at", now, source="staff_observed", collected_by="u-officer"
        )
        rt.conn.execute(
            "INSERT INTO term_set (credit_request_id, stage, amount, rate, maturity_date, first_payment_date, "
            "accrual_basis, payment_frequency, payment_amount, recorded_by, recorded_at) "
            "VALUES (?, 'executed', '250000', '9', '2057-03-20', '2027-04-20', 'actual_365', "
            "'monthly', '1000', 'u-officer', ?)",
            (REQUEST, now.isoformat()),
        )


def _initialize(database, temporary):
    """Load a temporary seed copy with receipt before the synthetic rate lock."""
    seed = Path(temporary) / "seed"
    shutil.copytree(SEED_DIR, seed)
    application = seed / "s01-rural-home/application.csv"
    with application.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    if len(rows) != 1 or rows[0]["id"] != APP or not fields:
        raise ValueError("synthetic seed application changed")
    rows[0]["received_at"] = "2026-10-01T09:00:00-05:00"
    with application.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    all_operations()
    catalog = load_catalog(REFERENCE_DIR)
    conn = connect(database)
    try:
        init_db(conn, catalog)
        load_reference(conn, REFERENCE_DIR)
        load_parameters(conn, REFERENCE_DIR)
        start = datetime.fromisoformat("2026-10-01T09:00:00-05:00")
        load_seed(conn, catalog, FactStore(conn, catalog, FixedClock(start)), seed)
        conn.execute("INSERT INTO app_setting (key, value) VALUES ('demo_now', ?)", (start.isoformat(),))
    finally:
        conn.close()


def witness():
    """Use real HTTP and the actual configured child, with disposable synthetic input."""
    if not os.environ.get("RDD_REVIEW_PYTHON") or not os.environ.get("RDD_REVIEW_ROOT"):
        raise ValueError("configure the local review Python and root")
    reviewer, lock_hash = _reviewer_identity()
    input_hash = _witness_hash()
    prior_key = os.environ.get("RDD_REVIEW_REF_KEY")
    os.environ["RDD_REVIEW_REF_KEY"] = "poc-synthetic-reference-key-only-0123456789"
    try:
        with tempfile.TemporaryDirectory(prefix="los-rdd-poc-") as temp:
            database = Path(temp) / "synthetic.sqlite3"
            _initialize(database, temp)
            with _http(database) as api:
                _prepare(api, database)
                before = _database_digest(database)
                officer = _checked(api.get(REVIEW_PATH, "u-officer"))
                examiner = _checked(api.get(REVIEW_PATH, "u-exam"))
                if (
                    officer.headers.get("cache-control") != "no-store"
                    or examiner.headers.get("cache-control") != "no-store"
                ):
                    raise ValueError("review response is cacheable")
                if api.get(REVIEW_PATH, "u-uw1").status_code != 403:
                    raise ValueError("unapproved role can read review")
                if api.get(REVIEW_PATH, "u-exam", role="loan_officer").status_code != 403:
                    raise ValueError("caller role override was accepted")
                if api.get(REVIEW_PATH.replace(REQUEST, "unknown-request"), "u-exam").status_code != 404:
                    raise ValueError("unknown request was accepted")
                saved_root = os.environ.pop("RDD_REVIEW_ROOT")
                try:
                    unavailable = _checked(api.get(REVIEW_PATH, "u-exam")).json()
                    if unavailable.get("availability") != "unavailable" or "review" in unavailable:
                        raise ValueError("unavailable helper produced a review")
                finally:
                    os.environ["RDD_REVIEW_ROOT"] = saved_root
                one, two = officer.json(), examiner.json()
            if one.get("availability") != "available" or two.get("availability") != "available":
                raise ValueError("the real reviewer is unavailable")
            if one.get("policy_alignment") != "not_verified" or two.get("policy_alignment") != "not_verified":
                raise ValueError("unexpected policy-alignment claim")
            a, b = one["review"], two["review"]
            if (a["view"]["kind"], b["view"]["kind"]) != ("loan_officer", "examiner"):
                raise ValueError("wrong audience projection")
            if any(a[key] != b[key] for key in ("input_digest", "decision_digest", "bundle_digest", "domains")):
                raise ValueError("audience results differ")
            for key in ("hpml", "ybs"):
                item = next(x for x in a["domains"] if x["domain"] == key)
                if item["state"] in {"not_run", "unavailable"}:
                    raise ValueError(f"{key} did not reach the evaluator")
            if len(a["domains"]) != 18 or not a.get("auditor"):
                raise ValueError("domain or auditor coverage is incomplete")
            with open_session(database, REFERENCE_DIR) as rt:
                scoped = snapshot(rt, APP, REQUEST, "examiner")
            native = _native_witness(scoped, b)
            if _database_digest(database) != before:
                raise ValueError("review changed the database")
            if _witness_hash() != input_hash or _reviewer_identity() != (reviewer, lock_hash):
                raise ValueError("witness inputs changed during the review")
            return a, reviewer, lock_hash, input_hash, native
    finally:
        if prior_key is None:
            os.environ.pop("RDD_REVIEW_REF_KEY", None)
        else:
            os.environ["RDD_REVIEW_REF_KEY"] = prior_key


def artifacts(witnessed):
    """Return stable, explicitly limited proof text and the domain matrix."""
    result, reviewer, lock_hash, input_hash, native = witnessed
    summary = (
        "# Scoped local RDD PoC witness\n\n"
        "This is synthetic data. The review used real HTTP and a real local reviewer for both roles. "
        "The fixture scaffolds a consummated loan and executed terms directly; it does not prove the closing gates. "
        "The document and YBS experience used normal evidence operations. "
        "The fixture assumes an extended rate lock from October 2026 to March 2027. "
        "Policy alignment is not verified. This record does not complete the full joined tour.\n\n"
        f"- Bundle: `{result['bundle_digest']}`\n"
        f"- Shared lock SHA-256: `{lock_hash}`\n"
        f"- Reviewer revision: `{reviewer}`\n"
        f"- LOS witness input SHA-256: `{input_hash}`\n"
        f"- Input: `{result['input_digest']}`\n"
        f"- Decision: `{result['decision_digest']}`\n"
        f"- Auditor: `{result['auditor']['state']}`\n"
        f"- HPML-SPREAD: `{native['hpml']['HPML-SPREAD']}`\n"
        f"- YBS-PERSON-BEGINNING-EXPERIENCE: `{native['ybs']['YBS-PERSON-BEGINNING-EXPERIENCE']}`\n"
    )
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(("domain", "state", "coverage", "comparison", "reason"))
    for item in result["domains"]:
        writer.writerow((item["domain"], item["state"], item["coverage"], item["comparison"], item.get("reason", "")))
    return summary, buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live-local", action="store_true")
    mode.add_argument("--fixtures", action="store_true")
    parser.add_argument("--scope", choices=["poc", "portfolio"])
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--record", action="store_true")
    action.add_argument("--check-record", action="store_true")
    args = parser.parse_args()
    if args.fixtures and (args.scope or args.record or args.check_record):
        parser.error("--fixtures uses the released local test vectors without recording an operator witness")
    if args.live_local and not (args.record or args.check_record):
        parser.error("--live-local requires --record or --check-record")
    try:
        if args.fixtures:
            from verify_rdd_portfolio import fixture_inventory

            fixture_inventory()
            print("Verified the released 18-domain, auditor and D01–D25 fixture inventory")
            return 0
        if args.scope == "poc":
            summary, matrix = artifacts(witness())
            summary_path, matrix_path = SUMMARY, MATRIX
        else:
            from verify_rdd_portfolio import observe, render, require_full_acceptance

            report = observe(full_decisions=args.scope is None)
            slug = "cycle-11-portfolio" if args.scope == "portfolio" else "cycle-11"
            if args.scope is None:
                require_full_acceptance(report)
            summary, matrix = render(report)
            summary_path = SUMMARY.with_name(f"{slug}-summary.md")
            matrix_path = MATRIX.with_name(f"{slug}-matrix.csv")
        if args.record:
            summary_path.write_text(summary, encoding="utf-8")
            matrix_path.write_text(matrix, encoding="utf-8")
        elif summary_path.read_text(encoding="utf-8") != summary or matrix_path.read_text(encoding="utf-8") != matrix:
            raise ValueError("the committed record differs from the current witness")
    except (
        AssertionError,
        OSError,
        ValueError,
        KeyError,
        StopIteration,
        subprocess.SubprocessError,
        httpx.HTTPError,
    ) as error:
        print(f"RDD witness failed: {error}")
        return 1
    print("RDD witness verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
