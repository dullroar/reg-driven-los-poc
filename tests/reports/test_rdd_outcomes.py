"""Legal and lender outcomes remain separate from the P-16 mark."""

from datetime import date, timedelta

from los.deadlines.rdd_rights import _scope_outcome, assess
from los.reports.compliance_file import _regimes
from los.reports.regimes import load_regimes, regime_statuses
from tests.deadlines.test_rdd_rights import APP, rate_case  # noqa: F401
from tests.notices.test_n04_n11 import key, put


def test_known_scope_and_due_states(rate_case):  # noqa: F811
    rt = rate_case(date(2026, 12, 7), "agricultural")
    today = rt.clock.today()
    assert assess(rt, APP, due=today + timedelta(days=1))["legal_status"] == "pending"
    assert assess(rt, APP, due=today)["legal_status"] == "pending"
    assert assess(rt, APP, due=today - timedelta(days=1))["legal_status"] == "review"
    assert assess(rt, APP)["legal_status"] == "review"
    assert assess(rt, APP, due=today - timedelta(days=1))["courtesy_status"] == "review"


def test_tila_and_mixed_scope_are_not_flattened(rate_case):  # noqa: F811
    rt = rate_case(date(2026, 12, 7), "personal_family_household")
    assert assess(rt, APP)["legal_scope"] == "not_applicable"
    key(rt, "credit_request", "CR2", application_id=APP)
    assert assess(rt, APP)["legal_scope"] == "unknown"


def test_changed_borrower_membership_invalidates_coverage(rate_case):  # noqa: F811
    rt = rate_case(date(2026, 12, 7), "personal_family_household")
    assert _scope_outcome(rt, "CR1", rt.clock.today()) == "tila"
    key(rt, "party", "P2")
    key(rt, "application_party", "AP2", application_id=APP, party_id="P2")
    put(rt, "application_party", "AP2", "role", "co_applicant")
    assert _scope_outcome(rt, "CR1", rt.clock.today()) == "unknown"


def test_compliance_file_separates_outcomes_from_p16(rate_case):  # noqa: F811
    rt = rate_case()
    known = load_regimes(rt.reference_dir)
    old = next(item for item in regime_statuses(rt, APP, known) if item.regime_id == "fca_borrower_rights")
    result = next(item for item in _regimes(rt, APP, [], known, {}) if item["regime_id"] == "fca_borrower_rights")
    assert result["mark"] == old.mark
    assert result["rate_review"]["legal_scope"] == "unknown"
    assert result["rate_review"]["courtesy_status"] == "review"
    assert any("P-16 operational mark" in reason["text"] for reason in result["reasons"])
