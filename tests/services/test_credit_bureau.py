"""The simulated credit bureau (requirements 020, 171 and 172; decision D-3 of plan role-pilot)."""

import socket

import pytest

from los.errors import FactError
from los.services import credit_bureau, intake
from los.types import UNKNOWN

USER = "u1"


def applicant(rt, tax_id: str | None = "000-00-0720", kind: str = "individual") -> tuple[str, str]:
    app = intake.create_application(rt, by=USER, channel="in_person")
    facts = {"party_kind": kind}
    if tax_id is not None:
        facts["tax_id"] = tax_id
    return app, intake.add_party(rt, app, facts, "applicant", "primary", True, by=USER).party_id


def pull(rt, party_id: str, app: str, purpose: str = "credit_transaction") -> credit_bureau.PulledReport:
    return credit_bureau.pull_report(rt, party_id, application_id=app, permissible_purpose=purpose, by=USER)


def counts(rt) -> tuple[int, int]:
    return tuple(rt.conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("credit_report", "credit_score"))


def values(rt, entity: str, entity_id: str) -> dict:
    return {name: fact.value for name, fact in rt.store.current(entity, entity_id).items()}


@pytest.mark.parametrize(
    ("tax_id", "score"),
    [
        ("000-00-0720", 720),
        ("000000720", 720),
        ("000-00-0300", 300),
        ("000-00-0850", 850),
        ("000-00-0001", 301),  # 001 is out of the range: 300 + (0001 modulo 551)
        ("000-00-0299", 599),  # 300 + 299
        ("000-00-0851", 600),  # 300 + (851 modulo 551)
        ("000-00-9999", 381),  # 300 + (9999 modulo 551)
    ],
)
def test_the_score_comes_from_the_tax_id(rt, tax_id, score):
    result = credit_bureau.score_tax_id(tax_id, rt.reference_dir)
    assert result.score == score
    assert credit_bureau.score_tax_id(tax_id, rt.reference_dir) == result


@pytest.mark.parametrize("tax_id", ["", "Unknown", "12-3"])
def test_a_tax_id_with_too_few_digits_is_refused(rt, tax_id):
    with pytest.raises(FactError):
        credit_bureau.score_tax_id(tax_id, rt.reference_dir)


def test_the_factor_table_covers_each_score(rt):
    factors = credit_bureau.load_factors(rt.reference_dir)
    assert len({f.code for f in factors}) >= 8
    assert len({(f.code, f.text) for f in factors}) == len({f.code for f in factors}) == len({f.text for f in factors})
    for score in range(300, 851):
        found = credit_bureau.factors_for(score, factors)
        assert len(found) == (4 if score < 740 else 2), score


@pytest.mark.spec("020", "171", "172")
def test_a_pull_records_one_report_and_one_score(rt):
    app, party_id = applicant(rt)
    pulled = pull(rt, party_id, app)
    assert counts(rt) == (1, 1)
    report = values(rt, "credit_report", pulled.credit_report_id)
    assert report == {
        "cra_name": "Dewey, Scorem & Howe Credit Bureau",
        "cra_address": "1 Algorithm Way, Nowhere, IA 50000",
        "cra_phone": "515-555-0100",
        "pulled_at": rt.clock.now(),
        "permissible_purpose": "credit_transaction",
        "used_in_decision": UNKNOWN,
        "used_in_pricing": UNKNOWN,
    }
    score = values(rt, "credit_score", pulled.credit_score_id)
    factors = credit_bureau.score_tax_id("000-00-0720", rt.reference_dir).factors
    assert score == {
        "score": 720,
        "model_name": "DSH Score",
        "model_version": "1.0",
        "score_date": rt.clock.today(),
        "range_low": 300,
        "range_high": 850,
        "key_factors": [f.text for f in factors],
    }
    for entity, entity_id in (("credit_report", pulled.credit_report_id), ("credit_score", pulled.credit_score_id)):
        assert {f.source for f in rt.store.current(entity, entity_id).values()} == {"third_party"}


@pytest.mark.spec("020")
def test_a_second_pull_gives_the_same_score_and_a_new_report(rt):
    app, party_id = applicant(rt)
    first, second = pull(rt, party_id, app), pull(rt, party_id, app)
    assert first.credit_report_id != second.credit_report_id
    assert [values(rt, "credit_score", p.credit_score_id)["score"] for p in (first, second)] == [720, 720]


@pytest.mark.parametrize(("tax_id", "kind"), [("000-00-0720", "legal_entity"), (None, "individual")])
def test_a_party_that_the_bureau_cannot_score_is_refused(rt, tax_id, kind):
    app, party_id = applicant(rt, tax_id, kind)
    with pytest.raises(FactError):
        pull(rt, party_id, app)
    assert counts(rt) == (0, 0)


def test_a_party_that_is_not_on_the_application_is_refused(rt):
    _, party_id = applicant(rt)
    other, _ = applicant(rt)
    with pytest.raises(FactError):
        pull(rt, party_id, other)
    assert counts(rt) == (0, 0)


def test_a_refused_purpose_writes_nothing(rt):
    app, party_id = applicant(rt)
    with pytest.raises(FactError):
        pull(rt, party_id, app, purpose="curiosity")
    assert counts(rt) == (0, 0)


def test_no_call_leaves_the_computer(rt, monkeypatch):
    app, party_id = applicant(rt)

    def refuse(*args, **kwargs):
        raise AssertionError("the simulator opened a network connection")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    pull(rt, party_id, app)
