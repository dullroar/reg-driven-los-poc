# Run me when: you need to verify the scoped flood source and active policy evidence.
"""Verify bounded synthetic flood availability, maximum and policy provenance.

The March maximum is the explicitly marked synthetic carry-forward of the
released 2026-12-10 NFIP row. A date-only principal fact does not bind an exact
funding event and is never sent as the closing balance. A generic determination
is not evidence that a standard form was used.
"""

from __future__ import annotations

import json
import os
import tempfile
from decimal import Decimal
from pathlib import Path

from verify_rdd_flood import _book
from verify_rdd_join import _checked, _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot
from verify_rdd_march import _stage_synthetic_apor
from verify_rdd_portfolio import _mark_fixture, _views


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    with tempfile.TemporaryDirectory(prefix="los-flood-source-") as folder:
        root = Path(folder)
        database = root / "farm.sqlite3"
        _initialize(database, root / "seed")
        _stage_synthetic_apor(database)
        with _http(database) as api:
            app, request = _book(api, "2027-03-11")
            _mark_fixture(database, request)

            def verify(db, application, credit_request, examiner, *, policy_present=True):
                with open_session(db) as rt:
                    scoped = snapshot(rt, application, credit_request, "examiner")
                entry = next(item for item in scoped["cases"] if item["domain"] == "fzd")
                case = entry.get("case", {})
                if entry["state"] != "ready" or scoped["input_digest"] != examiner["input_digest"]:
                    raise ValueError("the native flood scope changed")
                if case.get("sfha", {}).get("flood_insurance_available") is not True:
                    raise ValueError("the dated community fact was not projected")
                if case.get("determination", {}).get("completed") is not True:
                    raise ValueError("the scoped determination completion was not projected")
                insurance = case.get("insurance", {})
                if insurance.get("max_available_coverage") != Decimal("250000"):
                    raise ValueError("the synthetic released one-building maximum changed")
                if policy_present:
                    if (
                        insurance.get("type"),
                        insurance.get("in_force"),
                        insurance.get("coverage_amount"),
                        insurance.get("effective_date"),
                        insurance.get("expiration_date"),
                    ) != ("nfip", True, Decimal("250000"), "2027-03-01", "2028-03-01"):
                        raise ValueError("the fingerprinted active policy changed")
                elif "in_force" in insurance:
                    raise ValueError("a stale policy was treated as in force")
                if "loan_balance" in case or "standard_form_used" in case.get("determination", {}):
                    raise ValueError("a balance or standard form was inferred")
                _native_witness(scoped, examiner, {}, march_fixture=True)

            rows, _ = _views(api, database, app, request, "flood_source", verify_native=verify)
            _checked(
                api.post(
                    f"/entities/credit_request/{request}/facts",
                    {
                        "values": {"outstanding_principal_balance": "285000.00"},
                        "source": "staff_observed",
                        "as_of_date": "2027-03-11",
                    },
                    "u-officer",
                )
            )
            _views(api, database, app, request, "unlinked_same_day_balance", verify_native=verify)
            with open_session(database) as rt:
                policy = rt.conn.execute(
                    "SELECT p.id FROM insurance_policy p JOIN collateral_link l ON l.collateral_id=p.collateral_id "
                    "WHERE l.credit_request_id=? AND EXISTS (SELECT 1 FROM fact f WHERE f.entity='insurance_policy' "
                    "AND f.entity_id=p.id AND f.attribute='coverage_type' AND f.value='flood' "
                    "AND f.superseded_at IS NULL)",
                    (request,),
                ).fetchone()
                if policy is None:
                    raise ValueError("the synthetic flood policy is unavailable")
                policy_id = policy["id"]
            _checked(
                api.post(
                    f"/entities/insurance_policy/{policy_id}/facts",
                    {
                        "values": {"building_coverage": "249999.00"},
                        "source": "document",
                        "change_reason": "Synthetic corrected policy",
                    },
                    "u-officer",
                )
            )
            _views(
                api,
                database,
                app,
                request,
                "stale_policy",
                verify_native=lambda *args: verify(*args, policy_present=False),
            )
            return {
                "case": "synthetic_march_booking",
                "community": "recorded",
                "building_maximum": "250000",
                "policy": "fingerprint_verified",
                "unlinked_balance": "withheld",
                "stale_policy": "withheld",
                "fzd": next(item["state"] for item in rows if item["domain"] == "fzd"),
            }


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
