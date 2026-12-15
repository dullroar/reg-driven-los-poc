"""Observed flood order proof is separate from completion and legal applicability."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest

from tests.api.conftest import NOW
from tests.api.test_a14_flood_completion import APP, URL, USER, body, child, form, post, rows


@pytest.mark.operation("flood.record_order_evidence", "flood.order_evidence")
def test_observed_order_is_scoped_idempotent_and_stale_safe(api):
    later = NOW + timedelta(minutes=5)
    assert api.post("/clock", {"now": later.isoformat()}, "u-admin").status_code == 200
    first = child(api, "structure", physical_building_id="ORDER-BUILDING-A", residential_units=1)
    second = child(api, "structure", physical_building_id="ORDER-BUILDING-B", residential_units=1)
    form_a, doc_a = form(api, first, "form-A")
    form_b, doc_b = form(api, second, "form-B")
    for form_id in (form_a, form_b):
        post(
            api,
            f"/entities/flood_determination/{form_id}/facts",
            {"values": {"determination_date": "2027-03-01"}, "source": "document"},
        )
    post(api, f"{APP}/determinations/run", {})
    options = api.get(f"{APP}/flood-determination-completion-options", USER).json()["items"]
    a = next(item for item in options if item["physical_building_id"] == "ORDER-BUILDING-A")
    b = next(item for item in options if item["physical_building_id"] == "ORDER-BUILDING-B")
    complete_a = post(api, URL, body(a["deadline_id"], form_a, doc_a))["event_id"]
    complete_b = post(api, URL, body(b["deadline_id"], form_b, doc_b))["event_id"]
    order_doc = post(
        api, "/documents", {"document_type": "other", "source": "Synthetic order record", "application_id": "s01-app-1"}
    )["document_id"]
    evidence = {
        "deadline_id": a["deadline_id"],
        "completion_event_id": complete_a,
        "order_document_id": order_doc,
        "order_reference": "ORDER-A",
        "ordered_at": (NOW + timedelta(minutes=1)).isoformat(),
        "determined_at": (NOW + timedelta(minutes=2)).isoformat(),
    }
    endpoint = f"{APP}/flood-order-evidence"
    generic = post(api, f"{APP}/conditions", {"condition": "flood_determination_completed", "note": "Legacy note"})
    assert api.post(endpoint, {**evidence, "completion_event_id": generic["event_id"]}, USER).status_code != 200
    assert api.post(endpoint, evidence, "u-csr").status_code == 403
    assert api.post(endpoint, {**evidence, "completion_event_id": complete_b}, USER).status_code != 200
    assert api.post(endpoint, {**evidence, "order_reference": ""}, USER).status_code != 200
    assert api.post(endpoint, {**evidence, "ordered_at": later.isoformat()}, USER).status_code != 200
    assert (
        api.post(endpoint, {**evidence, "ordered_at": (NOW - timedelta(days=1)).isoformat()}, USER).status_code != 200
    )
    unlinked = post(api, "/documents", {"document_type": "other", "source": "Unlinked order"})["document_id"]
    assert api.post(endpoint, {**evidence, "order_document_id": unlinked}, USER).status_code != 200
    with ThreadPoolExecutor(max_workers=2) as pool:
        attempts = list(pool.map(lambda _: api.post(endpoint, evidence, USER), range(2)))
    assert all(response.status_code in (200, 422) for response in attempts), [r.text for r in attempts]
    ids = {response.json()["event_id"] for response in attempts if response.status_code == 200}
    assert len(ids) == 1
    assert post(api, endpoint, evidence)["event_id"] in ids
    assert api.post(endpoint, {**evidence, "order_reference": "DIFFERENT"}, USER).status_code != 200
    show = api.get(f"{endpoint}/{a['deadline_id']}", "u-exam").json()
    assert show["status"] == "recorded" and show["evidence"]["completion_event_id"] == complete_a
    assert show["evidence"]["physical_building_id"] == "ORDER-BUILDING-A"
    assert api.get(f"{endpoint}/{b['deadline_id']}", USER).json()["status"] == "review"
    post(
        api,
        f"/entities/flood_determination/{form_a}/facts",
        {"values": {"in_sfha": "Y"}, "source": "document", "change_reason": "Corrected form"},
    )
    assert api.get(f"{endpoint}/{a['deadline_id']}", USER).json()["status"] == "review"
    assert rows(api)[a["deadline_id"]]["satisfied_by_event_id"] == complete_a


def test_known_siblings_open_during_separate_origination_hold(rt):
    from los.db.loader import load_reference, load_seed
    from los.deadlines.engine import sync
    from los.deadlines.flood_duties import active_duties
    from los.operations import all_operations
    from los.rules import determinations
    from los.rules.base import Result, RuleContext, evaluate
    from los.rules.engine import run_rules
    from los.rules.sources import DatabaseSource

    all_operations()
    load_reference(rt.conn, rt.reference_dir)
    load_seed(rt.conn, rt.catalog, rt.store, Path.cwd() / "data/seed")
    app, request, collateral, link = "s06-app-1", "s06-cr-1", "s06-col-1", "s06-cl-1"
    run_rules(rt, app, by="u-officer", only=("AR-01", request))
    run_rules(rt, app, by="u-officer", only=("AR-02", collateral))
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
    property_result = evaluate("AR-16", ctx, link)
    assert property_result.outcome == "designated_loan"
    held = Result(
        "indeterminate",
        details={**property_result.details, "property_assessment": "designated_loan", "origination_proof": "review"},
        missing_facts=(f"credit_request:{request}:flood_determination_origination_occurrence",),
    )
    determinations.store(rt.conn, "AR-16", link, held, ctx, rt.clock)
    sync(rt, app)
    duties = {d.rule_id for d in active_duties(rt, app) if d.request_id == request}
    assert {"DL-26", "DL-27", "DL-28"} <= duties
    current = determinations.current(rt.conn, "AR-16", link)
    from dataclasses import replace

    from los.deadlines.flood_duties import _held_origination_supports, building_scopes

    scope = building_scopes(rt, app)[(request, "s06-building-1")]
    assert _held_origination_supports(rt, current, link, scope, "s06-building-1", "DL-27")
    mixed = replace(current, missing_facts=(*current.missing_facts, "collateral:s06-col-1:has_structure"))
    assert not _held_origination_supports(rt, mixed, link, scope, "s06-building-1", "DL-27")
    no_reads = replace(current, facts_read={})
    assert not _held_origination_supports(rt, no_reads, link, scope, "s06-building-1", "DL-28")
    rt.store.set(
        "flood_determination",
        "s06-fd-1",
        "in_sfha",
        "N",
        source="document",
        collected_by="test",
        change_reason="Updated determination",
    )
    assert not _held_origination_supports(rt, current, link, scope, "s06-building-1", "DL-27")
