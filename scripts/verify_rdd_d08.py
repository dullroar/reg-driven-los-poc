# Run me when: you need to verify a recorded valuation revision and its joined limitations.
"""Replay a booked synthetic appraisal and its one-cent sourced revision.

Requires the same pinned reviewer environment as verify_rdd_portfolio.py. This
is a post-booking diagnostic, not evidence that a correction preceded closing.
The original completion links its report document. CEV 1.1 cannot
represent a revision chain, appraisal value, correction reason, materiality,
or reopened reliance review; the successor therefore stays withheld.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

ORIGINAL_HASH = "sha256:" + sha256(b"Synthetic original appraisal report").hexdigest()
SUCCESSOR_HASH = "sha256:" + sha256(b"Synthetic corrected appraisal report").hexdigest()

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from verify_rdd_join import _checked, _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_march import _book, _stage_synthetic_apor  # noqa: E402
from verify_rdd_portfolio import _mark_fixture, _views  # noqa: E402

from los.db.connection import connect  # noqa: E402


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    with tempfile.TemporaryDirectory(prefix="los-d08-") as folder:
        root = Path(folder)
        database = root / "book.sqlite3"
        _initialize(database, root / "seed")
        _stage_synthetic_apor(database)
        with _http(database) as api:
            original_document = {}

            def record_original(case, ids):
                doc = case.ok(
                    case.api.post(
                        "/documents",
                        {
                            "document_type": "appraisal_report",
                            "source": "Original appraisal",
                            "application_id": ids["app"],
                        },
                        "u-officer",
                    ),
                    "record original report",
                )["document_id"]
                rejected = case.api.post(
                    f"/valuations/{ids['valuation']}/complete",
                    {
                        "document_id": doc,
                        "facts": {
                            "valuation_kind": "appraisal",
                            "value": "356000.00",
                            "value_basis": "as_is",
                            "effective_date": "2027-03-01",
                            "report_date": "2027-03-01",
                            "credential": "state_licensed",
                            "independence_attestation": "true",
                            "no_target_value_certification": "true",
                        },
                    },
                    "u-appraiser",
                )
                if rejected.status != 422:
                    raise ValueError("completion accepted a report without a hash")
                case.ok(
                    case.api.post(
                        f"/entities/document/{doc}/facts",
                        {"values": {"hash": ORIGINAL_HASH}, "source": "staff_observed"},
                        "u-officer",
                    ),
                    "record original report hash",
                )
                original_document["id"] = doc
                return doc

            application, request, _ = _book(api, appraisal_document=record_original)
            _mark_fixture(database, request)

            def check(expected):
                def verify(db, app, req, examiner):
                    with open_session(db) as rt:
                        scoped = snapshot(rt, app, req, "examiner")
                    entry = next(item for item in scoped["cases"] if item["domain"] == "cev")
                    if entry["state"] != expected or scoped["input_digest"] != examiner["input_digest"]:
                        raise ValueError("CEV input or reviewed scope changed")
                    _native_witness(scoped, examiner, {}, march_fixture=True)

                rows, _ = _views(api, database, application, request, "d08-" + expected, verify_native=verify)
                return next(row["state"] for row in rows if row["domain"] == "cev")

            original_state = check("ready")
            conn = connect(database)
            try:
                versions = conn.execute(
                    "SELECT vv.* FROM valuation_version vv JOIN valuation v ON v.id=vv.valuation_id "
                    "JOIN collateral_link l ON l.collateral_id=v.collateral_id "
                    "WHERE l.credit_request_id=? AND vv.application_id=?",
                    (request, application),
                ).fetchall()
                if len(versions) != 1 or versions[0]["document_id"] != original_document["id"]:
                    raise ValueError("original valuation scope or document limitation changed")
                initial = dict(versions[0])
                if not json.loads(initial["document_versions_json"]):
                    raise ValueError("original report fact versions were not preserved")
                decision_facts = [
                    tuple(row)
                    for row in conn.execute(
                        "SELECT f.* FROM fact f JOIN credit_decision d ON d.id=f.entity_id "
                        "WHERE f.entity='credit_decision' AND d.application_id=? ORDER BY f.fact_id",
                        (application,),
                    )
                ]
                if not decision_facts:
                    raise ValueError("booked decision evidence is missing")
            finally:
                conn.close()
            facts = json.loads(initial["facts_json"])
            if (facts["value"], facts["effective_date"], facts["evaluator_party_id"]) != (
                "356000.00",
                "2027-03-01",
                "inst-party-appraiser",
            ):
                raise ValueError("original value or evaluator assignment changed")
            doc = _checked(
                api.post(
                    "/documents",
                    {"document_type": "appraisal_report", "source": "Appraiser report", "application_id": application},
                    "u-officer",
                )
            ).json()["document_id"]
            _checked(
                api.post(
                    f"/entities/document/{doc}/facts",
                    {"values": {"hash": SUCCESSOR_HASH}, "source": "staff_observed"},
                    "u-officer",
                )
            )
            facts = {
                k: str(v).lower() if isinstance(v, bool) else v
                for k, v in facts.items()
                if k not in ("completed_at", "evaluator_party_id")
            }
            facts.update(value="356000.01", report_date="2027-03-02", approaches_used='["sales_comparison"]')
            response = _checked(
                api.post(
                    f"/valuations/{initial['valuation_id']}/revisions",
                    {
                        "facts": facts,
                        "predecessor_event_id": initial["event_id"],
                        "document_id": doc,
                        "reason": "Corrected analysis",
                    },
                    "u-appraiser",
                )
            ).json()
            successor = response["event_ids"][0]
            conn = connect(database)
            try:
                version = conn.execute("SELECT * FROM valuation_version WHERE event_id=?", (successor,)).fetchone()
                if (
                    version["predecessor_event_id"],
                    version["document_id"],
                    version["materiality"],
                    version["author"],
                ) != (initial["event_id"], doc, "material", "u-appraiser") or json.loads(version["facts_json"])[
                    "value"
                ] != "356000.01":
                    raise ValueError("the sourced successor is not the assigned evaluator's material correction")
                if json.loads(version["facts_json"])["report_date"] != "2027-03-02":
                    raise ValueError("the successor report date was not preserved")
                if conn.execute("SELECT 1 FROM valuation_revision_review WHERE event_id=?", (successor,)).fetchone():
                    raise ValueError("the successor was reviewed before the review action")
            finally:
                conn.close()
            with open_session(database) as rt:
                if (
                    rt.store.get("document", original_document["id"], "hash").value,
                    rt.store.get("document", doc, "hash").value,
                ) != (ORIGINAL_HASH, SUCCESSOR_HASH):
                    raise ValueError("the two report hashes are not distinct")
                reliance = rt.store.get("valuation", initial["valuation_id"], "relied_on_for_decision")
                if reliance is None or reliance.value is not False:
                    raise ValueError("the material correction did not reopen reliance review")
            pending_state = check("not_run")
            _checked(api.post(f"/valuations/{initial['valuation_id']}/rely-on", {}, "u-uw1"))
            conn = connect(database)
            try:
                review = conn.execute(
                    "SELECT reviewer FROM valuation_revision_review WHERE event_id=?", (successor,)
                ).fetchone()
                if review is None or review["reviewer"] != "u-uw1":
                    raise ValueError("the successor review was not recorded")
                if (
                    dict(
                        conn.execute(
                            "SELECT * FROM valuation_version WHERE event_id=?", (initial["event_id"],)
                        ).fetchone()
                    )
                    != initial
                ):
                    raise ValueError("the original valuation version changed")
                after_decision = [
                    tuple(row)
                    for row in conn.execute(
                        "SELECT f.* FROM fact f JOIN credit_decision d ON d.id=f.entity_id "
                        "WHERE f.entity='credit_decision' AND d.application_id=? ORDER BY f.fact_id",
                        (application,),
                    )
                ]
                if after_decision != decision_facts:
                    raise ValueError("the booked decision was rewritten")
            finally:
                conn.close()
            reviewed_state = check("not_run")
            return {
                "original": original_state,
                "pending_successor": pending_state,
                "reviewed_successor": reviewed_state,
                "prior_document": "recorded_at_completion",
                "scope": "synthetic_post_booking_diagnostic",
            }


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
