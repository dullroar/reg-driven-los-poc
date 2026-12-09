"""IC-7: parameter changes are dual-approved, effective-dated and logged.

Requirement: "Parameter changes (Section 1) are dual-approved, effective-dated and logged."
Test: "Change a threshold: prior determinations keep their original parameter version."
"""

from datetime import timedelta
from decimal import Decimal

import pytest

from los.errors import ControlError
from los.reports.lineage import lineage
from los.rules import determinations
from los.rules.engine import run_rules

pytestmark = pytest.mark.spec("IC-7")

APPLICATION = "s05-app"
PARAMETER = "lending_limit_base"
OLD_BASE = Decimal("200000000.00")
NEW_BASE = Decimal("250000000.00")


def test_a_change_of_a_threshold_keeps_the_version_of_earlier_determinations(crt):
    rt = crt
    today = rt.clock.today()
    run_rules(rt, APPLICATION, by="u-uw1")
    before = determinations.current(rt.conn, "AR-15", APPLICATION)
    old_version = int(before.params_read[PARAMETER])
    assert before.outcome == "over_limit"

    # one user alone can not change the threshold
    change_id = rt.params.propose_change(PARAMETER, format(NEW_BASE, "f"), today, "u-admin", source="Board decision 7")
    with pytest.raises(ControlError):
        rt.params.approve_change(change_id, "u-admin")
    assert rt.params.get(PARAMETER, today)[1] == old_version

    # two users change it
    new_version = rt.params.approve_change(change_id, "u-comp")
    assert new_version != old_version
    assert rt.params.get(PARAMETER, today) == (NEW_BASE, new_version)

    # the earlier determination keeps its version and its limit
    kept = lineage(rt, before.determination_id)
    assert [(p.name, p.version, Decimal(p.value)) for p in kept.parameters if p.name == PARAMETER] == [
        (PARAMETER, str(old_version), OLD_BASE)
    ]

    # a new determination uses the new version
    run_rules(rt, APPLICATION, by="u-uw1")
    after = determinations.current(rt.conn, "AR-15", APPLICATION)
    assert after.determination_id != before.determination_id
    assert int(after.params_read[PARAMETER]) == new_version
    assert after.outcome == "within_limit"
    used = {p.name: p for p in lineage(rt, after.determination_id).parameters}
    assert used[PARAMETER].approved_by == "u-comp"
    # the old row is still there, closed the day before
    row = rt.conn.execute(
        "SELECT effective_to FROM parameter WHERE parameter_version_id = ?", (old_version,)
    ).fetchone()
    assert row["effective_to"] == (today - timedelta(days=1)).isoformat()


def test_a_change_is_effective_dated_and_logged(crt):
    rt = crt
    today = rt.clock.today()
    later = today + timedelta(days=30)
    change_id = rt.params.propose_change(PARAMETER, format(NEW_BASE, "f"), later, "u-admin", source="Board decision 7")
    new_version = rt.params.approve_change(change_id, "u-comp")
    assert rt.params.get(PARAMETER, today)[0] == OLD_BASE
    assert rt.params.get(PARAMETER, later) == (NEW_BASE, new_version)
    logged = rt.conn.execute(
        "SELECT status, proposed_by, approved_by FROM parameter_change WHERE change_id = ?", (change_id,)
    ).fetchone()
    assert (logged["status"], logged["proposed_by"], logged["approved_by"]) == ("approved", "u-admin", "u-comp")
