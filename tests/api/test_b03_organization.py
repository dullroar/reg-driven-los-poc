"""An application records an explicit originating institution and office."""

import pytest

from tests.api.test_decisions import APP, UW1, deny, set_fact, set_status
from tests.api.test_relationships import new_application, ok

INSTITUTION = "demo-originating-institution"
OFFICE = "demo-originating-office"
OTHER_INSTITUTION = "demo-other-institution"
OTHER_OFFICE = "demo-other-office"


@pytest.mark.spec("028", "AT-44")
@pytest.mark.operation("organizations.list", "organizations.assign")
def test_organization_assignment_is_explicit_and_has_history(api):
    app = new_application(api)
    offices = ok(api.get("/organizations", "u-officer"))["items"]
    assert any(row["office_id"] == OFFICE and row["institution_id"] == INSTITUTION for row in offices)
    before = ok(api.get(f"/entities/application/{app}/facts", "u-officer"))["facts"]
    assert "originating_office_id" not in before
    body = {"originating_institution_id": INSTITUTION, "originating_office_id": OFFICE}
    ok(api.post(f"/applications/{app}/organization", body, "u-officer"))
    facts = ok(api.get(f"/entities/application/{app}/facts", "u-officer"))["facts"]
    assert facts["originating_office_id"]["value"] == OFFICE
    assert facts["originating_office_id"]["collected_by"] == "u-officer"
    assert facts["assigned_officer_user_id"]["fact_id"] == before["assigned_officer_user_id"]["fact_id"]
    original = facts["originating_office_id"]["fact_id"]
    ok(api.post(f"/applications/{app}/organization", body, "u-officer"))
    assert (
        ok(api.get(f"/entities/application/{app}/facts", "u-officer"))["facts"]["originating_office_id"]["fact_id"]
        == original
    )
    other = {"originating_institution_id": OTHER_INSTITUTION, "originating_office_id": OTHER_OFFICE}
    assert api.post(f"/applications/{app}/organization", other, "u-officer").status_code == 422
    ok(api.post(f"/applications/{app}/organization", {**other, "change_reason": "Office transfer"}, "u-officer"))
    history = ok(api.get(f"/entities/application/{app}/facts/originating_office_id/history", "u-officer"))["items"]
    assert [row["value"] for row in history] == [OFFICE, OTHER_OFFICE]
    assert history[0]["change_reason"] == "Office transfer"


@pytest.mark.operation("organizations.assign")
def test_office_must_belong_to_the_named_institution_and_generic_write_is_refused(api):
    app = new_application(api)
    body = {"originating_institution_id": INSTITUTION, "originating_office_id": OTHER_OFFICE}
    assert api.post(f"/applications/{app}/organization", body, "u-officer").status_code == 422
    facts = ok(api.get(f"/entities/application/{app}/facts", "u-officer"))["facts"]
    assert "originating_office_id" not in facts
    bypass = api.post(f"/entities/application/{app}/facts", {"values": body, "source": "staff_observed"}, "u-officer")
    assert bypass.status_code == 422


@pytest.mark.operation("gates.check", "decisions.record")
def test_organization_blocks_offer_only_not_authorized_denial(api, db_path):
    set_status(db_path, "underwriting")
    gate = ok(api.get(f"/applications/{APP}/gates/G-03?decision=approve", "u-officer"))
    before = {row["code"] for row in gate["blockers"]}
    assert "G03_ORGANIZATION_MISSING" in before
    assert "AR-10_MISSING" in before
    ok(
        api.post(
            f"/applications/{APP}/organization",
            {"originating_institution_id": INSTITUTION, "originating_office_id": OFFICE},
            "u-officer",
        )
    )
    after = {
        row["code"] for row in ok(api.get(f"/applications/{APP}/gates/G-03?decision=approve", "u-officer"))["blockers"]
    }
    assert "G03_ORGANIZATION_MISSING" not in after
    assert "AR-10_MISSING" in after


@pytest.mark.operation("gates.check", "decisions.record")
def test_organization_missing_does_not_block_authorized_denial(api, db_path):
    set_status(db_path, "underwriting")
    gate = ok(api.get(f"/applications/{APP}/gates/G-03", "u-officer", decision="deny"))
    assert gate["passed"] is True
    denial = deny(api, UW1)
    assert denial.status_code == 200, denial.text


@pytest.mark.operation("gates.check")
def test_office_inconsistent_legacy_pair_blocks_offer(api, db_path):
    set_status(db_path, "underwriting")
    set_fact(db_path, "application", APP, "originating_institution_id", INSTITUTION, source="staff_observed")
    set_fact(db_path, "application", APP, "originating_office_id", OTHER_OFFICE, source="staff_observed")
    gate = ok(api.get(f"/applications/{APP}/gates/G-03", "u-officer", decision="approve"))
    assert "G03_ORGANIZATION_MISSING" in {row["code"] for row in gate["blockers"]}
    overview = ok(api.get(f"/applications/{APP}", "u-officer"))
    assert overview["originating_office_name"] == "Needs review"
