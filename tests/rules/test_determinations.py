"""Tests of the determination store (DT-1, F-3, 030)."""

import pytest

import los.rules  # noqa: F401  (fills RULES)
from los.errors import ControlError
from los.rules import determinations
from los.rules.base import INDETERMINATE, Result, RuleContext

pytestmark = pytest.mark.spec("DT-1", "F-3", "030")


def _key(conn, table, row_id, **parents):
    columns = ["id", "created_at", "created_by", *parents]
    values = [row_id, "2027-03-01T09:00:00-06:00", "u-test", *parents.values()]
    conn.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})", values)


def _store(conn, clock, outcome="consumer", ctx=None):
    return determinations.store(
        conn, "AR-01", "CR1", Result(outcome, details={"k": "v"}, cites=("c",)), ctx or RuleContext.for_test(), clock
    )


def test_store_and_current(conn, clock):
    ctx = RuleContext.for_test(facts={("party", "P1"): {"a": 1}})
    ctx.fact("party", "P1", "a")
    first = _store(conn, clock, ctx=ctx)
    found = determinations.current(conn, "AR-01", "CR1")
    assert found.determination_id == first
    assert found.outcome == "consumer"
    assert found.details == {"k": "v"}
    assert found.cites == ("c",)
    assert found.facts_read == {"party:P1:a": "test:party:P1:a"}
    assert found.subject_entity == "credit_request"
    assert found.rule_version == "1"


def test_a_new_result_closes_the_earlier_row(conn, clock):
    first = _store(conn, clock)
    second = _store(conn, clock, outcome="agricultural")
    assert second != first
    assert determinations.current(conn, "AR-01", "CR1").determination_id == second
    closed = conn.execute("SELECT superseded_at FROM determination WHERE determination_id = ?", (first,)).fetchone()
    assert closed[0] is not None
    assert conn.execute("SELECT count(*) FROM determination").fetchone()[0] == 2


def test_current_is_none_without_a_row(conn):
    assert determinations.current(conn, "AR-01", "CR9") is None
    assert determinations.effective_outcome(conn, "AR-01", "CR9") is None


def test_is_blocking():
    assert determinations.is_blocking(INDETERMINATE)
    assert determinations.is_blocking(None)
    assert not determinations.is_blocking("consumer")


def test_an_override_needs_another_approver(conn, clock):
    determination_id = _store(conn, clock, outcome=INDETERMINATE)
    override_id = determinations.request_override(conn, determination_id, "consumer", "Reviewed.", "u-1")
    assert determinations.effective_outcome(conn, "AR-01", "CR1") == INDETERMINATE
    with pytest.raises(ControlError):
        determinations.approve_override(conn, override_id, "u-1", "credit officer", clock)
    determinations.approve_override(conn, override_id, "u-2", "credit officer", clock)
    assert determinations.effective_outcome(conn, "AR-01", "CR1") == "consumer"
    # The determination itself is not edited.
    assert determinations.current(conn, "AR-01", "CR1").outcome == INDETERMINATE
    with pytest.raises(ControlError):
        determinations.approve_override(conn, override_id, "u-3", "credit officer", clock)


def test_the_database_refuses_a_self_approved_override(conn, clock):
    determination_id = _store(conn, clock)
    override_id = determinations.request_override(conn, determination_id, "agricultural", "Reviewed.", "u-1")
    with pytest.raises(Exception, match="CHECK"):
        conn.execute("UPDATE determination_override SET approved_by = 'u-1' WHERE override_id = ?", (override_id,))
