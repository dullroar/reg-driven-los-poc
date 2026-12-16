# Run me when: you need to verify the documented peer notice in a synthetic territory case.
"""Book a synthetic partly outside farm after an explicit peer search and N-11.

The March charter is an explicitly modeled, unchanged copy of the sealed local
charter, not a current legal roster. The peer, search, and policy are recorded
synthetic evidence. FCA's published 12 CFR 614.4070(b) distinguishes notice
from concurrence: https://www.law.cornell.edu/cfr/text/12/614.4070
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from cases import hp02  # noqa: E402
from flows import add_party, child, determinations, set_clock  # noqa: E402
from harness import Api, Case, CaseResult  # noqa: E402
from verify_rdd_join import _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_portfolio import _mark_fixture, _views  # noqa: E402


def observe(*, peer_count=1):
    if peer_count not in (1, 2):
        raise ValueError("the witness supports one or two peers")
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

                def add_peer(index):
                    return add_party(
                        case,
                        app,
                        {
                            "party_kind": "legal_entity",
                            "entity_type": "corporation",
                            "legal_name": "Synthetic Peer Farm Credit" if index == 0 else "Synthetic Second Peer",
                            "tax_id": "11-1111111" if index == 0 else "22-2222222",
                            "tax_id_type": "ein",
                            "formation_jurisdiction": "us_state",
                        },
                        "territory_notice_institution",
                        liability="none",
                        signs_note=False,
                    )

                peers = [add_peer(0)]
                determination = determinations(case, app)["AR-12"]
                if determination["outcome"] != "notice_required":
                    raise ValueError("the synthetic territory scope changed")
                if peer_count == 2:
                    body = {"recipient_party_id": peers[0], "method": "us_mail"}
                    if case.api.post(f"/applications/{app}/notices/N-11/send", body, "u-uw1").status != 403:
                        raise ValueError("an unauthorized underwriter sent the peer notice")
                    case.ok(
                        case.api.post(f"/applications/{app}/notices/N-11/send", body, "u-officer"), "send first N-11"
                    )
                    peers.append(add_peer(1))
                selected["peers"] = peers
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
                    "institution_ids": peers,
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
                            for peer in peers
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
                if peer_count == 1:
                    body = {"recipient_party_id": peers[0], "method": "us_mail"}
                    if case.api.post(f"/applications/{app}/notices/N-11/send", body, "u-uw1").status != 403:
                        raise ValueError("an unauthorized underwriter sent the peer notice")
                    case.ok(case.api.post(f"/applications/{app}/notices/N-11/send", body, "u-officer"), "send N-11")
                else:
                    with open_session(database) as rt:
                        sends = rt.conn.execute(
                            "SELECT recipient_party_id FROM communication "
                            "WHERE application_id=? AND template_id='N-11'",
                            (app,),
                        ).fetchall()
                        if [row[0] for row in sends] != [peers[0]]:
                            raise ValueError("the first peer is not the only recorded send")
                        from los.workflow.gates.g05_g07 import _territory_notices_proved

                        cutoff = rt.clock.now() + timedelta(microseconds=1)
                        if not _territory_notices_proved(rt, app, request, peers[:1], cutoff, rt.clock.today()):
                            raise ValueError("the first peer notice did not match the selected scope")
                        if _territory_notices_proved(rt, app, request, peers, cutoff, rt.clock.today()):
                            raise ValueError("the second peer notice was inferred from the first")
                    sent = case.ok(
                        case.api.post(
                            f"/applications/{app}/notices/N-11/send",
                            {"recipient_party_id": peers[1], "method": "us_mail"},
                            "u-officer",
                        ),
                        "send N-11 to the completed roster",
                    )
                    if len(sent.get("communication_ids", [])) != 2:
                        raise ValueError("the completed roster did not receive two communications")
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
                from los.review.snapshot import _ref

                expected_refs = {
                    _ref(os.environ["RDD_REVIEW_REF_KEY"].encode(), "terr-peer", peer) for peer in selected["peers"]
                }
                if (
                    entry["state"] != "ready"
                    or scoped["input_digest"] != examiner["input_digest"]
                    or case.get("operations_location") != "partly_outside"
                    or case.get("headquarters_location") != "within"
                    or len(peers) != peer_count
                    or {peer.get("id") for peer in peers} != expected_refs
                    or any(
                        not isinstance(peer.get("id"), str)
                        or not peer["id"].startswith("ref-")
                        or peer.get("notice_given") is not True
                        or peer.get("notice_date") != "2027-03-01"
                        or "concurrence_given" in peer
                        for peer in peers
                    )
                ):
                    raise ValueError("the scoped notice or recorded roster changed")
                _native_witness(scoped, examiner, {"terr": {"TERR-PARTIAL-NOTICE": "satisfied"}}, march_fixture=True)

            views, _ = _views(api, database, app, request, "territory_peer", verify_native=verify)
            output = {
                "scope": "synthetic_march_modeled_charter",
                "peer_notice": "recorded_before_closing",
                "silence_before_notice": "held",
                "unauthorized_sender": "rejected",
                "terr": next(row["state"] for row in views if row["domain"] == "terr"),
            }
            if peer_count == 2:
                output["partial_roster"] = "held_until_both_sent"
            return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--two-peers", action="store_true", help="Exercise the two-peer partial-notice hold.")
    args = parser.parse_args()
    print(json.dumps(observe(peer_count=2 if args.two_peers else 1), sort_keys=True))
