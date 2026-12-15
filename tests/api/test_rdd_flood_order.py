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
    from los.operations import open_session
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource

    with open_session(api.db) as rt:
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        before = rt.conn.total_changes
        proof = ctx.flood_order_evidence("s01-cr-1", "ORDER-BUILDING-A", form_a)
        assert proof and proof["event_id"] in ids
        assert ctx.flood_order_evidence("s01-cr-1", "ORDER-BUILDING-B", form_a) is None
        assert ctx.flood_order_evidence("s01-cr-1", "ORDER-BUILDING-A", form_b) is None
        assert (
            ctx.dated(rt.clock.today() - timedelta(days=1)).flood_order_evidence("s01-cr-1", "ORDER-BUILDING-A", form_a)
            is None
        )
        assert rt.conn.total_changes == before
    post(
        api,
        f"/entities/flood_determination/{form_a}/facts",
        {"values": {"in_sfha": "Y"}, "source": "document", "change_reason": "Corrected form"},
    )
    assert api.get(f"{endpoint}/{a['deadline_id']}", USER).json()["status"] == "review"
    with open_session(api.db) as rt:
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        assert ctx.flood_order_evidence("s01-cr-1", "ORDER-BUILDING-A", form_a) is None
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


def test_recorded_order_preserves_independent_sibling_support(rt, monkeypatch):
    from los.db.loader import load_reference, load_seed
    from los.deadlines.engine import sync
    from los.deadlines.flood_duties import active_duties
    from los.operations import all_operations
    from los.rules import determinations
    from los.rules.base import Result, RuleContext
    from los.rules.engine import run_rules
    from los.rules.sources import DatabaseSource

    all_operations()
    load_reference(rt.conn, rt.reference_dir)
    load_seed(rt.conn, rt.catalog, rt.store, Path.cwd() / "data/seed")
    app, request, collateral, link = "s06-app-1", "s06-cr-1", "s06-col-1", "s06-cl-1"
    run_rules(rt, app, by="u-officer", only=("AR-01", request))
    run_rules(rt, app, by="u-officer", only=("AR-02", collateral))
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
    # Synthetic property assessment isolates sibling gating; the actual seed facts
    # and their versions still bind the request, building and completed form.
    assert ctx.fact("flood_determination", "s06-fd-1", "structure_id") == "s06-building-1"
    assert ctx.fact("flood_determination", "s06-fd-1", "in_sfha") == "Y"
    assert ctx.fact("flood_determination", "s06-fd-1", "community_participates") == "Y"
    property_result = Result(
        "designated_loan",
        details={
            "local_buildings": [
                {
                    "building_id": "s06-building-1",
                    "link_id": link,
                    "structure_id": "s06-building-1",
                    "collateral_id": collateral,
                    "determination_id": "s06-fd-1",
                    "status": "designated_loan",
                }
            ]
        },
    )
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
    # Exercise sibling gating separately; the HTTP test above proves the real verifier.
    proof = {
        "event_id": 101,
        "deadline_id": 102,
        "trigger_event_id": 103,
        "completion_event_id": 104,
        "credit_request_id": request,
        "physical_building_id": "s06-building-1",
        "flood_determination_id": "s06-fd-1",
    }
    monkeypatch.setattr("los.services.flood_completion.current_order_evidence", lambda *_: proof)
    recorded = replace(
        current,
        details={**current.details, "origination_proof": "recorded", "flood_order_evidence": [proof]},
        missing_facts=("setting:fzd.coverage_minimum:verified_dated_row",),
    )
    assert _held_origination_supports(rt, recorded, link, scope, "s06-building-1", "DL-27")
    assert _held_origination_supports(rt, recorded, link, scope, "s06-building-1", "DL-28")
    stale = replace(recorded, details={**recorded.details, "flood_order_evidence": [{**proof, "event_id": 999}]})
    assert not _held_origination_supports(rt, stale, link, scope, "s06-building-1", "DL-27")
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


def test_real_order_reaches_ar16_but_unavailable_legal_source_stays_held(api, tmp_path, monkeypatch):
    import json
    import shutil
    from datetime import date

    from los.operations import open_session
    from los.rules.base import RuleContext, evaluate
    from los.rules.sources import DatabaseSource
    from los.suite_data import _canonical, _sha, read_los_policy_adoption, read_los_setting

    later = NOW + timedelta(days=2, minutes=5)
    assert api.post("/clock", {"now": later.isoformat()}, "u-admin").status_code == 200
    structure = child(api, "structure", physical_building_id="ORDER-BUILDING-ONE", residential_units=1)
    determination, document = form(api, structure, "Synthetic completed form")
    post(
        api,
        f"/entities/flood_determination/{determination}/facts",
        {"values": {"determination_date": "2027-03-03"}, "source": "document"},
    )
    post(api, f"{APP}/determinations/run", {})
    (duty,) = [
        x
        for x in api.get(f"{APP}/flood-determination-completion-options", USER).json()["items"]
        if x["physical_building_id"] == "ORDER-BUILDING-ONE"
    ]
    completion = post(api, URL, body(duty["deadline_id"], determination, document))["event_id"]
    order_doc = post(
        api, "/documents", {"document_type": "other", "source": "Synthetic order", "application_id": "s01-app-1"}
    )["document_id"]
    order = {
        "deadline_id": duty["deadline_id"],
        "completion_event_id": completion,
        "order_document_id": order_doc,
        "order_reference": "ORDER-ONE",
        "ordered_at": (later - timedelta(minutes=2)).isoformat(),
        "determined_at": (later - timedelta(minutes=1)).isoformat(),
    }
    with open_session(api.db) as rt:
        before = rt.conn.total_changes
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        result = evaluate("AR-16", ctx, "s01-cl-1")
        assert result.outcome == "indeterminate" and result.details["origination_proof"] == "review"
        assert rt.conn.total_changes == before
    event_id = post(api, f"{APP}/flood-order-evidence", order)["event_id"]
    with open_session(api.db) as rt:
        before = rt.conn.total_changes
        source = DatabaseSource(rt.conn, rt.catalog, rt.params)
        verified = evaluate("AR-16", RuleContext(source, rt.clock.today()), "s01-cl-1")
        assert verified.outcome == "not_in_sfha" and verified.details["origination_proof"] == "recorded"
        read_setting = source.setting
        source.setting = lambda key, day, **kw: (
            None if key == "fzd.coverage_minimum" else read_setting(key, day, **kw)
        )
        result = evaluate("AR-16", RuleContext(source, rt.clock.today()), "s01-cl-1")
        assert result.outcome == "indeterminate" and result.details["origination_proof"] == "recorded"
        assert result.details["flood_order_evidence"][0]["event_id"] == event_id
        assert "setting:fzd.coverage_minimum:verified_dated_row" in result.missing_facts
        assert rt.conn.total_changes == before

    # A synthetic, separately bound release makes the 2026 legal row apply to this test date.
    # It is not a claim that the real release establishes the 2027 rule.
    root = Path.cwd()
    shutil.copy2(root / "suite.lock.json", tmp_path / "suite.lock.json")
    for name in ("manifest.json", "config/lending.json", "projections/los.json"):
        target = tmp_path / "suite_data" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / "suite_data" / name, target)
    manifest_path = tmp_path / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for name in ("config/lending.json", "projections/los.json"):
        target = tmp_path / "suite_data" / name
        contents = json.loads(target.read_bytes())
        setting = next(x for x in contents["settings"] if x["key"] == "fzd.coverage_minimum")
        setting["rows"][0].update(start="2027-03-03", end="2027-03-04")
        raw = _canonical(contents)
        target.write_bytes(raw)
        entry = next(x for x in manifest["core"]["files"] if x["path"] == name)
        entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = tmp_path / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    with open_session(api.db) as rt:
        old = rt.conn.execute("SELECT bundle_id FROM rdd_binding").fetchone()[0]
        parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release WHERE bundle_id=?", (old,)).fetchone()[0]
        rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), parameters))
        rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))
        try:
            source = DatabaseSource(rt.conn, rt.catalog, rt.params)
            source.setting = lambda key, day, **kw: read_los_setting(rt.conn, key, day, root=tmp_path, **kw)
            source.policy_adoption = lambda key, day, **kw: read_los_policy_adoption(
                rt.conn, key, day, root=tmp_path, **kw
            )
            source.binding_status = lambda: "matched"
            source.matched_release = lambda: bundle
            ctx = RuleContext(source, date(2027, 3, 3))
            verified = evaluate("AR-16", ctx, "s01-cl-1")
            assert verified.outcome == "not_in_sfha" and verified.details["origination_proof"] == "recorded"
            assert verified.details["flood_order_evidence"][0]["event_id"] == event_id
            assert any(x["key"] == "fzd.coverage_minimum" for x in verified.details["setting_evidence"])
            source.flood_order_evidence = lambda *args: None
            held = evaluate("AR-16", RuleContext(source, date(2027, 3, 3)), "s01-cl-1")
            assert held.outcome == "indeterminate" and held.details["origination_proof"] == "review"
        finally:
            rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (old,))

    post(
        api,
        f"/entities/flood_determination/{determination}/facts",
        {
            "values": {"in_sfha": "Y", "community_participates": "Y"},
            "source": "document",
            "change_reason": "New property evidence",
        },
    )
    with open_session(api.db) as rt:
        result = evaluate(
            "AR-16", RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today()), "s01-cl-1"
        )
        assert result.outcome == "indeterminate" and result.details["origination_proof"] == "review"
        assert result.details["notice_required"] is True
