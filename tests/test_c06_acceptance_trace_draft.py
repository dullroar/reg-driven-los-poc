"""Bounded pure acceptance oracles; these inputs are not authenticated product records."""

import pytest

from tests.calc.test_mla_openend import card, decide
from tests.test_mla_disclosure_pure_private import AT, assess, oral, phone, stamp, written
from tests.workflow.test_mla_terms_oracles import assess as assess_terms
from tests.workflow.test_mla_terms_oracles import complete


@pytest.mark.spec("AT-58")
def test_mla_at58_pure_separate_term_restrictions_and_exceptions():
    result = assess_terms(complete(mandatory_arbitration=True, prepayment_penalty=True, account_access="remote_check"))
    assert set(result.violations) == {"232.8(c)", "232.8(e)", "232.8(h)"}
    valid = assess_terms(
        complete(account_access="eft", mapr_within_limit=True, other_law_permits=True, eft_is_repayment=True)
    )
    assert not valid.violations and not valid.review
    unknown = assess_terms(
        complete(account_access="eft", mapr_within_limit=True, other_law_permits=None, eft_is_repayment=True)
    )
    assert "232.8(e)" in unknown.review


@pytest.mark.spec("AT-59")
def test_mla_at59_pure_timing_recipient_and_tollfree_no_call():
    assert assess("R", "P", "T1", AT, [written(), oral()]).status == "met"
    assert assess("R", "P", "T1", AT, [written(occurred_at=AT), oral(occurred_at=AT)]).status == "met"
    late = stamp("2027-03-01T12:00:01-06:00")
    assert assess("R", "P", "T1", AT, [written(occurred_at=late), oral()]).status != "met"
    assert assess("R", "P", "T1", AT, [written(), oral(occurred_at=late)]).status != "met"
    assert assess("R", "P2", "T1", AT, [written(), oral()]).status == "review"
    both = [written(), oral(), written(recipient_id="P2", evidence_id="W2"), oral(recipient_id="P2", evidence_id="O2")]
    assert assess("R", "P", "T1", AT, both).status == "met"
    assert assess("R", "P2", "T1", AT, both).status == "met"
    assert assess("R", "P", "T1", AT, [written(retainable=False), oral()]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), phone()]).status == "met"
    assert assess("R", "P", "T1", AT, [written(), phone(placement_evidence_id=None)]).status == "review"


@pytest.mark.spec("AT-60")
def test_mla_at60_pure_no_balance_participation_limit_and_card_exception():
    at = decide("100.00")
    above = decide("100.01", card_proof=card(is_credit_card=False))
    unknown = decide("100.01")
    card_exception = decide("100.01", card_proof=card())
    assert (at.status, above.status, unknown.status, card_exception.status) == (
        "permitted_under_no_balance_rule",
        "prohibited_under_no_balance_rule",
        "review",
        "permitted_under_card_exception",
    )
    assert all(item.mapr is None for item in (at, above, unknown, card_exception))
