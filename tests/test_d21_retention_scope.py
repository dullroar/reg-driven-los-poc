"""D21 class clocks use observed scoped events and never delete records."""

from datetime import date

import pytest

from los.errors import FactError
from los.retention import Record, disposal_date, disposal_report
from los.workflow.events import record_event
from tests.test_rdd_retention_committee import APP, at, decision, setup, synthetic_release


def test_unobserved_ownership_end_does_not_release_life_of_loan_class(rt):
    setup(rt)
    rt.clock.set(at(2027, 3, 3))
    record_event(rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 3))
    flood = Record("flood", "document", APP, ("flood_form",))
    assert disposal_date(rt, flood) is None
    rt.clock.set(at(2028, 1, 1))
    record_event(rt, APP, "loan_ownership_ended", by="u1", occurred_at=at(2027, 6, 1))
    rt.clock.set(at(2027, 12, 1))
    assert disposal_date(rt, flood) is None
    rt.clock.set(at(2028, 1, 1))
    assert disposal_date(rt, flood) == date(2027, 6, 1)


def test_scoped_class_floors_and_open_review_hold_without_deletion(rt):
    setup(rt)
    rt.clock.set(at(2027, 3, 3))
    record_event(rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 3))
    decision(rt, at(2027, 3, 3))
    record_event(
        rt, APP, "EV-11", by="u1", occurred_at=at(2027, 3, 3), payload={"received_at": at(2027, 3, 3).isoformat()}
    )
    record = Record("combined", "document", APP, ("credit_review_file", "ecoa_consumer", "origination_snapshot"))
    assert disposal_date(rt, record) is None
    rt.clock.set(at(2030, 1, 10))
    record_event(rt, APP, "loan_ownership_ended", by="u1", occurred_at=at(2030, 1, 10))
    assert disposal_date(rt, record) == date(2037, 1, 10)
    rt.conn.execute(
        "INSERT INTO fact (entity,entity_id,attribute,value,source,collected_at,collected_by,verification_status) "
        "VALUES ('application',?,'status','under_review','seed',?,'u1','unverified')",
        (APP, rt.clock.now().isoformat()),
    )
    before = rt.conn.execute("SELECT COUNT(*) FROM event WHERE application_id=?", (APP,)).fetchone()[0]
    assert disposal_date(rt, record) is None
    assert rt.conn.execute("SELECT COUNT(*) FROM event WHERE application_id=?", (APP,)).fetchone()[0] == before


def test_actual_retention_report_never_deletes_a_due_document(rt):
    from los.retention import disposal_report

    setup(rt)
    rt.clock.set(at(2027, 3, 3))
    rt.conn.execute(
        "INSERT INTO document (id, created_at, created_by) VALUES ('D21-DOC', ?, 'u1')", (rt.clock.now().isoformat(),)
    )
    rt.store.set(
        "document", "D21-DOC", "retention_class", "credit_review_file", source="system_derived", collected_by="u1"
    )
    record_event(rt, APP, "EV-04", by="u1", evidence=("D21-DOC",), occurred_at=rt.clock.now())
    decision(rt, rt.clock.now())
    rt.clock.set(at(2035, 1, 1))
    before = rt.conn.execute("SELECT COUNT(*) FROM document WHERE id='D21-DOC'").fetchone()[0]
    due = [item for item in disposal_report(rt, rt.clock.today()) if item.record_id == "D21-DOC"]
    assert len(due) == 1 and due[0].disposal_date == date(2034, 3, 3)
    assert rt.conn.execute("SELECT COUNT(*) FROM document WHERE id='D21-DOC'").fetchone()[0] == before == 1


def test_retention_has_no_registered_cross_domain_comparable_scope():
    from los.review.contract import COMPARABLE

    assert not any("retention" in field or "disposal" in field for _, field in COMPARABLE)


def test_disposal_report_holds_an_unsupported_released_report_policy(rt, tmp_path, monkeypatch):
    setup(rt)
    rt.clock.set(at(2027, 3, 3))
    assert disposal_report(rt, rt.clock.today()) == []
    key = "lender.d21.no_automatic_purge"
    synthetic_release(rt, tmp_path, monkeypatch, value="false", key=key)
    before = rt.conn.serialize()
    assert disposal_report(rt, date(2027, 3, 2)) == []
    with pytest.raises(FactError, match="Verify the retention reporting policy"):
        disposal_report(rt, rt.clock.today())
    assert rt.conn.serialize() == before
