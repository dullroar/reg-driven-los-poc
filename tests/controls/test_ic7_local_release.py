"""A local IC-7 lending base needs an intact independent approval."""

from decimal import Decimal

from los.params import release_evidence
from los.rules import determinations
from los.rules.engine import run_rules


def test_approved_local_base_is_divergent_and_unapproved_change_holds(crt):
    rt = crt
    today = rt.clock.today()
    change = rt.params.propose_change("lending_limit_base", "250000000.00", today, "u-admin", source="Board decision 7")
    version = rt.params.approve_change(change, "u-comp")
    run_rules(rt, "s05-app", by="u-uw1")
    result = determinations.current(rt.conn, "AR-15", "s05-app")
    assert result.outcome == "within_limit"
    assert result.details["local_parameter_override"]["status"] == "local_unpublished"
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
