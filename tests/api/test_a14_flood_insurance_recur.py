"""The flood-insurance act must name a real scoped obligation."""

import pytest


@pytest.mark.operation("deadlines.record_condition")
@pytest.mark.spec("DL-28")
def test_recur_flood_insurance_refuses_an_unmatched_deadline(api):
    response = api.post(
        "/applications/s01-app-1/conditions",
        {"condition": "flood_insurance_in_force", "note": "Policy is on file.", "deadline_id": 999999},
        "u-officer",
    )
    assert response.status_code in (404, 409, 422), response.text


@pytest.mark.operation("deadlines.record_condition")
@pytest.mark.spec("DL-28")
def test_recur_flood_insurance_needs_sufficient_policy_for_exact_deadline(api, tmp_path):
    from datetime import date
    from decimal import Decimal
    from pathlib import Path
    from shutil import copytree

    from los.db.loader import load_seed
    from los.deadlines.engine import sync
    from los.deadlines.flood_sibling_evidence import ready_insurance_duties
    from los.operations import open_session
    from los.rules.engine import run_rules
    from los.services.facts import create_row, record_facts

    app = "s06-app-1"
    seed = tmp_path / "seed"
    copytree(Path.cwd() / "data" / "seed" / "s06-flood-home", seed / "s06-flood-home")
    with open_session(api.db) as rt:
        load_seed(rt.conn, rt.catalog, rt.store, seed)
        run_rules(rt, app, by="u-officer")
        duties = [
            item
            for item in rt.conn.execute(
                "SELECT deadline_id FROM deadline WHERE application_id=? AND deadline_rule_id='DL-28' AND class='M'",
                (app,),
            )
        ]
        assert len(duties) == 1
        deadline_id = duties[0]["deadline_id"]
    path = f"/applications/{app}/conditions"
    body = {"condition": "flood_insurance_in_force", "note": "Verified policy.", "deadline_id": deadline_id}
    assert api.post(path, body, "u-officer").status_code == 409
    assert api.post(path, {"condition": body["condition"], "note": body["note"]}, "u-officer").status_code == 400
    assert api.post(path, body, "u-exam").status_code == 403
    with open_session(api.db) as rt:
        policy = create_row(rt, "insurance_policy", by="u-officer", parents={"collateral_id": "s06-col-1"})
        record_facts(
            rt,
            "insurance_policy",
            policy,
            {
                "building_coverage": Decimal("250000.00"),
                "effective_date": date(2027, 1, 1),
                "expiry_date": date(2028, 1, 1),
            },
            by="u-officer",
            source="document",
        )
        sync(rt, app)
        ready = ready_insurance_duties(rt, app)
        assert len(ready) == 1
        current_id = ready[0]["deadline_id"]
    if current_id != deadline_id:
        assert api.post(path, body, "u-officer").status_code == 409
    deadline_id = current_id
    body["deadline_id"] = current_id
    done = api.post(path, body, "u-officer")
    assert done.status_code == 200, done.text
    again = api.post(path, body, "u-officer")
    assert again.status_code == 200 and again.json()["event_id"] == done.json()["event_id"]
    result = api.get(f"/applications/{app}/deadlines", "u-officer").json()
    matching = [row for row in result["legal"] if row["deadline_id"] == deadline_id]
    assert matching[0]["status"] == "met" and matching[0]["satisfied_by_event_id"] == done.json()["event_id"]
    with open_session(api.db) as rt:
        record_facts(
            rt,
            "insurance_policy",
            policy,
            {"building_coverage": Decimal("260000.00")},
            by="u-officer",
            source="document",
            change_reason="Documented endorsement",
        )
        sync(rt, app)
        ready = ready_insurance_duties(rt, app)
        assert len(ready) == 1
        new_id = ready[0]["deadline_id"]
    assert new_id != deadline_id
    assert api.post(path, body, "u-officer").status_code == 409
    refreshed = api.post(path, {**body, "deadline_id": new_id}, "u-officer")
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["event_id"] != done.json()["event_id"]
    current = api.get(f"/applications/{app}/deadlines", "u-officer").json()
    row = next(item for item in current["legal"] if item["deadline_id"] == deadline_id)
    assert row["status"] == "met" and row["satisfied_by_event_id"] == done.json()["event_id"]
    new_row = next(item for item in current["legal"] if item["deadline_id"] == new_id)
    assert new_row["status"] == "met" and new_row["satisfied_by_event_id"] == refreshed.json()["event_id"]
