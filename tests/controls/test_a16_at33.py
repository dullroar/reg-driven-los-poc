"""AT-33: the seeded decision needs an actual delegated decider."""

import pytest

from los.cli import main
from los.operations import open_session
from los.workflow.decision import decisions_without_delegation


@pytest.mark.spec("AT-33", "IC-1")
def test_at33_seeded_decision_without_decider_fails_and_valid_seed_passes(tmp_path):
    db = tmp_path / "seed.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    with open_session(db) as rt:
        assert decisions_without_delegation(rt) == []
        original = rt.store.get("credit_decision", "s07-dec-1", "decided_by")
        assert original.value == ["u-appr1"]
        rt.store.set(
            "credit_decision",
            "s07-dec-1",
            "decided_by",
            [],
            source="staff_observed",
            collected_by="test",
            change_reason="Exercise missing decider",
        )
        assert decisions_without_delegation(rt) == ["s07-dec-1"]
        assert rt.store.history("credit_decision", "s07-dec-1", "decided_by")[0].fact_id == original.fact_id
