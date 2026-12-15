"""The owner supplement requires a scoped document and unchanged dated owner facts."""

import shutil
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from los.db.loader import load_seed
from los.errors import FactError
from los.operations import all_operations
from los.review.contract import _request, _wire
from los.review.snapshot import snapshot
from los.services.facts import create_row, record_facts
from los.services.ybs_owners import ATTRIBUTE
from los.workflow.events import record_event

APP = "s02-app"
REQUEST = "s02-cr-operating"
SUBJECT = "s02-p-llc"
OWNER = "s02-p-owner"
RELATION = "s02-rel-1"
DAY = datetime(2027, 3, 4, 9, tzinfo=ZoneInfo("America/Chicago"))


@pytest.fixture
def entity_rt(seeded_rt, tmp_path):
    all_operations()
    seed = tmp_path / "owners"
    folder = Path(__file__).resolve().parents[2] / "data/seed/s02-ag-operating-llc"
    shutil.copytree(folder, seed / folder.name)
    load_seed(seeded_rt.conn, seeded_rt.catalog, seeded_rt.store, seed)
    return seeded_rt


def _observation(rt):
    rt.clock.set(DAY)
    record_facts(rt, "party", OWNER, {"produces_agricultural_products": "Y"}, by="u-officer", source="document")
    doc = create_row(rt, "document", by="u-officer")
    record_facts(
        rt,
        "document",
        doc,
        {
            "document_type": "other",
            "source": "Synthetic owners",
            "received_or_generated_at": DAY,
            "effective_date": DAY.date(),
            "hash": "a" * 64,
        },
        by="u-officer",
        source="document",
    )
    record_event(rt, APP, "application_document_recorded", by="u-officer", payload={"document_id": doc})
    return doc, {
        "subject_id": SUBJECT,
        "owner_ids": [OWNER],
        "observed_at": DAY.isoformat(),
        "complete": True,
        "ambiguous_control": False,
        "overlap": False,
        "mixed_structure": False,
    }


def _save(rt, doc, statement, author="u-uw1"):
    return record_facts(
        rt,
        "credit_request",
        REQUEST,
        {ATTRIBUTE: statement},
        by=author,
        source="document",
        as_of_date=DAY.date(),
        supporting_document_id=doc,
    )[0]


def _capture(rt):
    request = snapshot(rt, APP, REQUEST, "examiner")
    lock, documents, _ = _wire()
    _request(
        request,
        lock,
        documents["contracts/request-1.1.schema.json"],
        documents["contracts/ybs-evidence-1.1.schema.json"],
        documents["contracts/native/ybs.json"],
    )
    return next(entry for entry in request["cases"] if entry["domain"] == "ybs")


def test_inventory_cannot_be_reused_for_a_new_ownership_version(entity_rt):
    rt = entity_rt
    doc, statement = _observation(rt)
    actual = _save(rt, doc, statement)
    assert (
        actual.value["source_versions"][f"party_relationship:{RELATION}:ownership_pct"]
        == rt.store.get("party_relationship", RELATION, "ownership_pct").fact_id
    )
    assert _capture(rt)["state"] == "not_run"

    later = DAY + timedelta(hours=1)
    rt.clock.set(later)
    loan = create_row(rt, "loan", by="u-officer", parents={"credit_request_id": REQUEST})
    rt.store.set("loan", loan, "consummated_at", later, collected_by="u-officer", source="staff_observed")
    record_event(rt, APP, "EV-16", occurred_at=later, by="u-officer")
    ready = _capture(rt)
    assert ready["case"]["loan_origination_date"] == DAY.date().isoformat()
    assert ready["supplement"]["entities"][0]["owners"][0]["beneficial_ownership"] == 100
    rt.clock.set(later + timedelta(minutes=1))
    record_facts(
        rt,
        "party_relationship",
        RELATION,
        {"ownership_pct": "0.99"},
        by="u-officer",
        source="document",
        change_reason="Synthetic owner change",
    )
    assert _capture(rt)["state"] == "not_run"


def test_attestation_rejects_duplicate_wrong_owner_missing_share_and_unauthorized_user(entity_rt):
    doc, statement = _observation(entity_rt)
    for owners in ([OWNER, OWNER], ["other-owner"]):
        with pytest.raises(FactError):
            _save(entity_rt, doc, {**statement, "owner_ids": owners})
    with pytest.raises(FactError, match="not authorized"):
        _save(entity_rt, doc, statement, author="u-officer")
    record_facts(
        entity_rt,
        "party_relationship",
        RELATION,
        {"voting_pct": "0.99"},
        by="u-officer",
        source="document",
        change_reason="Synthetic percentage gap",
    )
    with pytest.raises(FactError, match="exactly all"):
        _save(entity_rt, doc, statement)
    assert _save(entity_rt, doc, {**statement, "complete": False}).value["complete"] is False
