"""Record explicit originating institution and office evidence."""

from los.db.connection import transaction
from los.errors import FactError
from los.services.facts import record_facts
from los.spec import implements


def valid_pair(rt, institution_id, office_id):
    """Check the recorded parent and both institution names, without inventing a default."""
    if not institution_id or not office_id:
        return False
    row = rt.conn.execute(
        "SELECT originating_institution_id FROM originating_office WHERE id = ?", (office_id,)
    ).fetchone()
    if row is None or row[0] != institution_id:
        return False
    institution_name = rt.store.get("originating_institution", institution_id, "name")
    office_name = rt.store.get("originating_office", office_id, "name")
    return bool(institution_name and institution_name.value and office_name and office_name.value)


@implements("028")
def assign(rt, application_id, institution_id, office_id, *, by, change_reason=None):
    """Record a validated pair as staff evidence, preserving the officer assignment."""
    if not valid_pair(rt, institution_id, office_id):
        raise FactError("Select an office belonging to the selected institution.")
    with transaction(rt.conn):
        record_facts(
            rt,
            "application",
            application_id,
            {"originating_institution_id": institution_id, "originating_office_id": office_id},
            by=by,
            source="staff_observed",
            change_reason=change_reason,
        )
