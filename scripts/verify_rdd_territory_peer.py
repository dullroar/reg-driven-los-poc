# Run me when: you need to verify the documented peer notice in a synthetic territory case.
"""Book a synthetic partly outside farm after an explicit peer search and N-11.

The March charter is an explicitly modeled, unchanged copy of the sealed local
charter, not a current legal roster. The peer, search, and policy are recorded
synthetic evidence. FCA's published 12 CFR 614.4070(b) distinguishes notice
from concurrence: https://www.law.cornell.edu/cfr/text/12/614.4070
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from cases import hp02  # noqa: E402
from flows import add_party, child, determinations, set_clock  # noqa: E402
from harness import Api, Case, CaseResult  # noqa: E402
from verify_rdd_join import _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_portfolio import _mark_fixture, _views  # noqa: E402


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    with tempfile.TemporaryDirectory(prefix="los-territory-peer-") as folder:
        root = Path(folder)
        database = root / "farm.sqlite3"
        _initialize(database, root / "seed")
        with _http(database) as api:
            selected = {}
            result = CaseResult("D05", "Synthetic partly outside farm")

            def checkpoint(case, ids, persona):
                app, request = ids["app"], ids["request"]
                selected.update(application=app, request=request)
                case.ok(
                    case.api.post(
                        f"/applications/{app}/assignment", {"assigned_officer_user_id": "u-officer"}, "u-officer"
                    ),
                    "assign reviewer",
                )
                for county, state in (("19151", "IA"), ("17031", "IL")):
                    child(
                        case,
                        "party",
                        ids["primary"],
                        "address",
                        {
                            **persona["entity"]["address"],
                            "address_type": "operations",
                            "county_fips": county,
                            "state": state,
                        },
                        source="applicant_stated",
                    )
                peer = add_party(
                    case,
                    app,
                    {
                        "party_kind": "legal_entity",
                        "entity_type": "corporation",
                        "legal_name": "Synthetic Peer Farm Credit",
                        "tax_id": "11-1111111",
                        "tax_id_type": "ein",
                        "formation_jurisdiction": "us_state",
                    },
                    "territory_notice_institution",
                    liability="none",
                    signs_note=False,
                )
                determination = determinations(case, app)["AR-12"]
                if determination["outcome"] != "notice_required":
                    raise ValueError("the synthetic territory scope changed")
                doc = case.ok(
                    case.api.post(
                        "/documents",
                        {"application_id": app, "document_type": "other", "source": "Synthetic peer search and policy"},
                        "u-officer",
                    ),
                    "record peer search source",
                )["document_id"]
                case.ok(
                    case.api.post(
                        f"/entities/document/{doc}/facts",
                        {
                            "values": {
                                "hash": "sha256:" + hashlib.sha256(b"Synthetic peer search and policy").hexdigest(),
                                "effective_date": "2027-01-01",
                            },
                            "source": "document",
                        },
                        "u-officer",
                    ),
                    "record source metadata",
                )
                set_clock(case, "2027-03-01T09:01:00-06:00")
                review = {
                    "application_id": app,
                    "credit_request_id": request,
                    "borrower_party_id": ids["primary"],
                    "credit_form": "closed_end",
                    "product_id": "operating_line",
                    "counties": ["17031", "19151"],
                    "institution_ids": [peer],
                    "institutions_complete": True,
                    "reviewed_by": "u-comp",
                    "reviewed_at": "2027-03-01T09:01:00-06:00",
                    "similar_credit_search": {
                        "complete": True,
                        "basis": "Synthetic search of borrower class and credit purpose",
                        "lender_policy_reference": "Synthetic lender policy",
                        "lender_policy_date": "2027-01-01",
                        "peers": {
                            peer: {
                                "similar_credit": True,
                                "source_reference": "Synthetic peer source",
                                "policy_reference": "Synthetic peer policy",
                                "policy_date": "2027-01-01",
                            }
                        },
                    },
                }
                case.ok(
                    case.api.post(
                        f"/entities/application/{app}/facts",
                        {
                            "values": {"territory_review": json.dumps(review)},
                            "source": "document",
                            "supporting_document_id": doc,
                        },
                        "u-comp",
                    ),
                    "record compliance roster review",
                )
                gate = case.ok(case.api.get(f"/applications/{app}/closing", "u-officer"), "read gate before notice")
                if "G05_TERRITORY_REVIEW" not in {item["code"] for item in gate["blockers"]}:
                    raise ValueError("silence unexpectedly cleared the territory hold")
                set_clock(case, "2027-03-01T09:02:00-06:00")
                body = {"recipient_party_id": peer, "method": "us_mail"}
                if case.api.post(f"/applications/{app}/notices/N-11/send", body, "u-uw1").status != 403:
                    raise ValueError("an unauthorized underwriter sent the peer notice")
                case.ok(case.api.post(f"/applications/{app}/notices/N-11/send", body, "u-officer"), "send N-11")
                case.ok(
                    case.api.post(
                        f"/applications/{app}/conditions",
                        {"condition": "territory_requirement_met", "note": "Synthetic documented notice"},
                        "u-officer",
                    ),
                    "record territory condition",
                )
                set_clock(case, "2027-03-01T09:03:00-06:00")

            hp02(Case(Api(str(api.client.base_url)), result), checkpoint=checkpoint)
            if not result.passed or not selected:
                raise ValueError("the synthetic farm booking failed")
            app, request = selected["application"], selected["request"]
            _mark_fixture(database, request)

            def verify(db, application, credit_request, examiner):
                with open_session(db) as rt:
                    scoped = snapshot(rt, application, credit_request, "examiner")
                entry = next(item for item in scoped["cases"] if item["domain"] == "terr")
                case = entry.get("case", {})
                peers = case.get("similar_credit_institutions", [])
                if (
                    entry["state"] != "ready"
                    or scoped["input_digest"] != examiner["input_digest"]
                    or case.get("operations_location") != "partly_outside"
                    or case.get("headquarters_location") != "within"
                    or len(peers) != 1
                    or peers[0].get("notice_given") is not True
                    or peers[0].get("notice_date") != "2027-03-01"
                    or "concurrence_given" in peers[0]
                ):
                    raise ValueError("the scoped notice or recorded roster changed")
                _native_witness(scoped, examiner, {"terr": {"TERR-PARTIAL-NOTICE": "satisfied"}}, march_fixture=True)

            views, _ = _views(api, database, app, request, "territory_peer", verify_native=verify)
            return {
                "scope": "synthetic_march_modeled_charter",
                "peer_notice": "recorded_before_closing",
                "silence_before_notice": "held",
                "unauthorized_sender": "rejected",
                "terr": next(row["state"] for row in views if row["domain"] == "terr"),
            }


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
