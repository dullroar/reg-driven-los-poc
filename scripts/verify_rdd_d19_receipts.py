# Run me when: checking recorded Loan Estimate and Closing Disclosure receipt provenance.
"""Replay the normal booked synthetic case and its separate actual receipt events.

The native rules remain conditional on their disclosed scope. Multiple disclosure
versions are held: this witness does not infer corrected-disclosure lineage.
"""

import json
import os
import tempfile
from pathlib import Path

from verify_rdd_join import _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot
from verify_rdd_march import _book, _stage_synthetic_apor
from verify_rdd_portfolio import _mark_fixture, _views


def observe():
    pin = _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    with tempfile.TemporaryDirectory(prefix="los-d19-receipts-") as folder:
        root = Path(folder)
        database = root / "book.sqlite3"
        _initialize(database, root / "seed")
        _stage_synthetic_apor(database)
        with _http(database) as api:
            application, request, _ = _book(api)
            _mark_fixture(database, request)

            def verify(db, app, req, examiner):
                with open_session(db) as rt:
                    scoped = snapshot(rt, app, req, "examiner")
                entry = next(item for item in scoped["cases"] if item["domain"] == "trid")
                if entry["state"] != "ready" or scoped["input_digest"] != examiner["input_digest"]:
                    raise ValueError("TRID scope changed")
                for section in ("loan_estimate", "closing_disclosure"):
                    value = entry["case"][section]
                    if (
                        value.get("receipt_date") != "2027-03-01"
                        or value.get("receipt_evidence_documented") is not True
                    ):
                        raise ValueError(f"{section} lacks its actual recorded receipt")
                proofs = {e["field"]: e for e in scoped["evidence"] if e["domain"] == "trid"}
                le = proofs["/loan_estimate/receipt_date"]
                cd = proofs["/closing_disclosure/receipt_date"]
                if le["source_ref"] == cd["source_ref"] or le["request_ref"] != cd["request_ref"]:
                    raise ValueError("distinct receipt events lost their common request scope")
                _native_witness(scoped, examiner, {"trid": {"TRID-CD-3DAY": "satisfied"}}, march_fixture=True)

            _views(api, database, application, request, "d19-actual-receipts", verify_native=verify)
    if _reviewer_identity() != pin:
        raise ValueError("the reviewer changed")
    return {
        "loan_estimate_receipt": "recorded",
        "closing_disclosure_receipt": "recorded",
        "receipt_sources": "distinct",
        "cd_wait": "satisfied",
        "scope": "synthetic_booked",
    }


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
