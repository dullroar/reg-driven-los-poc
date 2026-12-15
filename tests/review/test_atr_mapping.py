"""ATR reuses scoped mortgage facts without filling absent eligibility evidence."""

from datetime import UTC, datetime
from decimal import Decimal

from los.review.atr import mortgage_case

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)


def proof(domain, field, unit="none"):
    return {
        "domain": domain,
        "field": field,
        "subject_ref": "ref-r",
        "request_ref": "ref-r",
        "source_type": "record",
        "source_ref": "ref-source",
        "source_version": "ref-version",
        "effective_at": NOW.isoformat(),
        "recorded_at": NOW.isoformat(),
        "event": "other",
        "purpose": "other",
        "meaning": "other",
        "unit": unit,
    }


def samples():
    trid = (
        {
            "domain": "trid",
            "state": "ready",
            "case": {
                "review_date": "2027-03-10",
                "consummation_date": "2027-03-08",
                "closed_end": True,
                "consumer_purpose": True,
            },
        },
        [
            proof("trid", "/review_date", "date"),
            proof("trid", "/consummation_date", "date"),
            proof("trid", "/closed_end"),
            proof("trid", "/consumer_purpose"),
        ],
    )
    hpml = (
        {
            "domain": "hpml",
            "state": "ready",
            "case": {"secured_by_principal_dwelling": True, "apr": Decimal("9"), "apor": Decimal("7.28")},
        },
        [
            proof("hpml", "/secured_by_principal_dwelling"),
            proof("hpml", "/apr", "percent"),
            proof("hpml", "/apor", "percent"),
        ],
    )
    return trid, hpml


def test_shared_mortgage_values_and_evidence():
    trid, hpml = samples()
    case, evidence = mortgage_case(trid, hpml, "ref-r", NOW, b"secret")
    assert case["case"]["primary_purpose"] == "consumer"
    assert case["case"]["secured_by_dwelling"] is True
    assert case["case"]["apr"] == Decimal("9") and case["case"]["apor"] == Decimal("7.28")
    assert next(e for e in evidence if e["field"] == "/apr")["source_ref"] == "ref-source"


def test_absent_or_changed_sources_stay_absent():
    trid, _ = samples()
    assert mortgage_case(None, None, "ref-r", NOW, b"secret") is None
    del trid[0]["case"]["consumer_purpose"]
    case, _ = mortgage_case(trid, None, "ref-r", NOW, b"secret")
    assert all(field not in case["case"] for field in ("primary_purpose", "apr", "apor", "secured_by_dwelling"))
