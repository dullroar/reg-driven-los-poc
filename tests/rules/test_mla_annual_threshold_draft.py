"""§1026.3(b), 91 FR 76963: closed-end high-value credit threshold, not AR-03."""

from los.rules.mla_annual_threshold_draft import assess


def record(**changes):
    return {
        "credit_form": "closed_end",
        "consummation_date": "2026-07-01",
        "credit_excluding_finance_charge": "80000.00",
        "secured_by_real_property": False,
        "secured_by_principal_dwelling": False,
        "private_education_loan": False,
        "section_1026_29": False,
        "document_id": "D1",
        "source_reference": "Fictional terms and lien review",
        **changes,
    }


def test_mla_annual_threshold_2026_and_2027_boundaries():
    assert assess(record()) == "z_exempt_3b"
    assert assess(record(credit_excluding_finance_charge="73400.00")) == "review"
    assert assess(record(credit_excluding_finance_charge="73400.01")) == "z_exempt_3b"
    assert assess(record(consummation_date="2027-01-01", credit_excluding_finance_charge="76300.00")) == "review"
    assert assess(record(consummation_date="2027-01-01", credit_excluding_finance_charge="76300.01")) == "z_exempt_3b"


def test_mla_annual_threshold_scope_unknown_never_exempts():
    for change in (
        {"section_1026_29": True},
        {"section_1026_29": None},
        {"secured_by_real_property": True},
        {"secured_by_principal_dwelling": None},
        {"private_education_loan": True},
        {"document_id": None},
        {"consummation_date": "2028-01-01"},
        {"credit_form": "open_end"},
    ):
        assert assess(record(**change)) == "review"
