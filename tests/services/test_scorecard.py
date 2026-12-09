"""The scorecard: a recommendation for a small loan (decisions D-4 and P-15). A recommendation is not a decision."""

from datetime import date
from decimal import Decimal

import pytest

from los.services import credit_bureau, scorecard
from los.services.scorecard import Borrower, Limits

LIMITS = Limits(enabled=True, max_amount=Decimal("250000.00"), approve_min_score=720, refer_min_score=660)
AMOUNT = Decimal("200000.00")
APP = "APP1"
BY = "setup"


def person(score, party_id="P1", **more):
    return Borrower(party_id=party_id, individual=True, score=score, **more)


@pytest.mark.parametrize(
    ("score", "result"),
    [(850, "approve"), (720, "approve"), (719, "refer"), (660, "refer"), (659, "decline"), (300, "decline")],
)
def test_the_score_gives_the_recommendation(score, result):
    found = scorecard.recommend(AMOUNT, [person(score)], LIMITS)
    assert found.result == result
    assert found.reason.endswith(".")


def test_the_lowest_score_of_the_borrowers_decides():
    found = scorecard.recommend(AMOUNT, [person(800), person(650, "P2")], LIMITS)
    assert (found.result, found.deciding.party_id) == ("decline", "P2")


def test_the_limit_itself_is_scored():
    assert scorecard.recommend(Decimal("250000.00"), [person(800)], LIMITS).result == "approve"


@pytest.mark.parametrize(
    ("amount", "borrowers", "limits"),
    [
        (AMOUNT, [person(800)], Limits(False, LIMITS.max_amount, 720, 660)),
        (AMOUNT, [person(800)], None),
        (Decimal("250000.01"), [person(800)], LIMITS),
        (None, [person(800)], LIMITS),
        (AMOUNT, [], LIMITS),
        (AMOUNT, [person(800), Borrower(party_id="P2", individual=False, score=None)], LIMITS),
        (AMOUNT, [person(800), person(None, "P2")], LIMITS),
    ],
    ids=["off", "no_parameters", "over_the_limit", "no_amount", "no_borrower", "legal_entity", "no_score"],
)
def test_a_request_that_the_scorecard_can_not_judge_is_not_scored(amount, borrowers, limits):
    found = scorecard.recommend(amount, borrowers, limits)
    assert (found.result, found.deciding) == ("not_scored", None)
    assert found.reason.endswith(".")


@pytest.mark.spec("023")
def test_each_key_factor_of_the_bureau_becomes_a_specific_denial_reason(rt):
    factors = credit_bureau.load_factors(rt.reference_dir)
    for factor in factors:
        codes = scorecard.denial_reasons([factor.text], rt.reference_dir)
        assert len(codes) == 1, factor.code
        assert rt.catalog.has_code("DenialReason", codes[0]), factor.code
    two = [factors[0].text, "A text that the bureau did not make", factors[1].text, factors[0].text]
    assert scorecard.denial_reasons(two, rt.reference_dir) == ["delinquency", "collection_or_public_record"]


def row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), BY]
    rt.conn.execute(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})", values)


def fact(rt, entity, entity_id, attribute, value, source="applicant_stated"):
    rt.store.set(entity, entity_id, attribute, value, source=source, collected_by=BY, change_reason="setup")


def borrower(rt, party_id, tax_id, role="applicant"):
    row(rt, "party", party_id)
    row(rt, "application_party", f"AP-{party_id}", application_id=APP, party_id=party_id)
    fact(rt, "application_party", f"AP-{party_id}", "role", role)
    fact(rt, "party", party_id, "party_kind", "individual")
    fact(rt, "party", party_id, "tax_id", tax_id)


def pull(rt, party_id):
    return credit_bureau.pull_report(rt, party_id, application_id=APP, permissible_purpose="credit_transaction", by=BY)


@pytest.fixture
def srt(rt):
    row(rt, "application", APP)
    row(rt, "credit_request", "CR1", application_id=APP)
    fact(rt, "credit_request", "CR1", "requested_amount", Decimal("150000.00"))
    borrower(rt, "P1", "000-00-0780")
    borrower(rt, "P2", "000-00-0640", "co_borrower")
    return rt


def test_the_evaluation_reads_the_borrowers_the_reports_and_the_parameters(srt):
    first, second = pull(srt, "P1"), pull(srt, "P2")
    found = scorecard.evaluate(srt, APP)
    assert found.recommendation.result == "decline"
    assert found.amount == Decimal("150000.00")
    assert found.limits == LIMITS
    assert [(b.party_id, b.score, b.credit_report_id) for b in found.borrowers] == [
        ("P1", 780, first.credit_report_id),
        ("P2", 640, second.credit_report_id),
    ]
    assert [b.credit_score_id for b in found.borrowers] == [first.credit_score_id, second.credit_score_id]
    assert found.denial_reasons == ("recent_delinquency", "high_revolving_use", "many_balances", "recent_inquiries")


def test_a_party_that_is_not_a_borrower_has_no_effect(srt):
    borrower(srt, "P3", "000-00-0300", "guarantor")
    pull(srt, "P1")
    pull(srt, "P2")
    assert [b.party_id for b in scorecard.evaluate(srt, APP).borrowers] == ["P1", "P2"]


def test_a_score_of_another_model_is_not_a_score_of_the_scorecard(srt):
    pull(srt, "P1")
    row(srt, "credit_report", "R9", party_id="P2")
    row(srt, "credit_score", "S9", credit_report_id="R9")
    fact(srt, "credit_score", "S9", "score", 800, source="third_party")
    fact(srt, "credit_score", "S9", "model_name", "Another Model", source="third_party")
    fact(srt, "credit_score", "S9", "score_date", date(2027, 3, 1), source="third_party")
    assert scorecard.evaluate(srt, APP).recommendation.result == "not_scored"


def test_the_amounts_of_all_the_requests_count_against_the_limit(srt):
    pull(srt, "P1")
    pull(srt, "P2")
    row(srt, "credit_request", "CR2", application_id=APP)
    assert scorecard.evaluate(srt, APP).recommendation.result == "not_scored"  # CR2 has no amount
    fact(srt, "credit_request", "CR2", "requested_amount", Decimal("100000.01"))
    found = scorecard.evaluate(srt, APP)
    assert (found.recommendation.result, found.amount) == ("not_scored", Decimal("250000.01"))
    assert found.denial_reasons == ()


def test_a_larger_amount_of_a_decision_counts_against_the_limit(srt):
    pull(srt, "P1")
    pull(srt, "P2")
    found = scorecard.evaluate(srt, APP, amounts={"CR1": Decimal("300000.00")})
    assert found.recommendation.result == "not_scored"
