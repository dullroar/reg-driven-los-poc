# Run me when: you need to verify joined flood notices at the nine- and ten-day boundaries.
"""Replay nine- and ten-day synthetic flood notice transactions.

The dates distinguish the March OI-03b service target; they do not decide the
legal reasonableness of a shorter period. FCA's interagency guidance says the
Agencies generally regard ten calendar days as reasonable, while the actual
circumstances matter: https://www.fca.gov/bank-oversight/guidance-faqs/flood-insurance
The borrower receipt comes from the matched actual delivery record.
Notice content review, servicer receipts and pledged contents remain unknown.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from cases import hp01  # noqa: E402
from flows import child, record, set_clock  # noqa: E402
from harness import Api, Case, CaseResult, CheckFailed  # noqa: E402
from verify_rdd_join import (  # noqa: E402
    _http,
    _initialize,
    _native_witness,
    _reviewer_identity,
    open_session,
    snapshot,
)
from verify_rdd_march import _stage_synthetic_apor  # noqa: E402
from verify_rdd_portfolio import _mark_fixture, _views  # noqa: E402


def _book(api, close_day, *, contents_amount=None, missing_probe=False, database=None):
    selected = {}
    result = CaseResult("FLOOD", "Synthetic designated flood booking")

    def configure(persona):
        persona["flood"] = {"flood_zone": "ae", "in_sfha": "Y", "community_participates": "Y"}

    def checkpoint(stage, case, ids, persona):
        if stage == "before_estimate":
            app, request = ids["app"], ids["request"]
            selected.update(application=app, request=request)
            if contents_amount is None and not missing_probe:
                record(
                    case,
                    "credit_request",
                    request,
                    {"flood_contents_collateral": json.dumps({"pledged": False})},
                    source="document",
                )
            elif contents_amount is not None:
                record(
                    case,
                    "credit_request",
                    request,
                    {
                        "flood_contents_collateral": json.dumps(
                            {
                                "pledged": True,
                                "building_id": ids["flood_structure"],
                                "nfip_limit": "100000.00",
                                "insurable_value": "80000.00",
                                "reference": "Synthetic pledged contents schedule",
                            }
                        )
                    },
                    source="document",
                )
            case.ok(
                case.api.post(
                    f"/applications/{app}/assignment", {"assigned_officer_user_id": "u-officer"}, "u-officer"
                ),
                "assign the reviewing officer",
            )
            notice = case.ok(
                case.api.post(
                    f"/applications/{app}/notices/N-06/send",
                    {"recipient_party_id": ids["primary"], "method": "in_person"},
                    "u-officer",
                ),
                "send the flood notice",
            )
            case.ok(
                case.api.post(
                    f"/communications/{notice['communication_ids'][0]}/receipt",
                    {"received_on": "2027-03-01", "receipt_note": "Signed at delivery"},
                    "u-officer",
                ),
                "record the borrower receipt",
            )
            contents_policy = (
                {
                    "contents_coverage": contents_amount,
                    "flood_contents_building_id": ids["flood_structure"],
                }
                if contents_amount is not None
                else {}
            )
            child(
                case,
                "collateral",
                ids["collateral"],
                "insurance_policy",
                {
                    "coverage_type": "flood",
                    "policy_kind": "nfip",
                    "carrier": "NFIP Direct",
                    "policy_number": "SYNTHETIC-FLOOD",
                    "effective_date": "2027-03-01",
                    "expiry_date": "2028-03-01",
                    "mortgagee_clause": "Demonstration Farm Credit ACA",
                    "building_coverage": "250000.00",
                    "building_allocations": json.dumps({ids["flood_structure"]: "250000.00"}),
                    **contents_policy,
                },
                source="document",
            )
            child(
                case,
                "collateral",
                ids["collateral"],
                "insurance_policy",
                {
                    "coverage_type": "hazard",
                    **persona["hazard"],
                    "effective_date": "2027-03-01",
                    "expiry_date": "2028-03-01",
                    "mortgagee_clause": "Demonstration Farm Credit ACA",
                },
                source="document",
            )
            if not missing_probe:
                options = case.ok(case.api.get(f"/applications/{app}/deadlines", "u-officer"), "read duties")
                matches = [item for item in options["insurance_options"] if item["credit_request_id"] == request]
                if len(matches) != 1:
                    raise ValueError("insurance duty scope changed")
                case.ok(
                    case.api.post(
                        f"/applications/{app}/conditions",
                        {
                            "condition": "flood_insurance_in_force",
                            "deadline_id": matches[0]["deadline_id"],
                            "note": "Synthetic building coverage recorded",
                        },
                        "u-officer",
                    ),
                    "record the building insurance condition",
                )
        elif stage == "after_cd" and missing_probe:
            app, request = ids["app"], ids["request"]
            with open_session(database) as runtime:
                scoped = snapshot(runtime, app, request, "examiner")
            flood = next(entry for entry in scoped["cases"] if entry["domain"] == "fzd")
            if "personal_property" in flood.get("case", {}).get("collateral", {}):
                raise ValueError("missing contents were inferred before the hold")
            gate = case.ok(case.api.get(f"/applications/{app}/closing", "u-officer"), "inspect missing contents hold")
            codes = {item["code"] for item in gate["blockers"]}
            if not {"DL-28_NOT_MET", "G05_INDETERMINATE_DETERMINATION"} <= codes:
                raise ValueError(f"missing contents did not hold the closing gate: {sorted(codes)}")
            events = case.ok(case.api.get(f"/applications/{app}/events", "u-officer"), "inspect loan events")["items"]
            if any(event["event_type"] == "EV-16" for event in events):
                raise ValueError("missing contents unexpectedly reached consummation")
            record(
                case,
                "credit_request",
                request,
                {"flood_contents_collateral": json.dumps({"pledged": False})},
                source="document",
            )
        elif stage == "before_closing":
            set_clock(case, close_day)

    try:
        hp01(Case(Api(str(api.client.base_url)), result), checkpoint=checkpoint, configure_persona=configure)
    except CheckFailed as error:
        raise ValueError(f"flood booking failed: {result.checks[-1].detail}") from error
    if not result.passed or not selected:
        raise ValueError("the designated flood booking did not pass")
    return selected["application"], selected["request"]


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    observed = []
    with tempfile.TemporaryDirectory(prefix="los-flood-") as folder:
        root = Path(folder)
        for close_day in ("2027-03-10", "2027-03-11"):
            database = root / f"{close_day}.sqlite3"
            _initialize(database, root / f"seed-{close_day}")
            _stage_synthetic_apor(database)
            with _http(database) as api:
                app, request = _book(api, close_day)
                _mark_fixture(database, request)

                def verify(db, application, credit_request, examiner, *, expected_close=close_day):
                    with open_session(db) as rt:
                        scoped = snapshot(rt, application, credit_request, "examiner")
                    entry = next(item for item in scoped["cases"] if item["domain"] == "fzd")
                    if scoped["input_digest"] != examiner["input_digest"] or entry["state"] != "ready":
                        raise ValueError("the native flood scope changed")
                    case = entry["case"]
                    if (case.get("transaction_date"), case.get("notice")) != (
                        expected_close,
                        {"borrower_date": "2027-03-01", "borrower_receipt_retained": True},
                    ) or case.get("sfha", {}).get("in_sfha") is not True:
                        raise ValueError("the recorded notice, transaction or building scope changed")
                    if "personal_property" in case.get("collateral", {}) or "loan_balance" in case:
                        raise ValueError("the fixture inferred contents or a closing-date principal balance")
                    _native_witness(
                        scoped, examiner, {"fzd": {"FZD-NOTICE": "unable_to_determine"}}, march_fixture=True
                    )

                rows, _ = _views(api, database, app, request, "flood-" + close_day, verify_native=verify)
                lead = (date.fromisoformat(close_day) - date(2027, 3, 1)).days
                observed.append(
                    {
                        "notice_days": lead,
                        "oi03b_lead_only": "shorter_period_review" if lead < 10 else "ten_day_target_reached",
                        "fzd": next(row["state"] for row in rows if row["domain"] == "fzd"),
                    }
                )
    return observed


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
