"""A14 scratch: real API exploration of the baseline error on another structure."""

import pytest

from tests.api.test_applications import add_request

APP = "/applications/s01-app-1"
USER = "u-officer"
COLLATERAL = "s01-col-1"


def _post(api, path, data):
    answer = api.post(path, data, USER)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _child(api, kind, **values):
    return _post(
        api,
        f"/entities/collateral/{COLLATERAL}/children/{kind}",
        {"values": values, "source": "document", "verification_status": "documented"},
    )["entity_id"]


def _rows(api):
    answer = api.get(f"{APP}/deadlines", USER)
    assert answer.status_code == 200, answer.text
    return {row["deadline_id"]: row for row in answer.json()["legal"] if row["deadline_rule_id"] == "DL-26"}


@pytest.mark.spec("DL-26", "AT-36")
def test_recur_after_another_structure_keeps_met_row_and_opens_a_new_duty(api):
    a = _child(api, "structure", physical_building_id="BUILDING-A", residential_units=1)
    written_form = _post(api, "/documents", {"document_type": "flood_determination_form", "source": "demo-vendor"})
    evidence = written_form["document_id"]
    form = _child(api, "flood_determination", structure_id=a, sfhdf_document_id=evidence, in_sfha="N")
    _post(api, f"{APP}/determinations/run", {})
    (first,) = _rows(api).values()
    done = _post(
        api,
        f"{APP}/flood-determination-completions",
        {"deadline_id": first["deadline_id"], "flood_determination_id": form, "evidence_document_id": evidence},
    )["event_id"]
    (first,) = _rows(api).values()
    assert (first["status"], first["satisfied_by_event_id"]) == ("met", done)
    _child(api, "structure", physical_building_id="BUILDING-B", residential_units=1)
    _post(api, f"{APP}/determinations/run", {})
    found = _rows(api)
    assert found[first["deadline_id"]] == first
    fresh = [row for key, row in found.items() if key != first["deadline_id"]]
    assert len(fresh) == 1, "A second structure needs a new duty"
    (new,) = fresh
    assert new["status"] == "open" and new["satisfied_by_event_id"] is None
    for _ in range(10):
        _post(api, f"{APP}/determinations/run", {})
    assert _rows(api) == found


@pytest.mark.spec("DL-26", "AT-36")
def test_recur_same_building_on_separate_credit_requests_has_distinct_duties(api):
    _child(api, "structure", physical_building_id="BUILDING-A", residential_units=1)
    other = add_request(api, "s01-app-1")
    new = _post(
        api,
        f"/credit-requests/{other}/collateral",
        {"collateral": {"has_structure": "Y"}, "link": {"lien_position": "1"}},
    )
    _post(
        api,
        f"/entities/collateral/{new['collateral_id']}/children/structure",
        {
            "values": {"physical_building_id": "BUILDING-A", "residential_units": 1},
            "source": "document",
            "verification_status": "documented",
        },
    )
    _post(api, f"{APP}/determinations/run", {})
    rows = list(_rows(api).values())
    assert len(rows) == 2, "Each credit request needs its own building duty"
    assert len({row["trigger_event_id"] for row in rows}) == 2
    assert all(row["status"] == "open" for row in rows)


@pytest.mark.spec("DL-26", "AT-36")
def test_recur_after_reversal_keeps_prior_building_evidence_and_new_epoch(api, db_path):
    from los.runtime import close_runtime
    from los.workflow.events import record_event
    from tests.api.test_decisions import runtime

    building = _child(api, "structure", physical_building_id="BUILDING-A", residential_units=1)
    evidence = _post(api, "/documents", {"document_type": "flood_determination_form", "source": "demo-vendor"})[
        "document_id"
    ]
    form = _child(api, "flood_determination", structure_id=building, sfhdf_document_id=evidence, in_sfha="N")
    _post(api, f"{APP}/determinations/run", {})
    (prior,) = _rows(api).values()
    done = _post(
        api,
        f"{APP}/flood-determination-completions",
        {"deadline_id": prior["deadline_id"], "flood_determination_id": form, "evidence_document_id": evidence},
    )["event_id"]
    (prior,) = _rows(api).values()
    assert prior["status"] == "met" and prior["satisfied_by_event_id"] == done
    rt = runtime(db_path)
    try:
        record_event(rt, "s01-app-1", "EV-10", by=USER, payload={"decision": "deny"})
        record_event(rt, "s01-app-1", "committee_decision_made", by=USER, payload={"upheld": False})
    finally:
        close_runtime(rt)
    _post(api, f"{APP}/determinations/run", {})
    rows = _rows(api)
    assert rows[prior["deadline_id"]] == prior
    fresh = [row for row in rows.values() if row["deadline_id"] != prior["deadline_id"]]
    assert len(fresh) == 1 and fresh[0]["status"] == "open"
    assert fresh[0]["satisfied_by_event_id"] is None and fresh[0]["trigger_event_id"] != prior["trigger_event_id"]


@pytest.mark.spec("DL-26", "DL-27", "DL-28", "AT-36")
def test_recur_unknown_new_building_never_clears_sibling_conditions(api):
    first = _child(api, "structure", physical_building_id="BUILDING-A", residential_units=1)
    _child(api, "flood_determination", structure_id=first, in_sfha="N")
    _post(api, f"{APP}/determinations/run", {})
    _child(api, "structure", physical_building_id="BUILDING-B", residential_units=1)
    _post(api, f"{APP}/determinations/run", {})
    response = api.get(f"{APP}/deadlines", USER)
    assert response.status_code == 200
    conditions = {row["deadline_rule_id"]: row["state"] for row in response.json()["conditions"]}
    assert conditions["DL-27"] in ("open", "not_determined")
    assert conditions["DL-28"] in ("open", "not_determined")


@pytest.mark.spec("DL-26", "AT-36")
def test_recur_alias_and_equivalent_evaluations_do_not_open_another_duty(api, db_path):
    from los.db.connection import connect

    _child(api, "structure", physical_building_id="BUILDING-A", residential_units=1)
    _post(api, f"{APP}/determinations/run", {})
    before = _rows(api)
    conn = connect(db_path)
    try:
        marker_count = conn.execute(
            "SELECT count(*) FROM event WHERE application_id = 's01-app-1' AND event_type = 'flood_duties_assessed'"
        ).fetchone()[0]
    finally:
        conn.close()
    _child(api, "structure", physical_building_id="BUILDING-A", residential_units=1)
    for _ in range(10):
        _post(api, f"{APP}/determinations/run", {})
    assert _rows(api) == before
    conn = connect(db_path)
    try:
        assert (
            conn.execute(
                "SELECT count(*) FROM event WHERE application_id = 's01-app-1' AND event_type = 'flood_duties_assessed'"
            ).fetchone()[0]
            == marker_count
        )
    finally:
        conn.close()


@pytest.mark.spec("DL-26", "AT-36")
def test_recur_new_building_even_when_ar16_result_stays_unchanged(api, db_path):
    from los.db.connection import connect
    from los.runtime import close_runtime
    from los.services.facts import create_row, record_facts
    from tests.api.test_decisions import runtime

    rt = runtime(db_path)
    try:
        first = create_row(rt, "structure", by=USER, parents={"collateral_id": COLLATERAL}, entity_id="000-building")
        record_facts(
            rt,
            "structure",
            first,
            {"physical_building_id": "BUILDING-A", "residential_units": 1},
            by=USER,
            source="document",
        )
    finally:
        close_runtime(rt)
    _child(api, "flood_determination", structure_id=first, in_sfha="Y")
    _post(api, f"{APP}/determinations/run", {})
    conn = connect(db_path)
    try:
        before = conn.execute(
            "SELECT determination_id, outcome FROM determination WHERE rule_id = 'AR-16' "
            "AND subject_id = 's01-cl-1' AND superseded_at IS NULL"
        ).fetchone()
        assert before is not None and before["outcome"] == "indeterminate"
    finally:
        conn.close()
    # A structure with no facts changes the physical scope but supplies no new AR-16 input version.
    _post(api, f"/entities/collateral/{COLLATERAL}/children/structure", {"values": {}, "source": "document"})
    conn = connect(db_path)
    try:
        after = conn.execute(
            "SELECT determination_id, outcome FROM determination WHERE rule_id = 'AR-16' "
            "AND subject_id = 's01-cl-1' AND superseded_at IS NULL"
        ).fetchone()
        assert after["outcome"] == before["outcome"]
        assert after["determination_id"] == before["determination_id"]
    finally:
        conn.close()
    assert len(_rows(api)) == 2


@pytest.mark.spec("DL-26", "AT-36")
def test_recur_legacy_unscoped_completion_stays_historical_without_satisfying_new_building(api):
    _post(api, f"{APP}/determinations/run", {})
    (legacy,) = _rows(api).values()
    event_id = _post(
        api, f"{APP}/conditions", {"condition": "flood_determination_completed", "note": "Earlier unscoped record"}
    )["event_id"]
    legacy = _rows(api)[legacy["deadline_id"]]
    assert legacy["status"] == "met" and legacy["satisfied_by_event_id"] == event_id
    _child(api, "structure", physical_building_id="BUILDING-A", residential_units=1)
    _post(api, f"{APP}/determinations/run", {})
    after = _rows(api)
    assert after[legacy["deadline_id"]] == legacy
    fresh = [row for key, row in after.items() if key != legacy["deadline_id"]]
    assert len(fresh) == 1 and fresh[0]["status"] == "open" and fresh[0]["satisfied_by_event_id"] is None
