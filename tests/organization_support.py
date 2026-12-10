"""Explicit fictional organization evidence for positive offer test fixtures."""

from los.services.facts import create_row, record_facts
from los.services.organizations import assign

INSTITUTION = "demo-originating-institution"
OFFICE = "demo-originating-office"


def assign_office(rt, application_id):
    """Create the reference rows in a bare runtime and assign the named office."""
    if not rt.conn.execute("SELECT 1 FROM originating_institution WHERE id = ?", (INSTITUTION,)).fetchone():
        create_row(rt, "originating_institution", by="setup", entity_id=INSTITUTION)
        record_facts(
            rt, "originating_institution", INSTITUTION, {"name": "Example Farm Credit"}, by="setup", source="seed"
        )
        create_row(
            rt, "originating_office", by="setup", entity_id=OFFICE, parents={"originating_institution_id": INSTITUTION}
        )
        record_facts(rt, "originating_office", OFFICE, {"name": "Example Main Office"}, by="setup", source="seed")
    assign(rt, application_id, INSTITUTION, OFFICE, by="u-officer")


def assign_office_api(api, application_id):
    """Record the named office through the public operation."""
    response = api.post(
        f"/applications/{application_id}/organization",
        {"originating_institution_id": INSTITUTION, "originating_office_id": OFFICE},
        "u-officer",
    )
    assert response.status_code == 200, response.text
