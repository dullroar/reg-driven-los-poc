from datetime import UTC, datetime, timedelta

import pytest

from los.rules import mla_check_timing_draft as policy

timing = policy.timing

T = datetime(2027, 3, 1, 12, tzinfo=UTC)


def event(**overrides):
    return {
        "method": "dmdc",
        "record_preserved": True,
        "source_verified": True,
        "checked_at": T,
        "response_at": T,
        "initiation_at": T,
        "route": "initiation",
        **overrides,
    }


def test_mla_thirty_vs_thirty_one_day():
    assert timing(event(checked_at=T - timedelta(days=30), response_at=T - timedelta(days=30))) == "eligible"
    assert timing(event(checked_at=T - timedelta(days=31), response_at=T - timedelta(days=31))) == "not_established"


def test_mla_initiation_window_requires_a_result_by_initiation():
    assert timing(event(checked_at=T - timedelta(days=1), response_at=T + timedelta(seconds=1))) == "not_established"
    assert timing(event(checked_at=T - timedelta(days=1), response_at=T)) == "eligible"


def test_mla_firm_offer_response_must_precede_obligation():
    assert (
        timing(
            event(
                route="firm_offer",
                offer_provided_at=T,
                offer_considered_status=True,
                response_to_offer_at=T + timedelta(days=30),
                obligation_at=T + timedelta(days=29),
            )
        )
        == "not_established"
    )


def test_mla_processing_is_supported_before_obligation():
    check = T + timedelta(days=2)
    assert (
        timing(
            event(
                checked_at=check,
                response_at=check,
                route="processing",
                processing_evidence=True,
                obligation_at=T + timedelta(days=3),
            )
        )
        == "eligible"
    )
    assert (
        timing(
            event(
                checked_at=check,
                response_at=check,
                route="processing",
                processing_evidence=False,
                obligation_at=T + timedelta(days=3),
            )
        )
        == "not_established"
    )


def test_mla_firm_offer_sixty_and_sixty_one():
    v = event(
        route="firm_offer",
        offer_provided_at=T,
        offer_considered_status=True,
        response_to_offer_at=T + timedelta(days=60),
    )
    assert timing(v) == "eligible"
    assert timing({**v, "response_to_offer_at": T + timedelta(days=61)}) == "not_established"


def test_mla_historical_dmdc_and_own_method():
    assert (
        timing(
            event(
                checked_at=T + timedelta(seconds=1),
                response_at=T + timedelta(seconds=1),
                obligation_at=T,
                route="processing",
                processing_evidence=True,
            )
        )
        == "prohibited_historic_lookup"
    )
    assert timing(event(method="own_method")) == "not_a_safe_harbor_method"
    assert timing(event(source_verified=False)) == "not_established"


def test_mla_hypothetical_verified_negative_is_only_conclusive_for_one_consumer_and_transaction():
    source = event(
        checked_at=T - timedelta(days=10),
        response_at=T - timedelta(days=10),
        result="not_covered",
        request_id="request-a",
        party_id="consumer-a",
        source_document_id="exact-retained-record",
    )
    assert policy.qualifying_status(source, "request-a", "consumer-a") == ("not_covered", "eligible")
    assert policy.qualifying_status(source, "request-b", "consumer-a") == ("unknown", "not_established")
    assert policy.qualifying_status(source, "request-a", "consumer-b") == ("unknown", "not_established")
    for changes in (
        {"source_document_id": None},
        {"record_preserved": False},
        {"source_verified": False},
        {"method": "fictional_bureau"},
        {"checked_at": T - timedelta(days=45), "response_at": T - timedelta(days=45)},
    ):
        assert policy.qualifying_status({**source, **changes}, "request-a", "consumer-a")[0] == "unknown"


@pytest.mark.spec("AT-55")
def test_mla_at55_scoped_retained_sources_and_each_timing_route():
    """Hypothetical authenticated source; the demo API has no verified connector or firm-offer workflow."""
    base = event(
        request_id="request-a",
        party_id="consumer-a",
        result="not_covered",
        source_document_id="retained-verified-source",
        obligation_at=T + timedelta(days=70),
    )
    initiation_30 = {**base, "checked_at": T - timedelta(days=30), "response_at": T - timedelta(days=30)}
    initiation_31 = {**base, "checked_at": T - timedelta(days=31), "response_at": T - timedelta(days=31)}
    offer = {
        **base,
        "route": "firm_offer",
        "offer_provided_at": T,
        "offer_considered_status": True,
        "response_to_offer_at": T + timedelta(days=60),
    }
    processing = {
        **base,
        "route": "processing",
        "checked_at": T + timedelta(days=2),
        "response_at": T + timedelta(days=2),
        "processing_evidence": True,
    }
    for item in (initiation_30, offer, processing):
        assert policy.timing(item) == "eligible"
        assert policy.qualifying_status(item, "request-a", "consumer-a") == ("not_covered", "eligible")
        for invalid in ({"source_verified": False}, {"record_preserved": False}, {"source_document_id": None}):
            assert policy.qualifying_status({**item, **invalid}, "request-a", "consumer-a")[0] == "unknown"
        assert policy.qualifying_status(item, "wrong-request", "consumer-a")[0] == "unknown"
        assert policy.qualifying_status(item, "request-a", "wrong-consumer")[0] == "unknown"
    assert policy.qualifying_status(initiation_31, "request-a", "consumer-a")[0] == "unknown"
    assert (
        policy.qualifying_status({**offer, "response_to_offer_at": T + timedelta(days=61)}, "request-a", "consumer-a")[
            0
        ]
        == "unknown"
    )
    assert (
        policy.qualifying_status({**offer, "offer_considered_status": False}, "request-a", "consumer-a")[0] == "unknown"
    )
    assert (
        policy.qualifying_status({**processing, "processing_evidence": False}, "request-a", "consumer-a")[0]
        == "unknown"
    )
    assert (
        policy.qualifying_status({**processing, "obligation_at": T + timedelta(days=1)}, "request-a", "consumer-a")[0]
        == "unknown"
    )
