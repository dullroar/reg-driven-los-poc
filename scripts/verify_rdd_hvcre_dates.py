# Run me when: you need to verify dated HVCRE evidence and historical booking holds.
"""Probe dated HVCRE applicability through normal synthetic farm operations.

The 2024 final rule's effective date is 2025-01-01 (89 FR 25117):
https://www.federalregister.gov/documents/2024/04/10/2024-07060/risk-weighting-of-high-volatility-commercial-real-estate-hvcre-exposures
FCA's 2024-10-16 memorandum extended implementation until 2026-01-01:
https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/303/ImplementationDateHVCREFinalRuleInfoMemo.pdf
These are synthetic operational replays, not historical loans or evidence that
the frozen 2026 reviewer release was installed on those past dates. A missing
loan event and unrecorded material changes are never inferred away.
The demonstration lender has no verified historical role and underwriting evidence
for these dates. The historical cases remain held; the 2027 booking is separate.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from cases import hp02  # noqa: E402
from flows import set_clock  # noqa: E402
from harness import Api, Case, CaseResult, CheckFailed  # noqa: E402
from verify_rdd_join import _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_portfolio import _mark_fixture, _views  # noqa: E402


def synthetic_native_boundary():
    """Exercise hypothetical 2025 dates separately from the held LOS cases."""
    program = """
import json
from compliance_mcp.hvcre.rules import evaluate_hvcre
cases = [
    {"loan_date": "2024-12-31"},
    {"loan_date": "2025-01-01"},
    {"loan_date": "2025-12-31"},
    {"loan_date": "2026-01-01"},
    {"loan_date": "2026-01-02"},
    {"loan_date": "2025-01-01", "material_change_after_closing": False},
    {"loan_date": "2025-01-01", "material_change_after_closing": True, "material_change_date": "2026-01-01"},
]
print(json.dumps([[r["outcome"] for r in evaluate_hvcre(case)["rule_results"][:2]] for case in cases]))
"""
    result = subprocess.run(
        [os.environ["RDD_REVIEW_PYTHON"], "-c", program],
        cwd=os.environ["RDD_REVIEW_ROOT"],
        capture_output=True,
        check=True,
        timeout=15,
    )
    values = json.loads(result.stdout)
    if values != [
        ["unable_to_determine", "unable_to_determine"],
        ["applies", "unable_to_determine"],
        ["applies", "unable_to_determine"],
        ["applies", "applies"],
        ["applies", "applies"],
        ["applies", "does_not_apply"],
        ["applies", "applies"],
    ]:
        raise ValueError("the synthetic native 2025 boundary changed")
    return dict(
        zip(
            (
                "2024-12-31",
                "2025-01-01",
                "2025-12-31",
                "2026-01-01",
                "2026-01-02",
                "no_material_change",
                "change_on_2026_01_01",
            ),
            values,
            strict=True,
        )
    )


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    rows = []
    with tempfile.TemporaryDirectory(prefix="los-hvcre-dates-") as folder:
        root = Path(folder)
        for day in ("2024-12-31", "2025-01-01", "2025-12-31", "2026-01-01", "2026-01-02", "2027-03-01"):
            db = root / f"{day}.sqlite3"
            _initialize(db, root / f"seed-{day}")
            with _http(db) as api:
                selected = {}
                result = CaseResult("HVCRE-DATE", "Synthetic dated farm booking")

                def assign(case, ids, _persona, *, target=selected):
                    target.update(application=ids["app"], request=ids["request"])
                    case.ok(
                        case.api.post(
                            f"/applications/{ids['app']}/assignment",
                            {"assigned_officer_user_id": "u-officer"},
                            "u-officer",
                        ),
                        "assign reviewer",
                    )

                try:
                    hp02(Case(Api(str(api.client.base_url)), result), checkpoint=assign, fixture_day=day)
                except CheckFailed as error:
                    if not selected:
                        detail = result.checks[-1].detail
                        if (
                            day >= "2026-01-01"
                            or result.checks[-1].text != "take the application (HTTP 200)"
                            or detail
                            != (
                                "HTTP 403: {'error': {'code': 'role', "
                                "'message': 'The dated role catalog needs review.'}}"
                            )
                        ):
                            raise ValueError(f"historical setup failed: {detail}") from error
                        rows.append(
                            {
                                "date": day,
                                "los": "held_before_application",
                                "blockers": ["dated_role_catalog_review"],
                                "native": "not_run_no_loan_event",
                            }
                        )
                        continue
                    if day >= "2027-03-01" or not selected or result.checks[-1].text != "gate G-03 (decision) passes":
                        raise ValueError(f"{day} booking failed: {result.checks[-1].detail}") from error
                    app = selected["application"]
                    gate = api.get(f"/applications/{app}/gates/G-03", "u-officer").json()
                    blockers = sorted(item["code"] for item in gate["blockers"])
                    if blockers != ["AR-12_INDETERMINATE", "AR-15_INDETERMINATE"]:
                        raise ValueError("the historical gate hold changed") from None
                    with open_session(db) as rt:
                        events = rt.conn.execute(
                            "SELECT COUNT(*) FROM event WHERE application_id=? AND event_type='EV-16'", (app,)
                        ).fetchone()[0]
                    if events:
                        raise ValueError("held case unexpectedly has a consummation event") from None
                    rows.append(
                        {
                            "date": day,
                            "los": "held_before_consummation",
                            "blockers": blockers,
                            "native": "not_run_no_loan_event",
                        }
                    )
                    continue
                if day < "2027-03-01" or not result.passed:
                    raise ValueError("the historical booking result changed")
                app, request = selected["application"], selected["request"]
                set_clock(Case(Api(str(api.client.base_url)), result), "2027-03-01")
                _mark_fixture(db, request)

                def verify(database, application, credit_request, examiner, *, expected=day):
                    with open_session(database) as rt:
                        scoped = snapshot(rt, application, credit_request, "examiner")
                    hvcre = next(entry for entry in scoped["cases"] if entry["domain"] == "hvcre")
                    if scoped["input_digest"] != examiner["input_digest"] or hvcre["state"] != "ready":
                        raise ValueError("the actual booked HVCRE scope changed")
                    case = hvcre["case"]
                    if (case.get("loan_date"), case.get("credit_facility_amount")) != (expected, 425000):
                        raise ValueError("the consummation event or originated amount changed")
                    if "material_change_after_closing" in case or "capital" in case:
                        raise ValueError("the dated fixture inferred a modification or LTV facts")
                    _native_witness(
                        scoped,
                        examiner,
                        {
                            "hvcre": {
                                "HVCRE-EFFECTIVE": "applies",
                                "HVCRE-IMPLEMENTATION": "applies",
                                "HVCRE-EXCL-SMALL-LOAN": "applies",
                            }
                        },
                        march_fixture=True,
                    )

                native, _ = _views(api, db, app, request, "hvcre-" + day, verify_native=verify)
                rows.append(
                    {
                        "date": day,
                        "los": "booked",
                        "native": next(entry["state"] for entry in native if entry["domain"] == "hvcre"),
                    }
                )
    return {"los_cases": rows, "hypothetical_2025_native_date_rules": synthetic_native_boundary()}


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
