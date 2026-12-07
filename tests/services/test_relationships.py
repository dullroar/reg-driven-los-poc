"""The service that records a relationship between two parties (requirement 006, SYS-D06)."""

import pytest

from los.errors import FactError
from los.services import intake
from los.services.relationships import add_relationship

USER = "u1"

pytestmark = pytest.mark.spec("006")


def party(rt) -> str:
    app = intake.create_application(rt, by=USER, channel="in_person")
    return intake.add_party(rt, app, {"party_kind": "individual"}, "applicant", "primary", True, by=USER).party_id


def count(rt) -> int:
    return rt.conn.execute("SELECT count(*) FROM party_relationship").fetchone()[0]


def test_the_row_is_directed_and_the_facts_have_a_source(rt):
    first, second = party(rt), party(rt)
    row_id = add_relationship(rt, first, second, {"relationship_type": "owns"}, by=USER, source="document")
    row = rt.conn.execute(
        "SELECT from_party_id, to_party_id FROM party_relationship WHERE id = ?", (row_id,)
    ).fetchone()
    assert (row["from_party_id"], row["to_party_id"]) == (first, second)
    fact = rt.store.get("party_relationship", row_id, "relationship_type")
    assert (fact.value, fact.source, fact.collected_by) == ("owns", "document", USER)


def test_the_rules_run_for_the_applications_of_both_parties(rt, monkeypatch):
    first, second = party(rt), party(rt)
    ran = []
    monkeypatch.setattr("los.services.relationships.run_rules", lambda rt, app, *, by: ran.append(app))
    add_relationship(rt, first, second, {"relationship_type": "spouse_of"}, by=USER)
    expected = [row[0] for row in rt.conn.execute("SELECT application_id FROM application_party ORDER BY 1")]
    assert ran == expected


@pytest.mark.parametrize(
    "values",
    [{}, {"relationship_type": "friend_of"}, {"ownership_pct": "0.5"}],
)
def test_a_refused_value_writes_nothing(rt, values):
    first, second = party(rt), party(rt)
    with pytest.raises(FactError):
        add_relationship(rt, first, second, values, by=USER)
    assert count(rt) == 0


def test_the_two_parties_must_exist_and_differ(rt):
    first = party(rt)
    values = {"relationship_type": "owns"}
    for from_party, to_party in ((first, first), (first, "nobody"), ("nobody", first)):
        with pytest.raises(FactError):
            add_relationship(rt, from_party, to_party, values, by=USER)
    assert count(rt) == 0
