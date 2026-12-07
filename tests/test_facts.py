"""Tests of the fact store (specification F-1, F-2, F-3)."""

from datetime import timedelta
from decimal import Decimal

import pytest

from los.errors import FactError, RestrictedError
from los.facts import FactStore

pytestmark = pytest.mark.spec("F-1", "F-2", "F-3")


def _key(conn, table, row_id, **parents):
    columns = ["id", "created_at", "created_by", *parents]
    values = [row_id, "2027-03-01T09:00:00-06:00", "u-test", *parents.values()]
    marks = ",".join("?" for _ in columns)
    conn.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({marks})", values)


@pytest.fixture
def store(conn, catalog, clock):
    _key(conn, "party", "P1")
    _key(conn, "application", "A1")
    _key(conn, "monitoring_information", "M1", application_id="A1", party_id="P1")
    return FactStore(conn, catalog, clock)


def _set(store, attribute, value, **extra):
    args = {"source": "document", "collected_by": "u-officer"}
    args.update(extra)
    return store.set("party", "P1", attribute, value, **args)


def test_provenance_fields_are_stored(store):
    fact = _set(store, "legal_name", "Ada Farm LLC", as_of_date="2027-02-01", verification_status="documented")
    again = store.get("party", "P1", "legal_name")
    assert again == fact
    assert fact.value == "Ada Farm LLC"
    assert fact.as_of_date == "2027-02-01"
    assert fact.source == "document"
    assert fact.collected_by == "u-officer"
    assert fact.collected_at.startswith("2027-03-01T09:00")
    assert fact.verification_status == "documented"
    assert fact.superseded_at is None


def test_typed_value_round_trip(store):
    fact = _set(store, "gross_revenue_prior_fy", "1000.5")
    assert fact.value == Decimal("1000.50")


def test_change_closes_old_row_and_history_is_oldest_first(store, clock):
    _set(store, "legal_name", "Ada Farm LLC")
    clock.advance(days=1)
    new = _set(store, "legal_name", "Ada Farms LLC", change_reason="correction")
    history = store.history("party", "P1", "legal_name")
    assert [f.value for f in history] == ["Ada Farm LLC", "Ada Farms LLC"]
    assert history[0].superseded_at is not None
    assert history[0].changed_by == "u-officer"
    assert history[0].change_reason == "correction"
    assert history[1].superseded_at is None
    assert store.get("party", "P1", "legal_name") == new
    assert set(store.current("party", "P1")) == {"legal_name"}


def test_change_needs_reason(store):
    _set(store, "legal_name", "A")
    with pytest.raises(FactError):
        _set(store, "legal_name", "B")
    assert store.get("party", "P1", "legal_name").value == "A"


def test_equal_value_writes_nothing(store):
    first = _set(store, "legal_name", "A")
    second = _set(store, "legal_name", "A")
    assert second == first
    assert len(store.history("party", "P1", "legal_name")) == 1


def test_unknown_and_absent(store):
    assert store.get("party", "P1", "closely_held") is None
    fact = _set(store, "closely_held", "Unknown")
    assert fact.value == "Unknown"
    assert store.get("party", "P1", "closely_held").value == "Unknown"
    raw = store.conn.execute("SELECT value FROM fact WHERE attribute = 'closely_held'").fetchone()[0]
    assert raw == "Unknown"


def test_derived_attribute_refuses_staff_source(store):
    with pytest.raises(FactError) as info:
        store.set("application", "A1", "status", "Draft", source="staff_observed", collected_by="u-officer")
    assert "F-3" in info.value.spec_ids
    fact = store.set(
        "application",
        "A1",
        "trid_application_at",
        store.clock.now(),
        source="system_derived",
        collected_by="system",
    )
    assert fact.source == "system_derived"


def test_bad_inputs_are_refused(store):
    with pytest.raises(FactError):
        _set(store, "party_kind", "no_such_code")
    with pytest.raises(FactError):
        _set(store, "no_such_attribute", "x")
    with pytest.raises(FactError):
        _set(store, "gross_revenue_prior_fy", "abc")
    with pytest.raises(FactError):
        store.set("party", "NOPE", "legal_name", "x", source="document", collected_by="u")
    with pytest.raises(FactError):
        _set(store, "legal_name", "x", source="rumor")
    assert _set(store, "party_kind", "individual").value == "individual"


def test_restricted_entity_is_refused(store):
    args = ("monitoring_information", "M1")
    with pytest.raises(RestrictedError):
        store.set(*args, "sex", "x", source="applicant_stated", collected_by="u")
    with pytest.raises(RestrictedError):
        store.get(*args, "sex")
    with pytest.raises(RestrictedError):
        store.current(*args)
    with pytest.raises(RestrictedError):
        store.history(*args, "sex")
    assert store.get(*args, "sex", restricted_ok=True) is None
    assert store.current(*args, restricted_ok=True) == {}


def test_listeners_get_old_and_new(store):
    seen = []
    store.listeners.append(lambda old, new: seen.append((old, new)))
    first = _set(store, "legal_name", "A")
    second = _set(store, "legal_name", "B", change_reason="fix")
    _set(store, "legal_name", "B")
    assert seen[0] == (None, first)
    assert seen[1][0].value == "A"
    assert seen[1][0].superseded_at is not None
    assert seen[1][1] == second
    assert len(seen) == 2


def test_listener_error_keeps_the_fact(store):
    def broken(old, new):
        raise RuntimeError("listener failed")

    store.listeners.append(broken)
    with pytest.raises(RuntimeError):
        _set(store, "legal_name", "A")
    assert not store.conn.in_transaction
    assert store.get("party", "P1", "legal_name").value == "A"


def test_clock_time_is_used(store, clock):
    first = _set(store, "legal_name", "A")
    clock.advance(days=2)
    second = _set(store, "legal_name", "B", change_reason="r")
    assert second.collected_at > first.collected_at
    assert timedelta(days=2) == (
        __import__("datetime").datetime.fromisoformat(second.collected_at)
        - __import__("datetime").datetime.fromisoformat(first.collected_at)
    )
