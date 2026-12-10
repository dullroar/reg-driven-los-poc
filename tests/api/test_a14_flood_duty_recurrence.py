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
    _child(api, "flood_determination", structure_id=a, sfhdf_document_id=evidence, in_sfha="N")
    _post(api, f"{APP}/determinations/run", {})
    # Legacy act when there is one provable building. The candidate may use a new typed act instead.
    done = _post(
        api,
        f"{APP}/conditions",
        {"condition": "flood_determination_completed", "evidence_document_id": evidence},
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
    _child(api, "flood_determination", structure_id=building, sfhdf_document_id=evidence, in_sfha="N")
    _post(api, f"{APP}/determinations/run", {})
    done = _post(
        api, f"{APP}/conditions", {"condition": "flood_determination_completed", "evidence_document_id": evidence}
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
