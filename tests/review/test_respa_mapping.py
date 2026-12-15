"""RESPA receives scoped facts, leaving settlement and lender duties unresolved."""

from datetime import UTC, datetime

from los.review.respa import mortgage_case

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)


def sample():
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

    trid = (
        {
            "case": {
                "review_date": "2027-03-10",
                "application_received_date": "2027-03-06",
                "closed_end": True,
                "consumer_purpose": True,
            }
        },
        [
            proof("trid", "/review_date", "date"),
            proof("trid", "/application_received_date", "date"),
            proof("trid", "/closed_end"),
            proof("trid", "/consumer_purpose"),
        ],
    )
    hpml = (
        {"case": {"secured_by_principal_dwelling": True, "units": 1, "lien_position": "first"}},
        [
            proof("hpml", "/secured_by_principal_dwelling"),
            proof("hpml", "/units", "count"),
            proof("hpml", "/lien_position"),
        ],
    )
    return trid, hpml


def test_receipt_and_recorded_scope_are_reused():
    trid, hpml = sample()
    case, evidence = mortgage_case(trid, hpml, "ref-r", NOW, b"secret")
    assert case["case"]["application_date"] == "2027-03-06"
    assert case["case"]["property"] == {"residential": True}
    assert case["case"]["security"] == {"lien_position": "first"}
    assert not {"settlement_date", "lender", "referral_payments"}.intersection(case["case"])
    assert next(e for e in evidence if e["field"] == "/application_date")["source_ref"] == "ref-source"


def test_missing_and_changed_sources_are_omitted():
    trid, hpml = sample()
    assert mortgage_case(None, hpml, "ref-r", NOW, b"secret") is None
    del trid[0]["case"]["consumer_purpose"]
    hpml[0]["case"]["secured_by_principal_dwelling"] = False
    case, _ = mortgage_case(trid, hpml, "ref-r", NOW, b"secret")
    assert "primary_purpose" not in case["case"] and "property" not in case["case"]
