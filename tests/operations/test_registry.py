"""The registry with no HTTP: `call_operation` over a runtime that holds the seed."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

import pytest

from los.errors import ControlError, FactError, RestrictedError, WorkflowError
from los.operations import GateBlocked, NotFound, all_operations, call_operation, operation, parse_body, to_json
from los.operations.registry import REGISTRY, BadRequest


@pytest.fixture
def ops():
    """Register small test operations; remove them after the test."""
    all_operations()  # load the real modules first, so that the clean-up removes only the test operations
    before = set(REGISTRY)

    @operation(
        "t.echo", "POST", "/t/echo", summary="echo", roles=("administrator",), body={"amount": "Money", "note": "Text?"}
    )
    def echo(call):
        return {"amount": call.body["amount"], "has_note": "note" in call.body}

    @operation("t.open", "GET", "/t/open", summary="open", public=True)
    def open_one(call):
        return {"user": call.user}

    @operation("t.boom", "GET", "/t/boom/{kind}", summary="boom")
    def boom(call):
        kind = call.path["kind"]
        raise {
            "fact": FactError("bad value"),
            "workflow": WorkflowError("not allowed"),
            "control": ControlError("no authority", spec_ids=("IC-2",)),
            "restricted": RestrictedError("refused"),
            "notfound": NotFound("gone"),
            "gate": GateBlocked(Blockers()),
            "bad": BadRequest("odd", {"x": "odd"}),
        }[kind]

    yield
    for name in set(REGISTRY) - before:
        del REGISTRY[name]


@dataclass
class Item:
    code: str
    text: str
    spec_id: str


@dataclass
class Blockers:
    blockers: tuple = (Item("c1", "blocked", "AR-05"),)


def call(seeded_rt, user, name, **kw):
    return call_operation(seeded_rt, user, name, **kw)


def test_unknown_name_is_404(seeded_rt, ops):
    assert call(seeded_rt, "u-admin", "t.nothing").status == 404


def test_no_user_is_401_and_unknown_user_is_401(seeded_rt, ops):
    assert call(seeded_rt, None, "t.echo", body={"amount": "1.00"}).status == 401
    assert call(seeded_rt, "ghost", "t.echo", body={"amount": "1.00"}).data["error"]["code"] == "no_user"


def test_wrong_role_is_403(seeded_rt, ops):
    outcome = call(seeded_rt, "u-officer", "t.echo", body={"amount": "1.00"})
    assert (outcome.status, outcome.data["error"]["code"]) == (403, "role")


def test_public_operation_works_with_no_user(seeded_rt, ops):
    outcome = call(seeded_rt, None, "t.open")
    assert outcome.ok
    assert outcome.data == {"user": None}


def test_body_checks(seeded_rt, ops):
    unknown = call(seeded_rt, "u-admin", "t.echo", body={"amount": "1.00", "extra": "x"})
    assert unknown.status == 400
    assert "extra" in unknown.data["error"]["fields"]
    missing = call(seeded_rt, "u-admin", "t.echo", body={})
    assert missing.status == 400
    assert "amount" in missing.data["error"]["fields"]
    with pytest.raises(BadRequest):
        parse_body('{"amount": 1250.5}')
    with pytest.raises(BadRequest):
        parse_body('{"a": {"b": [1.5]}}')
    with pytest.raises(BadRequest):
        parse_body("[1]")
    assert parse_body('{"n": 3}') == {"n": 3}


def test_money_text_becomes_decimal(seeded_rt, ops):
    outcome = call(seeded_rt, "u-admin", "t.echo", body={"amount": "1250.5"})
    assert outcome.ok
    assert outcome.data["amount"] == "1250.50"
    assert outcome.data["has_note"] is False


def test_bad_money_is_422(seeded_rt, ops):
    outcome = call(seeded_rt, "u-admin", "t.echo", body={"amount": "twelve"})
    assert (outcome.status, outcome.data["error"]["code"]) == (422, "invalid_fact")
    assert "amount" in outcome.data["error"]["fields"]


@pytest.mark.parametrize(
    ("kind", "status", "code"),
    [
        ("fact", 422, "invalid_fact"),
        ("workflow", 409, "workflow"),
        ("control", 403, "control"),
        ("restricted", 403, "restricted"),
        ("notfound", 404, "not_found"),
        ("gate", 409, "gate_blocked"),
        ("bad", 400, "bad_request"),
    ],
)
def test_error_table(seeded_rt, ops, kind, status, code):
    outcome = call(seeded_rt, "u-admin", "t.boom", path={"kind": kind})
    assert (outcome.status, outcome.data["error"]["code"]) == (status, code)
    if kind == "control":
        assert outcome.data["error"]["spec_ids"] == ["IC-2"]
    if kind == "gate":
        assert outcome.data["error"]["blockers"] == [{"code": "c1", "text": "blocked", "spec_id": "AR-05"}]


def test_a_program_fault_is_not_caught(seeded_rt, ops):
    @operation("t.fault", "GET", "/t/fault", summary="fault", public=True)
    def fault(call):
        raise ZeroDivisionError("fault")

    with pytest.raises(ZeroDivisionError):
        call(seeded_rt, None, "t.fault")
    del REGISTRY["t.fault"]


def test_to_json():
    @dataclass
    class Box:
        amount: Decimal
        day: date

    assert to_json(Decimal("1250.50")) == "1250.50"
    assert to_json(date(2027, 3, 1)) == "2027-03-01"
    assert to_json(datetime(2027, 3, 1, 9, 0)) == "2027-03-01T09:00:00"
    assert to_json(Box(Decimal("2.00"), date(2027, 1, 2))) == {"amount": "2.00", "day": "2027-01-02"}
    assert to_json({"b", "a"}) == ["a", "b"]
    assert to_json(frozenset({3, 1})) == [1, 3]


def test_discovery_runs_once_and_live_registration_remains(seeded_rt, monkeypatch):
    from los.operations import registry

    real_scan = registry.pkgutil.iter_modules
    scans = []

    def scan(path):
        scans.append(1)
        return real_scan(path)

    monkeypatch.setattr(registry.pkgutil, "iter_modules", scan)
    monkeypatch.setattr(registry, "_MODULES_LOADED", False)
    all_operations()
    all_operations()

    @operation("t.dynamic", "GET", "/t/dynamic", summary="dynamic", public=True)
    def dynamic(call):
        return {"value": 1}

    try:
        assert call(seeded_rt, None, "t.dynamic").data == {"value": 1}
        assert call(seeded_rt, None, "t.absent").status == 404
        assert len(scans) == 1
    finally:
        del REGISTRY["t.dynamic"]
