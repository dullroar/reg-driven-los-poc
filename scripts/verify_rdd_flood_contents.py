# Run me when: you need to verify separate building and pledged-contents evidence.
"""Replay explicitly pledged synthetic contents with changed and missing schedules.

The amounts describe recorded allocations, not an insurance sufficiency or
private-policy acceptance decision. A missing schedule remains unknown.
"""

from __future__ import annotations

import json
import os
import tempfile
from decimal import Decimal
from pathlib import Path

from verify_rdd_flood import _book
from verify_rdd_join import _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot
from verify_rdd_march import _stage_synthetic_apor
from verify_rdd_portfolio import _mark_fixture, _views


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    observed = []
    with tempfile.TemporaryDirectory(prefix="los-flood-contents-") as folder:
        root = Path(folder)
        for label, amount in (("original", "50000.00"), ("changed", "60000.00"), ("missing", None)):
            database = root / f"{label}.sqlite3"
            _initialize(database, root / f"seed-{label}")
            _stage_synthetic_apor(database)
            with _http(database) as api:
                app, request = _book(
                    api, "2027-03-11", contents_amount=amount, missing_probe=label == "missing", database=database
                )
                _mark_fixture(database, request)

                def verify(db, application, credit_request, examiner, *, expected=amount):
                    with open_session(db) as rt:
                        scoped = snapshot(rt, application, credit_request, "examiner")
                    entry = next(item for item in scoped["cases"] if item["domain"] == "fzd")
                    if scoped["input_digest"] != examiner["input_digest"] or entry["state"] != "ready":
                        raise ValueError("the native flood scope changed")
                    case = entry["case"]
                    collateral, insurance = case.get("collateral", {}), case.get("insurance", {})
                    if expected is None:
                        if "personal_property" in collateral or "personal_property_coverage_amount" in insurance:
                            raise ValueError("missing contents were inferred")
                    elif (
                        collateral.get("personal_property") is not True
                        or insurance.get("coverage_amount") != Decimal("250000.00")
                        or insurance.get("personal_property_coverage_amount") != Decimal(expected)
                        or insurance.get("personal_property_max_available_coverage") != Decimal("80000.00")
                    ):
                        raise ValueError("the separate contents allocation changed")
                    _native_witness(scoped, examiner, {}, march_fixture=True)

                rows, _ = _views(api, database, app, request, "contents-" + label, verify_native=verify)
                observed.append(
                    {
                        "case": label,
                        "contents_coverage": amount,
                        "fzd": next(row["state"] for row in rows if row["domain"] == "fzd"),
                    }
                )
    return observed


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
