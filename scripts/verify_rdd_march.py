#!/usr/bin/env python3
"""Run me when: I verify the March assumption demo through normal booking and joined review."""

import argparse
import csv
import hashlib
import io
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from playwright.sync_api import Error, sync_playwright
from verify_rdd_browser import check_page
from verify_rdd_join import (
    ROOT,
    _checked,
    _database_digest,
    _http,
    _initialize,
    _native_witness,
    _reviewer_identity,
    _witness_hash,
    open_session,
    snapshot,
)

from los.review.hpml import MARCH_FIXTURE_REQUEST, _benchmark
from los.rules import determinations
from los.web.app import create_app

sys.path.insert(0, str(ROOT / "test-cases"))
from cases import hp01  # noqa: E402
from harness import Api, Case, CaseResult, CheckFailed  # noqa: E402

RECORD = ROOT / "test-cases/results/cycle-11-march-booked.md"
MATRIX = ROOT / "test-cases/results/cycle-11-march-booked.csv"


def _stage_synthetic_apor(database):
    """Give the isolated LOS pricing table the same projected observation as Compliance."""
    origin = _benchmark(date(2026, 12, 10), datetime.fromisoformat("2027-03-01T09:00:00-06:00"))
    if origin is None:
        raise ValueError("the fixed 30-year APOR observation is unavailable")
    with open_session(database) as runtime:
        changed = runtime.conn.execute(
            "UPDATE apor SET apor=? WHERE table_date=? AND rate_type=? AND term_years=? AND apor=?",
            (origin["apor"], "2027-03-01", "fixed", 30, "6.550"),
        )
        if changed.rowcount != 1:
            raise ValueError("the booked scenario's original fixture row changed")
        runtime.conn.commit()


def _book(
    api, *, record_credit_action=None, send_estimate=None, before_cd=None, appraisal_document=None, before_complete=None
):
    """Run the existing HTTP workflow and capture only the selected request."""
    system_api = Api(str(api.client.base_url))
    result = CaseResult("HP-01", "Booked consumer home fixture")
    selected = {}

    def assign(stage, case, ids, _persona):
        if stage == "before_estimate":
            selected.update(application=ids["app"], request=ids["request"])
            case.ok(
                case.api.post(
                    f"/applications/{ids['app']}/assignment",
                    {"assigned_officer_user_id": "u-officer"},
                    "u-officer",
                ),
                "assign the booked demo to the reviewing officer",
            )
        elif stage == "before_cd" and before_cd is not None:
            before_cd(case, ids, _persona)

    try:
        hp01(
            Case(system_api, result),
            checkpoint=assign,
            record_credit_action=record_credit_action,
            send_estimate=send_estimate,
            appraisal_document=appraisal_document,
            before_complete=before_complete,
        )
    except CheckFailed as error:
        codes = re.findall(r"""["']code["']:\s*["']([\w-]+)["']""", result.checks[-1].detail)
        raise ValueError(f"booked workflow failed at {error}: {', '.join(codes)}") from None
    if not result.passed or not result.checks or not selected:
        raise ValueError(f"booked workflow did not pass: {[check.text for check in result.checks if not check.passed]}")
    return selected["application"], selected["request"], len(result.checks)


def _review(api, database, application, request):
    path = f"/applications/{application}/credit-requests/{request}/compliance-review"
    before = _database_digest(database)
    default = _checked(api.get(path, "u-exam")).json()
    default_view = default["review"]
    hpml = next(d for d in default_view["domains"] if d["domain"] == "hpml")
    if "scenario" in default or hpml["state"] != "not_run" or _database_digest(database) != before:
        raise ValueError("the default review admitted an unobserved APOR or changed the database")
    with open_session(database) as runtime:
        runtime.conn.execute("INSERT INTO app_setting (key, value) VALUES (?, ?)", (MARCH_FIXTURE_REQUEST, request))
        runtime.conn.commit()
    before = _database_digest(database)
    views = []
    for role, user in (("loan_officer", "u-officer"), ("examiner", "u-exam")):
        response = _checked(api.get(path, user))
        answer = response.json()
        review = answer["review"]
        if (
            answer.get("scenario") != "march-2027-synthetic"
            or response.headers.get("cache-control") != "no-store"
            or review["view"]["kind"] != role
        ):
            raise ValueError("booked role view is unavailable or cacheable")
        views.append(review)
    for field in ("input_digest", "decision_digest", "domains", "auditor"):
        if views[0][field] != views[1][field]:
            raise ValueError(f"role results differ on {field}")
    day = _compare_native_hpml(database, application, request, views[1])
    if api.get(path, "u-officer2").status_code != 403 or _database_digest(database) != before:
        raise ValueError("assignment refusal or database integrity check failed")
    return views[1], day


def _compare_native_hpml(database, application, request, examiner_view):
    """Verify both native readers against the same booked HPML spread inputs."""
    with open_session(database) as runtime:
        scoped = snapshot(runtime, application, request, "examiner")
        native_los = determinations.current(runtime.conn, "AR-05", request)
    field = next(ev for ev in scoped["evidence"] if ev["domain"] == "hpml" and ev["field"] == "/apor")
    hpml = next(entry for entry in scoped["cases"] if entry["domain"] == "hpml")
    if scoped["stage"] != "booked" or field["source_type"] != "derived" or hpml["case"]["apor"] != Decimal("7.280"):
        raise ValueError("booked case or synthetic APOR source is wrong")
    spread = hpml["case"]["apr"] - hpml["case"]["apor"]
    if (
        native_los is None
        or native_los.outcome != "not_hpml"
        or Decimal(native_los.details["rate_spread"]) != spread
        or Decimal(native_los.details["threshold"]) != Decimal("1.5")
    ):
        raise ValueError("LOS and Compliance selected different projected spread inputs or outcomes")
    _native_witness(
        scoped,
        examiner_view,
        {"hpml": {"HPML-SPREAD": "does_not_apply"}, "auditor": {"AUD-AGENTS": "unable_to_determine"}},
        march_fixture=True,
    )
    return hpml["case"]["rate_set_date"]


def _screens(api, database, application, request):
    before = _database_digest(database)
    origin = str(api.client.base_url).rstrip("/")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            app_path = f"/applications/{application}"
            check_page(browser, origin, "u-officer", app_path, "Actions", "Findings and evidence", synthetic=True)
            check_page(
                browser,
                origin,
                "u-exam",
                f"{app_path}/compliance-file",
                "Findings and evidence",
                "Actions",
                synthetic=True,
            )
            for actor in ("u-uw1", "u-appr1", "u-closer"):
                context = browser.new_context()
                try:
                    sign_in = context.request.post(f"{origin}/sign-in", form={"user_id": actor}, max_redirects=0)
                    page = context.new_page()
                    opened = page.goto(origin + app_path)
                    if sign_in.status != 303 or opened is None or opened.status != 200:
                        raise ValueError("another workflow role could not open the booked application")
                    if page.get_by_role("link", name="Open independent review").count():
                        raise ValueError("a restricted workflow role can see an independent review link")
                    url = f"{origin}{app_path}/credit-requests/{request}/compliance-review"
                    denied = page.goto(url)
                    if denied is None or denied.status != 403:
                        raise ValueError("a restricted workflow role can open the review")
                finally:
                    context.close()
        finally:
            browser.close()
    if _database_digest(database) != before:
        raise ValueError("booked browser review changed the database")


def _source_hash():
    digest = hashlib.sha256(_witness_hash().encode())
    for relative in (
        "scripts/verify_rdd_march.py",
        "scripts/verify_rdd_browser.py",
        "test-cases/cases.py",
        "test-cases/flows.py",
        "test-cases/data.py",
        "test-cases/harness.py",
    ):
        digest.update((ROOT / relative).read_bytes())
    return digest.hexdigest()


def witness():
    reviewer, lock = _reviewer_identity()
    source = _source_hash()
    original_key = os.environ.get("RDD_REVIEW_REF_KEY")
    os.environ["RDD_REVIEW_REF_KEY"] = "march-booked-fixture-reference-key-0123456789"
    try:
        with tempfile.TemporaryDirectory(prefix="los-rdd-march-") as folder:
            database = Path(folder) / "synthetic.sqlite3"
            _initialize(database, folder)
            _stage_synthetic_apor(database)
            with _http(database, app_factory=create_app) as api:
                application, request, checks = _book(api)
                review, day = _review(api, database, application, request)
                _screens(api, database, application, request)
    finally:
        if original_key is None:
            del os.environ["RDD_REVIEW_REF_KEY"]
        else:
            os.environ["RDD_REVIEW_REF_KEY"] = original_key
    if _reviewer_identity() != (reviewer, lock) or _source_hash() != source:
        raise ValueError("witness inputs changed during the review")
    summary = (
        "# March synthetic booked review witness\n\n"
        f"The existing HP-01 workflow passed {checks} HTTP assertions. It reached booking through the normal "
        "operations, including valuation and disclosure evidence, approval, executed terms, consummation and funding. "
        "The reviewer read the booked loan in both roles. The role commitments matched and the review left the "
        "disposable database unchanged. An unassigned officer received HTTP 403.\n\n"
        "In Chromium, the loan officer opened Actions and the examiner opened Findings and evidence. Both views "
        "showed the demonstration notice. The underwriter, approver and closer could open the booked application "
        "but received HTTP 403 for the review.\n\n"
        f"The fixture rate-set date is {day}. It carries forward the verified December 10, 2026 observation "
        "of 7.280 percent as a synthetic 30-year fixed APOR. The default review held that slot. Enabling the "
        "scenario for the one booked request yielded derived evidence and the native finding "
        "`HPML-SPREAD=does_not_apply`. The disposable LOS pricing table used that same 7.280 value. "
        "LOS recorded `AR-05=not_hpml` at the same spread.\n\n"
        "The native auditor ran on the evaluated domain. Its missing-agent check stayed "
        "`unable_to_determine`. The other domain slots and skipped comparisons remain visible.\n\n"
        f"- Reviewer revision: `{reviewer}`\n"
        f"- Shared lock SHA-256: `{lock}`\n"
        f"- LOS witness input SHA-256: `{source}`\n"
        f"- Auditor: `{review['auditor']['state']}`\n"
    )
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("domain", "state", "coverage", "comparison", "reason"))
    for item in review["domains"]:
        writer.writerow((item["domain"], item["state"], item["coverage"], item["comparison"], item.get("reason", "")))
    return summary, output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--record", action="store_true")
    action.add_argument("--check-record", action="store_true")
    args = parser.parse_args()
    try:
        for target, content in zip((RECORD, MATRIX), witness(), strict=True):
            if args.record:
                target.write_text(content, encoding="utf-8")
            elif target.read_text(encoding="utf-8") != content:
                raise ValueError(f"booked witness differs from {target.name}")
    except (AssertionError, Error, KeyError, OSError, ValueError, StopIteration, subprocess.SubprocessError) as error:
        print(f"March booked witness failed: {error}")
        return 1
    print("March booked witness verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
