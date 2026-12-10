from los.deadlines.respa_preparation_draft import assess


def record():
    return {
        "request_id": "R1",
        "fee_id": "F1",
        "payer_id": "P1",
        "charged_by": "lender",
        "charge_imposed": True,
        "statement": "hud_1",
        "charge_purpose": "preparation_or_distribution",
        "loan_scope": "federally_related_made_by_lender",
        "document_id": "D1",
        "source": "staff-reviewed itemized charge",
        "fee_versions": {"amount": "1"},
    }


def test_respa_named_statement_and_scope():
    assert assess(record(), "R1", "F1", {"amount": "1"}) == "prohibited"
    assert assess({**record(), "statement": "gfe"}, "R1", "F1", {"amount": "1"}) == "review"
    assert assess({**record(), "statement": "other"}, "R1", "F1", {"amount": "1"}) == "review"
    assert assess({**record(), "statement": "tila_required"}, "R1", "F1", {"amount": "1"}) == "prohibited"
    assert assess({**record(), "statement": "respa_required_escrow"}, "R1", "F1", {"amount": "1"}) == "prohibited"


def test_respa_service_and_federal_scope_distinct():
    assert (
        assess({**record(), "charged_by": "servicer", "loan_scope": None}, "R1", "F1", {"amount": "1"}) == "prohibited"
    )
    assert assess({**record(), "loan_scope": "manufactured_home_purchase"}, "R1", "F1", {"amount": "1"}) == "prohibited"
    assert assess({**record(), "loan_scope": None}, "R1", "F1", {"amount": "1"}) == "review"
    assert assess({**record(), "charged_by": "third_party"}, "R1", "F1", {"amount": "1"}) == "review"


def test_respa_request_source_and_stale_facts_fail_closed():
    for changed in (
        {"request_id": "R2"},
        {"fee_id": "F2"},
        {"document_id": None},
        {"charge_imposed": None},
        {"charge_purpose": None},
        {"statement": []},
    ):
        assert assess({**record(), **changed}, "R1", "F1", {"amount": "1"}) == "review"
    assert assess(record(), "R1", "F1", {"amount": "2"}) == "review"
    assert assess({**record(), "charge_imposed": False}, "R1", "F1", {"amount": "1"}) == "no_charge"
