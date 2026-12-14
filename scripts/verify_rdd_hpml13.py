# Run me when: you need to replay a booked county-limit case on the optional 1.3 exchange.
"""Replay a selected FHFA county row through the optional installed 1.3 release.

The local March APOR is an explicitly synthetic carry-forward. This fixture's
loan is not HPML; the county evidence is not a claim about a jumbo threshold.
No street address or unselected geographic facts leave LOS.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from verify_rdd_join import _checked, _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot
from verify_rdd_march import _book, _stage_synthetic_apor
from verify_rdd_portfolio import _mark_fixture, _views


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    results = []
    with tempfile.TemporaryDirectory(prefix="los-hpml13-") as folder:
        root = Path(folder)
        for name in ("selected", "missing"):
            database = root / f"{name}.sqlite3"
            _initialize(database, root / f"seed-{name}")
            _stage_synthetic_apor(database)
            with _http(database) as api:
                selected = {}

                def select(case, ids, _persona, *, capture=selected):
                    capture["collateral"] = ids["collateral"]
                    path = f"/credit-requests/{ids['request']}/hpml-limit"
                    case.ok(
                        case.api.post(path, {"collateral_id": ids["collateral"]}, "u-comp"),
                        "select the authenticated county row",
                    )

                app, request, _ = _book(api, before_cd=select if name == "selected" else None)
                _mark_fixture(database, request)

                def verify(db, application, credit_request, examiner, *, present=name == "selected"):
                    with open_session(db) as rt:
                        scoped = snapshot(rt, application, credit_request, "examiner")
                    slot = next(item for item in scoped["cases"] if item["domain"] == "hpml")
                    if scoped["input_digest"] != examiner["input_digest"] or slot["state"] != "ready":
                        raise ValueError("the HPML scope changed")
                    if present:
                        if (
                            scoped["version"] != "1.3"
                            or slot.get("supplement") != {"property_state_fips": "19", "property_county_fips": "169"}
                            or slot["case"].get("applicable_conforming_limit") != 855400
                        ):
                            raise ValueError("the selected FHFA county observation changed")
                        fields = {
                            "/units",
                            "/applicable_conforming_limit",
                            "/supplement/property_state_fips",
                            "/supplement/property_county_fips",
                        }
                        receipts = [
                            item for item in scoped["evidence"] if item["domain"] == "hpml" and item["field"] in fields
                        ]
                        common = (
                            "subject_ref",
                            "request_ref",
                            "source_ref",
                            "source_version",
                            "effective_at",
                            "recorded_at",
                        )
                        if len(receipts) != 4 or len({tuple(item[key] for key in common) for item in receipts}) != 1:
                            raise ValueError("the county evidence did not share one scope")
                    elif (
                        scoped["version"] == "1.3"
                        or "supplement" in slot
                        or "applicable_conforming_limit" in slot["case"]
                    ):
                        raise ValueError("missing or stale county evidence was projected")
                    if "address" in str(slot).lower():
                        raise ValueError("a property address escaped into HPML")
                    _native_witness(scoped, examiner, {"hpml": {"HPML-SPREAD": "does_not_apply"}}, march_fixture=True)

                views, _ = _views(api, database, app, request, name, verify_native=verify)
                if name == "selected":
                    _checked(
                        api.post(
                            f"/entities/collateral/{selected['collateral']}/facts",
                            {
                                "values": {"county_fips": "19151"},
                                "source": "staff_observed",
                                "change_reason": "Synthetic county correction",
                            },
                            "u-officer",
                        )
                    )
                    _views(
                        api,
                        database,
                        app,
                        request,
                        "stale_county",
                        verify_native=lambda *args: verify(*args, present=False),
                    )
                results.append(
                    {
                        "scenario": name,
                        "hpml": next(x["state"] for x in views if x["domain"] == "hpml"),
                        "county_binding": "ready" if name == "selected" else "withheld",
                    }
                )
    return results


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
