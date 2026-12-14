#!/usr/bin/env python3
# Run me when: checking the joined review in the loan-officer and examiner screens.
"""Run both signed-in browser views on the disposable loopback witness."""

from __future__ import annotations

import argparse
import hashlib
import os
import secrets
import tempfile
from pathlib import Path

from playwright.sync_api import Error, sync_playwright
from verify_rdd_join import APP, ROOT, _database_digest, _http, _initialize, _prepare, _reviewer_identity, _witness_hash

from los.web.app import create_app

RECORD = ROOT / "test-cases/results/cycle-11-poc-browser.md"


def check_page(browser, url, user, source, expected, restricted, *, synthetic=False):
    context = browser.new_context()
    try:
        page = context.new_page()
        page.set_default_timeout(12_000)
        sign_in = context.request.post(f"{url}/sign-in", form={"user_id": user}, max_redirects=0)
        if sign_in.status != 303:
            raise ValueError("synthetic sign-in failed")
        response = page.goto(f"{url}{source}")
        if response is None or response.status != 200:
            raise ValueError("review entry page failed")
        with page.expect_navigation() as navigation:
            page.get_by_role("link", name="Open independent review").click()
        opened = navigation.value
        if opened is None or opened.status != 200 or opened.headers.get("cache-control") != "no-store":
            raise ValueError("review screen failed or is cacheable")
        page.get_by_role("heading", name="Independent review", exact=True).wait_for()
        page.get_by_role("heading", name=expected, exact=True).wait_for()
        if page.get_by_role("heading", name=restricted, exact=True).count():
            raise ValueError("review screen exposed another role's section")
        if not page.get_by_role("status").inner_text().startswith("Review state:"):
            raise ValueError("review screen did not receive a real result")
        if synthetic:
            page.get_by_text("March demonstration assumptions apply to this review.", exact=False).wait_for()
    finally:
        context.close()


def witness():
    reviewer, lock = _reviewer_identity()
    source = _witness_hash()
    probe = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    prior_key = os.environ.get("RDD_REVIEW_REF_KEY")
    os.environ["RDD_REVIEW_REF_KEY"] = secrets.token_hex(32)
    try:
        with tempfile.TemporaryDirectory(prefix="los-rdd-browser-") as temp:
            database = Path(temp) / "synthetic.sqlite3"
            _initialize(database, temp)
            with _http(database, app_factory=create_app) as api:
                _prepare(api, database)
                before = _database_digest(database)
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(headless=True)
                    try:
                        url = str(api.client.base_url).rstrip("/")
                        check_page(
                            browser, url, "u-officer", f"/applications/{APP}", "Actions", "Findings and evidence"
                        )
                        check_page(
                            browser,
                            url,
                            "u-exam",
                            f"/applications/{APP}/compliance-file",
                            "Findings and evidence",
                            "Actions",
                        )
                    finally:
                        browser.close()
                if _database_digest(database) != before:
                    raise ValueError("browser review changed the database")
        if _reviewer_identity() != (reviewer, lock) or _witness_hash() != source:
            raise ValueError("browser witness inputs changed")
    finally:
        if prior_key is None:
            os.environ.pop("RDD_REVIEW_REF_KEY", None)
        else:
            os.environ["RDD_REVIEW_REF_KEY"] = prior_key
    return (
        "# Joined demonstration browser witness\n\n"
        "Headless Chromium reached both review views through normal sign-in and existing application screens.\n\n"
        "- The assigned loan officer opened Actions from the selected application.\n"
        "- The examiner opened Findings and evidence from the compliance file.\n"
        "- Both views received local review responses, sent no-store headers and preserved the synthetic database.\n\n"
        f"Reviewer revision `{reviewer}`\n\n"
        f"Shared lock SHA-256 `{lock}`\n\n"
        f"LOS witness input SHA-256 `{source}`\n\n"
        f"Browser probe SHA-256 `{probe}`\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--record", action="store_true")
    action.add_argument("--check-record", action="store_true")
    args = parser.parse_args()
    try:
        actual = witness()
        if args.record:
            RECORD.write_text(actual, encoding="utf-8")
        elif RECORD.read_text(encoding="utf-8") != actual:
            raise ValueError("the committed browser record differs")
    except (Error, KeyError, OSError, ValueError) as error:
        print(f"Browser witness failed: {error}")
        return 1
    print("Both signed-in browser views verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
