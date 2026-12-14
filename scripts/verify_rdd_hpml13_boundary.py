# Run me when: you need to reproduce a county pricing boundary and its normal booking hold.
"""Scaffold a county pricing boundary after an actual blocked application.

This intentionally stages a synthetic loan, executed terms, and booked status
in a disposable database *after* recording the real G-03 hold. It does not
claim a loan closed, any gate passed, or that the current law applies in 2027.
The 2027 APOR and spread assumptions are the named March synthetic fixture.
"""

from __future__ import annotations

import copy
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from cases import hp01  # noqa: E402
from flows import purchase_disclosure_persona  # noqa: E402
from harness import Api, Case, CaseResult, CheckFailed  # noqa: E402
from verify_rdd_join import _checked, _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_march import _stage_synthetic_apor  # noqa: E402
from verify_rdd_portfolio import _mark_fixture, _views  # noqa: E402


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    results = []
    with tempfile.TemporaryDirectory(prefix="los-hpml13-scaffold-") as folder:
        root = Path(folder)
        for county, expected_limit, expected in (("08013", 885500, "applies"), ("08031", 862500, "does_not_apply")):
            database = root / f"{county}.sqlite3"
            _initialize(database, root / f"seed-{county}")
            _stage_synthetic_apor(database)
            with _http(database) as api:
                selected = {}
                result = CaseResult("HPML13-SCAFFOLD", "Synthetic high-balance Colorado application")

                def configure(persona, *, target=county):
                    p = copy.deepcopy(persona)
                    p["request"]["requested_amount"] = "875000.00"
                    p["purposes"][0]["amount"] = "875000.00"
                    p["note_rate"], p["terms"]["amount"], p["terms"]["rate"] = "9.280", "875000.00", "9.280"
                    p["collateral"].update(state="CO", county_fips=target)
                    p["property_address"] = {
                        "line1": "1 Synthetic Avenue",
                        "city": "Boulder",
                        "state": "CO",
                        "postal_code": "80301",
                    }
                    p["census_tract"] = target + "000100"
                    p["appraisal"]["value"], p["insurable_value"] = "1100000.00", "1000000.00"
                    p["hazard"]["building_coverage"] = "1000000.00"
                    persona.clear()
                    persona.update(purchase_disclosure_persona(p, sale_price="1100000.00"))

                def checkpoint(stage, case, ids, persona, *, captured=selected):
                    if stage != "after_build":
                        return
                    app, request = ids["app"], ids["request"]
                    captured.update(
                        application=app, request=request, collateral=ids["collateral"], terms=persona["terms"]
                    )
                    case.ok(
                        case.api.post(
                            f"/applications/{app}/assignment", {"assigned_officer_user_id": "u-officer"}, "u-officer"
                        ),
                        "assign reviewer",
                    )
                    case.ok(
                        case.api.post(
                            f"/credit-requests/{request}/hpml-limit", {"collateral_id": ids["collateral"]}, "u-comp"
                        ),
                        "select authenticated county row",
                    )
                    price = ids["pricing"]
                    if (price["apr"], price["apor"], price["rate_spread"]) != ("9.280", "7.280", "2.000"):
                        raise ValueError("the recorded pricing scope changed")

                try:
                    hp01(
                        Case(Api(str(api.client.base_url)), result), checkpoint=checkpoint, configure_persona=configure
                    )
                except CheckFailed:
                    if not selected or result.checks[-1].text != "gate G-03 (decision) passes":
                        raise
                else:
                    raise ValueError("the changed application unexpectedly passed its normal workflow")
                app, request = selected["application"], selected["request"]
                blockers = {
                    item["code"]
                    for item in _checked(api.get(f"/applications/{app}/gates/G-03", "u-officer")).json()["blockers"]
                }
                if "G03_AR12_NO_RECORD" not in blockers or (
                    county == "08013" and "G03_INTERIOR_INSPECTION" not in blockers
                ):
                    raise ValueError("the expected genuine preclosing hold changed")
                _checked(api.post("/clock", {"now": "2027-03-02T09:00:00-06:00"}, "u-admin"))
                with open_session(database) as rt:
                    stamp = rt.clock.now()
                    loan = "synthetic-scaffold-loan"
                    rt.conn.execute(
                        "INSERT INTO loan (id,credit_request_id,created_at,created_by) VALUES (?,?,?,?)",
                        (loan, request, stamp.isoformat(), "synthetic-scaffold"),
                    )
                    rt.store.set(
                        "loan",
                        loan,
                        "consummated_at",
                        stamp,
                        source="staff_observed",
                        collected_by="synthetic-scaffold",
                    )
                    t = selected["terms"]
                    rt.conn.execute(
                        "INSERT INTO term_set (credit_request_id,stage,amount,rate,maturity_date,first_payment_date,"
                        "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at) VALUES "
                        "(?,'executed',?,?,?,?,?,?,?,?,?)",
                        (
                            request,
                            t["amount"],
                            t["rate"],
                            t["maturity_date"],
                            t["first_payment_date"],
                            t["accrual_basis"],
                            t["payment_frequency"],
                            t["payment_amount"],
                            "synthetic-scaffold",
                            stamp.isoformat(),
                        ),
                    )
                    rt.store.set(
                        "application",
                        app,
                        "status",
                        "booked",
                        source="system_derived",
                        collected_by="synthetic-scaffold",
                        change_reason="Explicit synthetic review boundary scaffold",
                    )
                    rt.conn.commit()
                _mark_fixture(database, request)

                def verify(
                    db, application, credit_request, examiner, *, fips=county, limit=expected_limit, outcome=expected
                ):
                    with open_session(db) as rt:
                        scoped = snapshot(rt, application, credit_request, "examiner")
                    slot = next(item for item in scoped["cases"] if item["domain"] == "hpml")
                    if (
                        scoped["version"] != "1.3"
                        or slot["case"]["principal_obligation"] != 875000
                        or slot["case"]["applicable_conforming_limit"] != limit
                        or slot["supplement"] != {"property_state_fips": fips[:2], "property_county_fips": fips[2:]}
                    ):
                        raise ValueError("the scaffolded pricing scope changed")
                    if "address" in str(slot).lower():
                        raise ValueError("a property address escaped into HPML")
                    _native_witness(scoped, examiner, {"hpml": {"HPML-SPREAD": outcome}}, march_fixture=True)

                views, _ = _views(api, database, app, request, "synthetic_price_scaffold", verify_native=verify)
                results.append(
                    {
                        "county": county,
                        "limit": expected_limit,
                        "actual_application": "held_at_g03",
                        "g03_blockers": sorted(blockers),
                        "scaffolded_spread": expected,
                        "hpml": next(row["state"] for row in views if row["domain"] == "hpml"),
                    }
                )
    return results


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
