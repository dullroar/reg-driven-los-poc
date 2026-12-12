"""Fee classifications under 12 CFR 1026.37 and 1026.19(e)(3)."""

import pytest

from los.workflow.fees import classify_fee


@pytest.mark.spec("057", "077", "AT-77")
@pytest.mark.parametrize(
    ("facts", "section", "bucket"),
    [
        ({"kind": "origination", "payee": "creditor"}, "f1", "zero"),
        ({"kind": "transfer_tax"}, "g1", "zero"),
        ({"kind": "recording"}, "g1", "ten_percent_aggregate"),
        ({"kind": "prepaid_interest", "bona_fide": True, "best_information": True}, "g2", "no_limit"),
        ({"kind": "escrow", "payee": "affiliate", "bona_fide": True, "best_information": True}, "g3", "no_limit"),
        (
            {"kind": "service", "required": True, "may_shop": True, "payee": "third_party", "list_delivered": False},
            "f3",
            "ten_percent_aggregate",
        ),
        (
            {
                "kind": "service",
                "required": True,
                "may_shop": True,
                "payee": "third_party",
                "list_delivered": True,
                "selected_off_list": True,
                "selected_by_consumer": True,
                "bona_fide": True,
                "best_information": True,
            },
            "f3",
            "no_limit",
        ),
        (
            {
                "kind": "service",
                "required": True,
                "may_shop": True,
                "payee": "affiliate",
                "list_delivered": True,
                "selected_off_list": True,
                "selected_by_consumer": True,
                "bona_fide": True,
                "best_information": True,
            },
            "f3",
            "zero",
        ),
        ({"kind": "prepaid_interest", "bona_fide": True, "best_information": False}, "g2", "zero"),
    ],
)
def test_fee_section_and_tolerance_class(facts, section, bucket):
    """Sections 37(f)-(g) and 19(e)(3)(i)-(iii) use facts, not a supplied class."""
    assert classify_fee(facts) == (section, bucket)


@pytest.mark.spec("057", "077")
def test_tolerance_class_rejects_missing_or_invented_evidence():
    from los.errors import FactError
    from los.workflow.fees import validate_fee_evidence

    with pytest.raises(FactError):
        validate_fee_evidence({"kind": "service", "tolerance_bucket": "no_limit"})
    with pytest.raises(FactError):
        validate_fee_evidence({"kind": "service", "may_shop": True})


@pytest.mark.spec("057", "077")
def test_fee_section_optional_and_tolerance_class_understated_off_list():
    """Sections 37(g)(4) and comment 19(e)(3)(iii)-2."""
    facts = {
        "kind": "service",
        "required": False,
        "may_shop": True,
        "payee": "third_party",
        "bona_fide": True,
        "best_information": True,
    }
    assert classify_fee(facts) == ("g4", "no_limit")
    facts.update(
        required=True, list_delivered=True, selected_off_list=True, selected_by_consumer=True, best_information=False
    )
    assert classify_fee(facts) == ("f3", "zero")


@pytest.mark.spec("077")
def test_tolerance_class_unknown_list_is_not_proof_of_missing_list():
    """Section 19(e)(3)(ii) requires evidence of list status."""
    facts = {"kind": "service", "required": True, "may_shop": True, "payee": "third_party"}
    assert classify_fee(facts) == ("f3", "zero")
    facts["list_delivered"] = False
    assert classify_fee(facts) == ("f3", "ten_percent_aggregate")


def test_tolerance_class_form_unknown_is_not_false():
    from los.web.routes.compliance import _fee_choice

    assert _fee_choice("") is None
    assert _fee_choice("invalid") is None
    assert _fee_choice("yes") is True
    assert _fee_choice("no") is False


@pytest.mark.spec("057", "077")
def test_tolerance_class_provider_list_scoped_to_request_and_service(rt):
    frt = rt
    from los.workflow.events import record_event
    from los.workflow.fees import impose_fee
    from tests.workflow.test_fees import _covered, _row

    _row(frt, "application", "APP1")
    _row(frt, "credit_request", "CR1", application_id="APP1")

    _covered(frt, "not_covered")
    base = {
        "kind": "service",
        "required": True,
        "may_shop": True,
        "payee": "third_party",
        "service": "Title search",
        "provider_name": "Another Company",
        "selected_by_consumer": True,
        "bona_fide": True,
        "best_information": True,
        "estimate_basis": "Recent quote",
    }
    record_event(
        frt,
        "APP1",
        "settlement_provider_list_sent",
        by="u",
        payload={
            "credit_request_id": "OTHER",
            "act": "delivered",
            "providers": [{"service": "Title search", "name": "Example", "contact": "555-0100"}],
        },
    )
    fee = impose_fee(frt, "CR1", "other", "100", by="u", fee_evidence=base)
    assert frt.store.get("fee", fee, "tolerance_bucket").value == "zero"
    record_event(
        frt,
        "APP1",
        "settlement_provider_list_sent",
        by="u",
        payload={
            "credit_request_id": "CR1",
            "act": "delivered",
            "providers": [{"service": " TITLE SEARCH ", "name": "Example", "contact": "555-0100"}],
        },
    )
    fee = impose_fee(frt, "CR1", "other", "100", by="u", fee_evidence={**base, "provider_name": " example "})
    assert frt.store.get("fee", fee, "tolerance_bucket").value == "ten_percent_aggregate"
    fee = impose_fee(frt, "CR1", "other", "100", by="u", fee_evidence=base)
    assert frt.store.get("fee", fee, "tolerance_bucket").value == "no_limit"


@pytest.mark.spec("077")
def test_tolerance_class_off_list_needs_consumer_selection():
    """Section 19(e)(3)(iii)(D) requires selection by the consumer."""
    facts = {
        "kind": "service",
        "required": True,
        "may_shop": True,
        "payee": "third_party",
        "list_delivered": True,
        "selected_off_list": True,
        "selected_by_consumer": True,
        "bona_fide": True,
        "best_information": True,
    }
    facts.pop("selected_by_consumer", None)
    assert classify_fee(facts) == ("f3", "ten_percent_aggregate")
    facts["selected_by_consumer"] = True
    assert classify_fee(facts) == ("f3", "no_limit")


@pytest.mark.spec("057", "077")
def test_fee_section_demo_seed_has_each_tolerance_class(rt):
    from pathlib import Path

    from los.db.loader import load_seed

    load_seed(rt.conn, rt.catalog, rt.store, Path(__file__).resolve().parents[2] / "data/seed")
    expected = {
        "s10-fee-origination": ("f1", "zero"),
        "s10-fee-recording": ("g1", "ten_percent_aggregate"),
        "s10-fee-interest": ("g2", "no_limit"),
    }
    for fee, (section, bucket) in expected.items():
        assert rt.store.get("fee", fee, "disclosure_section").value == section
        assert rt.store.get("fee", fee, "tolerance_bucket").value == bucket
