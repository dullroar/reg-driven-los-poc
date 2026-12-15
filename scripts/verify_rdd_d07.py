"""Run me when: I verify the booked direct-owner evidence against the paired YBS reader."""

import json
import os
import sys
import tempfile
from functools import partial
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from cases import book_agricultural_offer, d, record_activity_for_offer, record_ybs_scope  # noqa: E402
from flows import assign_originating_office, build_business, record, set_clock  # noqa: E402
from harness import OFFICER, UW1, Api, Case, CaseResult  # noqa: E402
from verify_rdd_join import _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_portfolio import _views  # noqa: E402


def _book(api, ambiguity):
    fixture = Case(Api(str(api.client.base_url)), CaseResult("D07", "Booked documented direct-owner LLC"))
    persona = {
        **d.HARTWIG,
        "owners": [dict(owner, voting_pct=owner["ownership_pct"]) for owner in d.HARTWIG["owners"]],
        "expected_closing_date": "2027-03-04",
    }
    set_clock(fixture, "2027-03-01")
    ids = build_business(fixture, persona)
    app, request = ids["app"], ids["request"]
    fixture.ok(
        fixture.api.post(f"/applications/{app}/assignment", {"assigned_officer_user_id": OFFICER}, OFFICER),
        "assign the review officer",
    )
    assign_originating_office(fixture, app)
    record_activity_for_offer(fixture, request, "Synthetic family operating plan with direct owners")
    record_ybs_scope(fixture, request, "producer", "production_intermediate_term", "included", "Synthetic loan scope")
    for owner in ids["owners"]:
        record(fixture, "party", owner, {"produces_agricultural_products": "Y"}, source="document")
    set_clock(fixture, "2027-03-04T09:00:00-06:00")
    if ambiguity is not None:
        doc = fixture.ok(
            fixture.api.post(
                "/documents",
                {"application_id": app, "document_type": "other", "source": "Synthetic direct-owner inventory"},
                OFFICER,
            ),
            "record the synthetic source document",
        )["document_id"]
        statement = (
            "Fictional ownership review. Owner one holds 60 percent and owner two holds 40 percent. "
            f"Voting matches ownership. Evidence identifies unresolved voting control: {ambiguity}."
        )
        record(
            fixture,
            "document",
            doc,
            {"effective_date": "2027-03-04", "hash": sha256(statement.encode()).hexdigest()},
            source="document",
        )
        observed_at = fixture.ok(fixture.api.get("/about", UW1), "read the inventory act time")["now"]
        inventory = {
            "subject_id": ids["primary"],
            "owner_ids": ids["owners"],
            "observed_at": observed_at,
            "complete": True,
            "ambiguous_control": ambiguity,
            "overlap": False,
            "mixed_structure": False,
        }
        fixture.ok(
            fixture.api.post(
                f"/entities/credit_request/{request}/facts",
                {
                    "values": {"ybs_owner_inventory_evidence": json.dumps(inventory)},
                    "source": "document",
                    "as_of_date": "2027-03-04",
                    "supporting_document_id": doc,
                },
                UW1,
            ),
            "record the signed synthetic direct-owner inventory",
        )
    set_clock(fixture, "2027-03-04T10:00:00-06:00")
    book_agricultural_offer(fixture, ids, persona)
    if not fixture.result.passed:
        raise ValueError(next(check for check in fixture.result.checks if not check.passed).text)
    return app, request


def _verify(database, application, request, examiner, *, ambiguity):
    with open_session(database) as runtime:
        captured = snapshot(runtime, application, request, "examiner")
    if captured["input_digest"] != examiner["input_digest"]:
        raise ValueError("YBS owner proof used a different scope")
    entry = next(item for item in captured["cases"] if item["domain"] == "ybs")
    if ambiguity is None:
        if entry["state"] != "not_run" or "supplement" in entry:
            raise ValueError("undocumented owner facts reached YBS attribution")
        _native_witness(captured, examiner, {})
        return
    if entry["state"] != "ready":
        raise ValueError("recorded inventory did not reach YBS attribution")
    entity = entry["supplement"]["entities"][0]
    if (
        entity["ambiguous_control"] is not ambiguity
        or sorted(owner["beneficial_ownership"] for owner in entity["owners"]) != [40, 60]
        or sorted(owner["votes"] for owner in entity["owners"]) != [40, 60]
        or not all(owner["active_producer"] for owner in entity["owners"])
        or any("age" in subject or "date_of_birth" in subject for subject in entry["case"]["subjects"])
    ):
        raise ValueError("the owner evidence lost its percentages, scope, or privacy")
    rule, outcome = (
        ("YBS-ENTITY-BEGINNING-CONFLICT", "review_required")
        if ambiguity
        else ("YBS-ENTITY-BEGINNING-ATTRIBUTION", "unable_to_determine")
    )
    _native_witness(captured, examiner, {"ybs": {rule: outcome}})


def main():
    identity = _reviewer_identity()
    os.environ.setdefault("RDD_REVIEW_REF_KEY", "synthetic-d07-local-reference-key-only")
    with tempfile.TemporaryDirectory(prefix="d07-offline-") as folder:
        root = Path(folder)
        for name, ambiguity in (("complete", False), ("review", True), ("missing", None)):
            database = root / f"{name}.sqlite3"
            _initialize(database, root / f"{name}-seed")
            with _http(database) as api:
                app, request = _book(api, ambiguity)
                rows, _ = _views(api, database, app, request, name, verify_native=partial(_verify, ambiguity=ambiguity))
                print(name, next(row["state"] for row in rows if row["domain"] == "ybs"), flush=True)
    if _reviewer_identity() != identity:
        raise ValueError("reviewer inputs changed")


if __name__ == "__main__":
    main()
