"""FCRA receives scoped action facts without raw report or score values."""

from datetime import UTC, datetime

from los.review.fcra import action_case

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


def sample():
    ecoa = (
        {
            "case": {
                "review_date": "2027-03-10",
                "decision_date": "2027-03-03",
                "decision_type": "denied",
                "notice": {"sent": True, "date": "2027-03-04"},
            }
        },
        [
            proof("ecoa", "/review_date", "date"),
            proof("ecoa", "/decision_date", "date"),
            proof("ecoa", "/decision_type"),
            proof("ecoa", "/notice/date", "date"),
        ],
    )
    eligibility = ({"case": {"borrower_type": "individual"}}, [proof("elig", "/borrower_type")])
    trid = (
        {"case": {"consumer_purpose": True, "closed_end": True, "consummation_date": "2027-03-08"}},
        [proof("trid", "/consumer_purpose"), proof("trid", "/closed_end"), proof("trid", "/consummation_date", "date")],
    )
    return ecoa, eligibility, trid


def test_action_and_mortgage_scope_without_report_inference():
    ecoa, elig, trid = sample()
    case, evidence = action_case(ecoa, elig, trid, "ref-r", NOW, b"secret")
    assert case["case"]["action"] == "denied" and case["case"]["applicant_is_consumer"] is True
    assert case["case"]["action_communicated_date"] == "2027-03-04"
    assert case["case"]["credit_type"] == "closed_end"
    assert not {"consumer_report_used", "action_based_on_consumer_report", "pricing"}.intersection(case["case"])
    assert next(e for e in evidence if e["field"] == "/action")["source_ref"] == "ref-source"


def test_missing_sources_do_not_create_report_or_person_facts():
    ecoa, _, _ = sample()
    assert action_case(None, None, None, "ref-r", NOW, b"secret") is None
    del ecoa[0]["case"]["notice"]
    case, _ = action_case(ecoa, None, None, "ref-r", NOW, b"secret")
    assert not {"action_communicated_date", "applicant_is_consumer", "credit_type"}.intersection(case["case"])
