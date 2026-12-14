import csv
import json
import shutil
from datetime import date, timedelta

import pytest

from los.errors import ControlError
from los.params import load_parameters, release_evidence
from los.rules.base import RuleContext
from los.rules.sources import DatabaseSource
from tests.conftest import REFERENCE_DIR


def test_dated_reads_and_local_approval_survive_reload(rt):
    name = "prompt_decision_notice_days"
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), date(2027, 3, 1))
    assert ctx.param(name) == 30
    change = rt.params.propose_change(name, "25", "2027-04-01", "a", source="Board decision")
    with pytest.raises(ControlError):
        rt.params.approve_change(change, "a")
    version = rt.params.approve_change(change, "b")
    child = ctx.dated(date(2027, 4, 1))
    assert child.param(name) == 25
    assert [r["as_of"] for r in ctx.parameter_reads] == ["2027-03-01", "2027-04-01"]
    assert release_evidence(rt.conn, ctx.parameter_reads)[1] == "divergent"
    load_parameters(rt.conn, REFERENCE_DIR)
    assert rt.params.get(name, "2027-04-01") == (25, version)


def test_unknown_checkout_does_not_claim_match(rt, monkeypatch, tmp_path):
    from los import params

    monkeypatch.setattr(params, "__file__", str(tmp_path / "src" / "los" / "params.py"))
    assert release_evidence(rt.conn, [])[1] == "unavailable"


def test_promote_and_restore_binding_without_replacing_approved_value(conn, catalog, clock, monkeypatch, tmp_path):
    from los import params, suite_data
    from los.rules import determinations
    from los.rules.base import Result

    root = tmp_path / "checkout"
    reference = root / "data" / "reference"
    shutil.copytree(REFERENCE_DIR / "parameters", reference / "parameters")
    shutil.copy(REFERENCE_DIR / "annual_tables.csv", reference)
    shutil.copy(REFERENCE_DIR / "territory.csv", reference)
    monkeypatch.setattr(params, "__file__", str(root / "src" / "los" / "params.py"))
    monkeypatch.setattr(suite_data, "project_reference", lambda root: None)
    lock = {"bundle_id": "release-a"}
    monkeypatch.setattr(suite_data, "verify_release", lambda root: lock.copy())

    def bind():
        (root / "suite.lock.json").write_text(json.dumps(lock))
        load_parameters(conn, reference)

    bind()
    p = params.Params(conn, clock)
    name = "prompt_decision_notice_days"
    context = RuleContext(DatabaseSource(conn, catalog, p), date(2027, 3, 1))
    assert context.param(name) == 30
    identifier = determinations.store(conn, "AR-01", "old", Result("consumer"), context, clock)
    old_evidence = tuple(
        conn.execute(
            "SELECT bundle_id, status, reads_json FROM rdd_determination_history WHERE determination_id = ?",
            (identifier,),
        ).fetchone()
    )
    change = p.propose_change(name, "25", "2027-04-01", "a", source="Board decision")
    version = p.approve_change(change, "b")
    read = [{"name": name, "as_of": "2027-04-01", "version": str(version)}]
    assert release_evidence(conn, read)[1] == "divergent"
    target = next(path for path in (reference / "parameters").glob("*.csv") if name in path.read_text())
    original = target.read_text()
    with target.open(newline="") as handle:
        reader = csv.DictReader(handle)
        rows, fields = list(reader), reader.fieldnames
    prior = next(row for row in rows if row["parameter"] == name)
    promoted = {**prior, "value": "25", "effective_from": "2027-04-01", "effective_to": ""}
    prior["effective_to"] = "2027-03-31"
    rows.append(promoted)
    with target.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    lock["bundle_id"] = "release-b"
    bind()
    assert p.get(name, "2027-04-01") == (25, version)
    assert release_evidence(conn, read)[1] == "matched"
    assert (
        tuple(
            conn.execute(
                "SELECT bundle_id, status, reads_json FROM rdd_determination_history WHERE determination_id = ?",
                (identifier,),
            ).fetchone()
        )
        == old_evidence
    )
    assert old_evidence[0] == "release-a"
    target.write_text(original)
    lock["bundle_id"] = "release-a"
    bind()
    assert p.get(name, "2027-04-01") == (25, version)
    assert release_evidence(conn, read)[1] == "divergent"


def test_rule_engine_refreshes_on_release_change(rt, monkeypatch, tmp_path):
    from los import params
    from los.rules import determinations
    from los.rules.engine import run_rules

    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', 'now', 'u')")
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('C', 'A', 'now', 'u')"
    )
    run_rules(rt, "A", only=("AR-01", "C"))
    first = determinations.current(rt.conn, "AR-01", "C").determination_id
    assert run_rules(rt, "A", only=("AR-01", "C")) == []
    original = rt.conn.execute("SELECT lock_json, parameters_json FROM rdd_release").fetchone()
    new_lock = json.loads(original[0])
    new_lock["bundle_id"] = "synthetic-release"
    rt.conn.execute(
        "INSERT INTO rdd_release VALUES (?, ?, ?)",
        (new_lock["bundle_id"], json.dumps(new_lock), original[1]),
    )
    rt.conn.execute("UPDATE rdd_binding SET bundle_id = ?", (new_lock["bundle_id"],))
    root = tmp_path / "checkout"
    root.mkdir()
    (root / "suite.lock.json").write_text(json.dumps(new_lock))
    monkeypatch.setattr(params, "__file__", str(root / "src" / "los" / "params.py"))
    assert run_rules(rt, "A", only=("AR-01", "C"))
    second = determinations.current(rt.conn, "AR-01", "C").determination_id
    assert second != first
    assert run_rules(rt, "A", only=("AR-01", "C")) == []


def test_rule_engine_ignores_date_only_but_detects_hidden_version(rt, monkeypatch):
    from dataclasses import replace

    from los.rules.base import RULES, Result
    from los.rules.engine import run_rules

    name = "prompt_decision_notice_days"
    prior = rt.params.propose_change(name, "31", "2026-02-01", "a", source="Board decision")
    rt.params.approve_change(prior, "b")
    change = rt.params.propose_change(name, "25", "2027-04-01", "a", source="Board decision")
    rt.params.approve_change(change, "b")
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', 'now', 'u')")
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('C', 'A', 'now', 'u')"
    )

    def rule(context, subject):
        context.param(name)
        context.dated(context.as_of + timedelta(days=30)).param(name)
        return Result("consumer")

    monkeypatch.setitem(RULES, "AR-01", replace(RULES["AR-01"], function=rule))
    rt.clock.advance(days=-1)
    assert run_rules(rt, "A", only=("AR-01", "C"))
    before = rt.conn.execute(
        "SELECT d.params_read, h.status FROM determination d JOIN rdd_determination_history h USING (determination_id) "
        "WHERE d.superseded_at IS NULL"
    ).fetchone()
    rt.clock.advance(days=1)
    assert run_rules(rt, "A", only=("AR-01", "C")) == []
    rt.clock.advance(days=1)
    assert run_rules(rt, "A", only=("AR-01", "C"))
    after = rt.conn.execute(
        "SELECT d.params_read, h.status FROM determination d JOIN rdd_determination_history h USING (determination_id) "
        "WHERE d.superseded_at IS NULL"
    ).fetchone()
    assert tuple(before) == tuple(after)
    assert before["status"] == "divergent"
