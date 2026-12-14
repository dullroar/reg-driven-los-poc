# Run me when: you need to verify booked escrow evidence and changed payment terms.
"""Verify scoped account establishment on disposable synthetic booked homes.

The actual non-HPML booked scenario supplies account evidence, not a legal
exemption. CFPB's published 12 CFR 1026.35(b) requires a qualifying account
before consummation when applicable: https://www.consumerfinance.gov/rules-policy/regulations/1026/2026-04-08/35/
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from flows import set_clock  # noqa: E402
from harness import Api, Case, CaseResult  # noqa: E402
from verify_rdd_join import _checked, _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_march import _book, _stage_synthetic_apor  # noqa: E402
from verify_rdd_portfolio import _mark_fixture, _views  # noqa: E402


def _record_account(case, application, request, payment):
    document = case.ok(
        case.api.post(
            "/documents",
            {
                "application_id": application,
                "document_type": "other",
                "source": "Synthetic escrow account and analysis",
            },
            "u-officer",
        ),
        "record escrow source",
    )["document_id"]
    return case.ok(
        case.api.post(
            f"/applications/{application}/credit-requests/{request}/escrow-accounts",
            {
                "established_at": "2027-03-01T09:01:00-06:00",
                "analysis_at": "2027-03-01T09:00:00-06:00",
                "account_document_id": document,
                "analysis_document_id": document,
                "payment_document_id": document,
                "first_payment_date": "2027-05-01",
                "loan_condition": True,
                "mortgage_payment": payment,
                "payment_basis": "mortgage_total",
                "charges": [
                    {
                        "kind": "tax",
                        "amount": "1200.00",
                        "disbursement_date": "2027-12-01",
                        "source": "Synthetic tax bill",
                        "deadlines_reviewed": True,
                        "document_id": document,
                    }
                ],
            },
            "u-officer",
        ),
        "record the escrow account",
    )


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    result = []
    with tempfile.TemporaryDirectory(prefix="los-escrow-") as folder:
        root = Path(folder)
        for scenario in ("account_before_closing", "late_recorded_account"):
            db = root / f"{scenario}.sqlite3"
            _initialize(db, root / f"seed-{scenario}")
            _stage_synthetic_apor(db)
            with _http(db) as api:

                def before_cd(case, ids, persona):
                    set_clock(case, "2027-03-01T09:02:00-06:00")
                    _record_account(case, ids["app"], ids["request"], persona["terms"]["payment_amount"])

                app, request, _ = _book(api, before_cd=before_cd if scenario == "account_before_closing" else None)
                _mark_fixture(db, request)

                def verify(database, application, credit_request, examiner, *, expected=scenario):
                    with open_session(database) as rt:
                        scoped = snapshot(rt, application, credit_request, "examiner")
                    hpml = next(item for item in scoped["cases"] if item["domain"] == "hpml")
                    if scoped["input_digest"] != examiner["input_digest"] or hpml["state"] != "ready":
                        raise ValueError("the native HPML scope changed")
                    case = hpml["case"]
                    if expected == "account_before_closing":
                        if case.get("escrow_established_before_consummation") is not True:
                            raise ValueError("the recorded account is missing")
                    elif "escrow_established_before_consummation" in case:
                        raise ValueError("a missing or late-recorded account was inferred")
                    if any(name.startswith("escrow_exemption") for name in case):
                        raise ValueError("an exception attestation was converted into a legal exemption")
                    _native_witness(scoped, examiner, {"hpml": {"HPML-SPREAD": "does_not_apply"}}, march_fixture=True)

                views, _ = _views(api, db, app, request, scenario, verify_native=verify)
                if scenario == "account_before_closing":
                    _checked(
                        api.post(
                            f"/entities/credit_request/{request}/facts",
                            {
                                "values": {"first_payment_date": "2027-06-01"},
                                "source": "staff_observed",
                                "change_reason": "Synthetic changed payment date",
                            },
                            "u-officer",
                        )
                    )
                    _views(
                        api,
                        db,
                        app,
                        request,
                        "stale_account",
                        verify_native=lambda *args: verify(*args, expected="stale_account"),
                    )
                else:
                    case = Case(Api(str(api.client.base_url)), CaseResult("D09-LATE", "Late recording"))
                    _record_account(case, app, request, "1778.03")
                    _views(api, db, app, request, scenario, verify_native=verify)
                result.append(
                    {
                        "scenario": scenario,
                        "hpml": next(x["state"] for x in views if x["domain"] == "hpml"),
                        "account_mapped": scenario == "account_before_closing",
                        "changed_payment_withheld": scenario == "account_before_closing",
                    }
                )
    return result


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
