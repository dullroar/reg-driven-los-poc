"""A dated base does not turn a partial borrower file into portfolio proof."""

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace

from los.review import llim

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)
ORIGIN = datetime(2027, 3, 8, 12, tzinfo=UTC)


def sample(monkeypatch):
    value = SimpleNamespace(value=ORIGIN, fact_id=1, collected_at=ORIGIN.isoformat())
    base = SimpleNamespace(value=Decimal("200000000"), bundle_id="bundle", key="base", row_id="base-march")
    dated = SimpleNamespace(value="2027-02-28", bundle_id="bundle", key="date", row_id="base-date")

    def query(sql, args):
        return SimpleNamespace(
            fetchall=lambda: [{"id": "r"}] if "credit_request" in sql and "FROM loan" not in sql else [{"id": "l"}]
        )

    def select(conn, key, day, **kwargs):
        return dated if key.endswith("_as_of") else base

    monkeypatch.setattr(llim, "read_los_setting", select)
    monkeypatch.setattr(
        llim, "events_of", lambda *args: [SimpleNamespace(event_id=10, occurred_at=ORIGIN, recorded_at=ORIGIN)]
    )
    params = {"lending_limit_base": (base.value, 1), "lending_limit_base_as_of": (dated.value, 2)}
    rt = SimpleNamespace(
        conn=SimpleNamespace(execute=query),
        store=SimpleNamespace(get=lambda *args: value),
        params=SimpleNamespace(get=lambda name, day: params.get(name)),
    )
    return rt, base, dated, params


def mapped(rt):
    return llim.limit_case(rt, "a", "r", "ref-request", NOW, b"secret")


def test_matching_dated_base_keeps_exposure_unresolved(monkeypatch):
    rt, _, _, _ = sample(monkeypatch)
    case, evidence = mapped(rt)
    assert case["case"] == {
        "loan_date": "2027-03-08",
        "review_date": "2027-03-10",
        "limit_base_amount": Decimal("200000000"),
        "limit_base_as_of_date": "2027-02-28",
    }
    assert {e["field"] for e in evidence} == {
        "/loan_date",
        "/review_date",
        "/limit_base_amount",
        "/limit_base_as_of_date",
    }


def test_stale_date_and_conflicting_local_base_withheld(monkeypatch):
    rt, base, dated, params = sample(monkeypatch)
    dated.value = "2027-01-31"
    assert mapped(rt) is None
    dated.value = "2027-02-28"
    params["lending_limit_base"] = (base.value + 1, 1)
    assert mapped(rt) is None


def test_snapshot_wire_accepts_dated_base(seeded_rt, monkeypatch):
    from los.review.contract import _request, _wire
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, _, _, _ = sample(monkeypatch)
    mapper = llim.limit_case
    monkeypatch.setattr(llim, "limit_case", lambda rt, app, req, ref, now, key: mapper(fake, "a", "r", ref, now, key))
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    lock, docs, _ = _wire()
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


def test_real_release_and_recorded_loan_select_march_base(seeded_rt):
    from los.workflow.events import record_event

    now = seeded_rt.clock.now()
    seeded_rt.conn.execute(
        "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("llim-test-loan", "s01-cr-1", now.isoformat(), "u-officer"),
    )
    seeded_rt.store.set(
        "loan", "llim-test-loan", "consummated_at", now, source="staff_observed", collected_by="u-officer"
    )
    record_event(seeded_rt, "s01-app-1", "EV-16", by="u-officer", occurred_at=now)
    result = llim.limit_case(seeded_rt, "s01-app-1", "s01-cr-1", "ref-request", now, b"secret")
    assert result is not None
    assert result[0]["case"]["limit_base_as_of_date"] == "2027-02-28"


def test_approved_local_base_holds_joined_case(monkeypatch):
    from los import suite_data

    rt, base, _, params = sample(monkeypatch)
    params["lending_limit_base"] = (base.value + 1, 3)
    monkeypatch.setattr(
        suite_data,
        "select_approved_local_parameter",
        lambda *args, **kw: SimpleNamespace(status="local_unpublished", value=base.value + 1),
        raising=False,
    )
    assert mapped(rt) == ({"domain": "llim", "state": "stale", "reason": "stale"}, [])


def test_approved_local_base_is_held_on_sealed_wire(seeded_rt, monkeypatch):
    from los.review.contract import _request, _wire
    from los.review.snapshot import snapshot
    from los.workflow.events import record_event

    rt = seeded_rt
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    day = rt.clock.today()
    change = rt.params.propose_change("lending_limit_base", "250000000", day, "u-admin", source="Board decision 7")
    rt.params.approve_change(change, "u-comp")
    now = rt.clock.now()
    rt.conn.execute(
        "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("llim-approved-loan", "s01-cr-1", now.isoformat(), "u-officer"),
    )
    rt.store.set("loan", "llim-approved-loan", "consummated_at", now, source="staff_observed", collected_by="u-officer")
    record_event(rt, "s01-app-1", "EV-16", by="u-officer", occurred_at=now)
    case, evidence = llim.limit_case(rt, "s01-app-1", "s01-cr-1", "ref-request", now, b"secret")
    assert case == {"domain": "llim", "state": "stale", "reason": "stale"}
    assert evidence == []
    request = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner", as_of=now)
    assert next(item for item in request["cases"] if item["domain"] == "llim") == case
    assert not any(item["domain"] == "llim" for item in request["evidence"])
    lock, docs, _ = _wire()
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )
