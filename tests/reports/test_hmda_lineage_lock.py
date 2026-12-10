"""A new HMDA lock needs a structurally valid captured lineage manifest."""

import pytest

from los.workflow.gates.g08 import _valid_lineage


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "not json",
        "{}",
        "[]",
        '{"a": 1}',
        '{"a": [1]}',
        '{"a": [{"kind": "fact"}]}',
        '{"a": [{"kind": "fact", "id": false}]}',
    ],
)
def test_hmda_lineage_lock_rejects_incomplete_manifest(value):
    assert not _valid_lineage(value, {"amount": "5"})


def test_hmda_lineage_lock_requires_sources_for_each_stored_field():
    text = '{"amount": [{"kind": "fact", "id": 5}], "missing": []}'
    assert _valid_lineage(text, {"amount": "5"})
    assert not _valid_lineage(text, {"amount": "5", "missing": None})
    assert not _valid_lineage('{"foo": []}', {"amount": "5"})
    assert not _valid_lineage(text, {"fig_values": {"1": []}})
    assert not _valid_lineage(text, {"monitoring": []})


def test_hmda_lineage_missing_blocks_new_lock_until_rebuilt(hrt):  # noqa: F811
    from los.reports import hmda
    from los.workflow.gates.g08 import register_lock_gate

    hmda.build_quarter(hrt, "2027Q1", by="u-compliance", user_roles=["compliance"])
    assert register_lock_gate(hrt, "", quarter="2027Q1").passed
    hrt.conn.execute('UPDATE hmda_register_row SET "row" = ? WHERE quarter = ?', ("[]", "2027Q1"))
    assert any(item.code == "G08_LINEAGE_MISSING" for item in register_lock_gate(hrt, "", quarter="2027Q1").blockers)
    hmda.build_quarter(hrt, "2027Q1", by="u-compliance", user_roles=["compliance"])
    assert register_lock_gate(hrt, "", quarter="2027Q1").passed
    hrt.conn.execute(
        "UPDATE hmda_register_lineage SET sources = ? WHERE quarter = ?",
        ('{"foo": []}', "2027Q1"),
    )
    assert any(item.code == "G08_LINEAGE_MISSING" for item in register_lock_gate(hrt, "", quarter="2027Q1").blockers)
    hmda.build_quarter(hrt, "2027Q1", by="u-compliance", user_roles=["compliance"])
    assert register_lock_gate(hrt, "", quarter="2027Q1").passed
    hrt.conn.execute("DELETE FROM hmda_register_lineage WHERE quarter = ?", ("2027Q1",))
    result = register_lock_gate(hrt, "", quarter="2027Q1")
    assert any(
        item.code == "G08_LINEAGE_MISSING" and "Build the register again" in item.text for item in result.blockers
    )
    hmda.build_quarter(hrt, "2027Q1", by="u-compliance", user_roles=["compliance"])
    assert register_lock_gate(hrt, "", quarter="2027Q1").passed


def test_hmda_legacy_lineage_does_not_ask_to_rebuild_a_locked_quarter(hrt):  # noqa: F811
    from los.reports import hmda
    from los.workflow.gates.g08 import register_lock_gate

    hmda.build_quarter(hrt, "2027Q1", by="u-compliance", user_roles=["compliance"])
    hrt.conn.execute("DELETE FROM hmda_register_lineage WHERE quarter = '2027Q1'")
    hrt.conn.execute(
        "INSERT INTO hmda_quarter_lock VALUES ('2027Q1', ?, 'u-compliance')", (hrt.clock.now().isoformat(),)
    )
    assert [b.code for b in register_lock_gate(hrt, "", quarter="2027Q1").blockers] == ["G08_ALREADY_LOCKED"]


from tests.reports.test_reports import hrt  # noqa: E402, F401
