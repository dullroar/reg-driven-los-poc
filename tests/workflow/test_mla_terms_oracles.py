import pytest

from los.rules.mla_terms_draft import assess


def complete(**kw):
    data = {
        "waiver_legal_recourse": False,
        "mandatory_arbitration": False,
        "onerous_legal_notice": False,
        "unreasonable_legal_action_notice": False,
        "prepayment_prohibited": False,
        "prepayment_penalty": False,
        "required_allotment": False,
        "account_access": "none",
        "vehicle_title_security": False,
        "same_creditor_rollover": False,
    }
    return data | kw


def test_mla_prohibited_and_unknown_are_distinct():
    assert assess(complete(prepayment_penalty=True)).violations == ("232.8(h)",)
    r = assess(complete(mandatory_arbitration=None))
    assert r.violations == () and "232.8(c)" in r.review
    assert assess(complete()).review == ()


def test_mla_voluntary_eft_requires_other_law_evidence():
    base = complete(account_access="voluntary_eft", borrower_controls_payment=True)
    assert "232.8(e)" in assess(base).review
    assert "232.8(e)" not in assess({**base, "other_law_permits": True}).review


def test_mla_rollover_requires_narrow_payday_creditor_and_prior_status():
    assert "232.8(a)" in assess(complete(same_creditor_rollover=True)).review
    assert (
        "232.8(a)"
        in assess(
            complete(
                same_creditor_rollover=True,
                payday_creditor=True,
                bank_savings_or_credit_union=False,
                prior_covered=True,
            )
        ).violations
    )
    assert "232.8(a)" not in assess(complete(same_creditor_rollover=True, payday_creditor=False)).violations
    assert (
        "232.8(a)"
        not in assess(
            complete(same_creditor_rollover=True, payday_creditor=True, bank_savings_or_credit_union=True)
        ).violations
    )
    assert (
        "232.8(a)"
        not in assess(
            complete(
                same_creditor_rollover=True,
                payday_creditor=True,
                bank_savings_or_credit_union=False,
                prior_covered=False,
            )
        ).violations
    )


def test_mla_account_and_title_exceptions_do_not_auto_exempt():
    assert "232.8(e)" in assess(complete(account_access="remote_check")).violations
    assert "232.8(e)" in assess(complete(account_access="eft", mapr_within_limit=None)).review
    assert "232.8(e)" not in assess(complete(account_access="eft", mapr_within_limit=True)).violations
    assert "232.8(e)" in assess(complete(account_access="eft", mapr_within_limit=False)).violations
    assert "232.8(f)" in assess(complete(vehicle_title_security=True)).review
    assert "232.8(f)" not in assess(complete(vehicle_title_security=True, bank_savings_or_credit_union=True)).violations


def test_mla_allotment_society_and_no_coerced_tristate():
    assert "232.8(g)" in assess(complete(required_allotment=True)).review
    assert "232.8(g)" in assess(complete(required_allotment=True, military_or_service_relief_society=False)).violations
    assert (
        "232.8(g)" not in assess(complete(required_allotment=True, military_or_service_relief_society=True)).violations
    )
    assert "232.8(h)" in assess(complete(prepayment_penalty=1)).review


def test_mla_prior_noncovered_exception_is_only_renewal_or_refinance():
    common = dict(
        same_creditor_rollover=True, payday_creditor=True, bank_savings_or_credit_union=False, prior_covered=False
    )
    assert "232.8(a)" in assess(complete(**common)).review
    assert "232.8(a)" not in assess(complete(**common, rollover_action="refinance")).review
    assert "232.8(a)" not in assess(complete(**common, rollover_action="renew")).review
    assert "232.8(a)" in assess(complete(**common, rollover_action="consolidate")).review


def test_mla_account_exceptions_need_separate_specific_and_legal_evidence():
    for action in ("eft", "direct_deposit", "post_extension_security"):
        assert "232.8(e)" in assess(complete(account_access=action, mapr_within_limit=True)).review
    eft = dict(account_access="eft", mapr_within_limit=True, other_law_permits=True)
    assert "232.8(e)" in assess(complete(**eft, eft_is_repayment=False)).review
    assert "232.8(e)" not in assess(complete(**eft, eft_is_repayment=True)).review
    direct = dict(account_access="direct_deposit", mapr_within_limit=True, other_law_permits=True)
    assert "232.8(e)" in assess(complete(**direct, deposit_is_eligibility_condition=False)).review
    assert "232.8(e)" not in assess(complete(**direct, deposit_is_eligibility_condition=True)).review
    secured = dict(account_access="post_extension_security", mapr_within_limit=True, other_law_permits=True)
    assert "232.8(e)" in assess(complete(**secured, account_established_with_credit=True)).review
    assert (
        "232.8(e)"
        not in assess(
            complete(**secured, account_established_with_credit=True, funds_deposited_after_extension=True)
        ).review
    )


def test_mla_voluntary_check_is_not_the_same_as_creditor_control():
    assert (
        "232.8(e)" not in assess(complete(account_access="voluntary_check", borrower_controls_payment=True)).violations
    )
    assert "232.8(e)" in assess(complete(account_access="voluntary_check")).review
    assert "232.8(e)" in assess(complete(account_access="remote_check")).violations
    assert "232.8(e)" in assess(complete(account_access="check")).review
    assert "232.8(e)" in assess(complete(account_access="account_security_other")).review


@pytest.mark.parametrize(
    ("clause", "citation"),
    [
        ("waiver_legal_recourse", "232.8(b)"),
        ("mandatory_arbitration", "232.8(c)"),
        ("onerous_legal_notice", "232.8(c)"),
        ("unreasonable_legal_action_notice", "232.8(d)"),
        ("prepayment_prohibited", "232.8(h)"),
        ("prepayment_penalty", "232.8(h)"),
    ],
)
def test_mla_each_mandatory_clause_requires_a_separate_check(clause, citation):
    assert assess(complete(**{clause: True})).violations == (citation,)
    assert citation in assess(complete(**{clause: None})).review
