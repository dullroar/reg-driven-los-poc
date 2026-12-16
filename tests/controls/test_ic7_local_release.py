"""A local IC-7 lending base needs an intact independent approval."""

from datetime import timedelta
from decimal import Decimal

from los.params import release_evidence
from los.rules import determinations
from los.rules.engine import run_rules


def test_approved_local_base_is_divergent_and_unapproved_change_holds(crt):
    rt = crt
    rt.clock.set(rt.clock.now() + timedelta(days=2))
    today = rt.clock.today()
    change = rt.params.propose_change("lending_limit_base", "250000000.00", today, "u-admin", source="Board decision 7")
    version = rt.params.approve_change(change, "u-comp")
    run_rules(rt, "s05-app", by="u-uw1")
    result = determinations.current(rt.conn, "AR-15", "s05-app")
    assert result.outcome == "within_limit"
    assert result.details["local_parameter_override"]["status"] == "local_unpublished"
    assert result.details["local_parameter_override"]["comparison"] == "divergent"
    review = result.details["d16_review"]
    assert review["status"] == "review_required"
    assert set(review["missing_facts"]) >= {
        "application:s05-app:signed_finance_reconciliation",
        "application:s05-app:unique_portfolio_evidence",
        "application:s05-app:exclusion_analysis",
    }
    assert Decimal(result.details["local_parameter_override"]["local_base"]) == Decimal("250000000")
    assert (
        release_evidence(
            rt.conn, [{"name": "lending_limit_base", "as_of": today.isoformat(), "version": str(version)}]
        )[1]
        == "divergent"
    )
    rt.conn.execute("UPDATE parameter_change SET status='proposed' WHERE change_id=?", (change,))
    run_rules(rt, "s05-app", by="u-uw1")
    result = determinations.current(rt.conn, "AR-15", "s05-app")
    assert result.outcome == "indeterminate"
    assert "application:s05-app:portfolio_reconciliation" in result.missing_facts


def test_synthetic_promotion_matches_version_and_retains_divergent_history(crt, tmp_path, monkeypatch):
    import json

    from los import params

    rt = crt
    day = rt.clock.today()
    change = rt.params.propose_change("lending_limit_base", "250000000.00", day, "u-admin", source="Board decision 7")
    version = rt.params.approve_change(change, "u-comp")
    run_rules(rt, "s05-app", by="u-uw1")
    old = determinations.current(rt.conn, "AR-15", "s05-app")
    history = tuple(
        rt.conn.execute(
            "SELECT bundle_id, status, reads_json FROM rdd_determination_history WHERE determination_id=?",
            (old.determination_id,),
        ).fetchone()
    )
    assert history[1] == "divergent"
    original = rt.conn.execute(
        "SELECT parameters_json, lock_json FROM rdd_release JOIN rdd_binding USING(bundle_id)"
    ).fetchone()
    projection = json.loads(original[0])
    local = dict(rt.conn.execute("SELECT * FROM parameter WHERE parameter_version_id=?", (version,)).fetchone())
    projection["parameters"] = [r for r in projection["parameters"] if r["parameter"] != "lending_limit_base"]
    projection["parameters"].append(local)
    lock = json.loads(original[1])
    lock["bundle_id"] = "synthetic-promoted-release"
    root = tmp_path / "checkout"
    root.mkdir()
    (root / "suite.lock.json").write_text(json.dumps(lock))
    monkeypatch.setattr(params, "__file__", str(root / "src/los/params.py"))
    rt.conn.execute(
        "INSERT INTO rdd_release VALUES (?, ?, ?)", (lock["bundle_id"], json.dumps(lock), json.dumps(projection))
    )
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (lock["bundle_id"],))
    read = [{"name": "lending_limit_base", "as_of": day.isoformat(), "version": str(version)}]
    assert rt.params.get("lending_limit_base", day)[1] == version
    assert release_evidence(rt.conn, read)[1] == "matched"
    assert (
        tuple(
            rt.conn.execute(
                "SELECT bundle_id, status, reads_json FROM rdd_determination_history WHERE determination_id=?",
                (old.determination_id,),
            ).fetchone()
        )
        == history
    )
