# Run me when: I need the normal predecision two-unit Iowa county HPML threshold witness.
"""Exercise selected FHFA county limits without claiming a booked loan or bypassing G-03."""

import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from cases import d  # noqa: E402
from flows import assign_originating_office, build_consumer_home, determinations, set_clock  # noqa: E402
from harness import Api, Case, CaseResult  # noqa: E402
from verify_rdd_join import _checked, _http, _initialize, open_session  # noqa: E402
from verify_rdd_march import _stage_synthetic_apor  # noqa: E402


def observe():
    result = []
    with tempfile.TemporaryDirectory(prefix="d10-iowa-threshold-") as folder:
        root = Path(folder)
        for label, amount, units, limit, expected in (
            ("at_limit", "1095250.00", 2, "1095250", "hpml"),
            ("cent_over", "1095250.01", 2, "1095250", "not_hpml"),
            ("one_unit_control", "1095250.00", 1, "855400", "not_hpml"),
        ):
            database = root / f"{label}.sqlite3"
            _initialize(database, root / f"{label}-seed")
            _stage_synthetic_apor(database)
            with _http(database) as api:
                case = Case(Api(str(api.client.base_url)), CaseResult("D10-IA", "Synthetic two-unit Iowa application"))
                set_clock(case, "2027-03-01")
                person = copy.deepcopy(d.LINDQVIST)
                person["request"]["requested_amount"] = amount
                person["purposes"][0]["amount"] = amount
                person["terms"]["amount"] = amount
                person["note_rate"] = "9.280"
                person["collateral"]["residential_units"] = str(units)
                person["appraisal"]["value"] = "1400000.00"
                person["insurable_value"] = "1300000.00"
                ids = build_consumer_home(case, person)
                app, request = ids["app"], ids["request"]
                assign_originating_office(case, app)
                _checked(
                    api.post(f"/applications/{app}/assignment", {"assigned_officer_user_id": "u-officer"}, "u-officer")
                )
                _checked(
                    api.post(f"/credit-requests/{request}/hpml-limit", {"collateral_id": ids["collateral"]}, "u-comp")
                )
                with open_session(database) as rt:
                    from los.params import release_evidence

                    bundle, status, _ = release_evidence(rt.conn, [])
                    selected = rt.store.get("credit_request", request, "hpml_limit_evidence")
                    value = selected.value if selected else {}
                    if (
                        status != "matched"
                        or not bundle
                        or value.get("bundle_id") != bundle
                        or value.get("county_fips") != "19169"
                        or value.get("units") != units
                        or value.get("amount") != limit
                        or value.get("rate_set_date") != "2027-03-01"
                        or value.get("source_sha256")
                        != "e51647a55f183588a8c6848daf6e25affb0b36f9d9695ebe9efad51573e5398c"
                    ):
                        raise ValueError("the selected dated county and unit source changed")
                if ids["pricing"].get("apr") != "9.280" or ids["pricing"].get("apor") != "7.280":
                    raise ValueError("the explicit March synthetic pricing inputs changed")
                findings = determinations(case, app)
                hpml = findings["AR-05"]
                if hpml["outcome"] != expected or findings["AR-12"]["outcome"] != "in_territory":
                    raise ValueError(f"unexpected scoped determination for {label}")
                detail = _checked(api.get(f"/determinations/{hpml['determination_id']}", "u-officer")).json()["details"]
                _checked(api.post(f"/valuations/{ids['valuation']}/rely-on", {}, "u-uw1"))
                gate = _checked(api.get(f"/applications/{app}/gates/G-03", "u-officer")).json()
                blockers = {item["code"] for item in gate["blockers"]}
                if expected == "hpml" and "G03_INTERIOR_INSPECTION" not in blockers:
                    raise ValueError("the missing appraisal interior inspection did not hold the decision gate")
                if not case.result.passed:
                    raise ValueError("a normal application setup check failed")
                result.append(
                    {
                        "case": label,
                        "county_fips": "19169",
                        "units": units,
                        "county_limit": limit,
                        "principal": amount,
                        "apr": "9.280",
                        "synthetic_march_apor": "7.280",
                        "ar05": hpml["outcome"],
                        "ar12": findings["AR-12"]["outcome"],
                        "g03_passed": gate["passed"],
                        "g03_blockers": sorted(blockers),
                        "interior_inspection_hold": "G03_INTERIOR_INSPECTION" in blockers,
                        "second_appraisal_status": detail.get("second_appraisal_status"),
                    }
                )
    return result


if __name__ == "__main__":
    print(json.dumps({"scope": "synthetic_march_unbooked_application", "cases": observe()}, sort_keys=True))
