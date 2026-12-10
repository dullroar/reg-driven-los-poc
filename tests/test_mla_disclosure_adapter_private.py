from dataclasses import replace
from datetime import datetime

from los.services.mla_disclosure_adapter import Case, DocumentaryRecord, evaluate
from los.services.mla_disclosure_assessment import Evidence

AT = datetime.fromisoformat("2027-03-01T12:00:00-06:00")


def record(kind, event_id, **changes):
    evidence = Evidence(
        kind=kind,
        request_id="R",
        recipient_id="P",
        terms_version="T",
        occurred_at=AT,
        evidence_id=str(event_id),
        source_kind="actual",
        mapr_statement=True,
        payment_description=True,
        retainable=True,
    )
    return DocumentaryRecord(event_id, "A", "R", "P", "T", "DOC", True, evidence, False, **changes)


def case(**changes):
    value = Case("A", "R", "P", "T", AT, AT, True, True, True)
    return replace(value, **changes)


def test_mla_documentary_exact_scope_and_current_terms():
    evidence = [record("written", 1), record("oral_in_person", 2)]
    assert evaluate(case(), evidence).status == "met"
    assert evaluate(case(terms_version="NEW"), evidence).status == "review"
    assert evaluate(case(primary_consumer=False), evidence).status == "review"
    assert evaluate(case(terms_verified=False), evidence).status == "review"


def test_mla_documentary_simulation_unscoped_and_unverified_do_not_clear():
    w, o = record("written", 1), record("oral_in_person", 2)
    for bad in (
        replace(o, simulation=True),
        replace(o, document_scoped=False),
        replace(o, request_id="OTHER"),
        replace(o, recipient_id="OTHER"),
        replace(o, application_id="OTHER"),
        replace(o, evidence=replace(o.evidence, source_kind="simulation")),
    ):
        assert evaluate(case(), [w, bad]).status == "review"


def test_mla_server_selects_latest_scoped_immutable_term_set():
    import sqlite3
    from types import SimpleNamespace

    from los.services.mla_disclosure_adapter import current_terms_id

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE credit_request(id TEXT, application_id TEXT)")
    conn.execute("CREATE TABLE term_set(term_set_id INTEGER, credit_request_id TEXT, stage TEXT)")
    conn.executemany("INSERT INTO credit_request VALUES (?, ?)", [("R", "A"), ("OTHER", "B")])
    conn.executemany(
        "INSERT INTO term_set VALUES (?, ?, ?)", [(1, "R", "approved"), (2, "R", "approved"), (3, "OTHER", "approved")]
    )
    rt = SimpleNamespace(conn=conn)
    assert current_terms_id(rt, "A", "R", "approved") == "2"
    assert current_terms_id(rt, "A", "OTHER", "approved") is None
    assert current_terms_id(rt, "A", "R", "executed") is None
