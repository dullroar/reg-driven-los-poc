from datetime import datetime

from los.deadlines.respa_heloc_timing import timing


def test_respa_heloc_direct_application_provision_anchor():
    result = timing(
        {
            "election": "1026.40",
            "eligible": True,
            "channel": "direct",
            "application_provided_at": "2027-02-22T09:00:00-06:00",
        },
        [],
        "2027-02-22T13:00:00-06:00",
    )
    assert result.kind == "direct" and result.anchor == datetime.fromisoformat("2027-02-22T09:00:00-06:00")


def test_respa_heloc_delayed_receipt_with_complete_calendar():
    data = {
        "election": "1026.40",
        "eligible": True,
        "channel": "telephone",
        "application_received_at": "2027-02-22T13:00:00-06:00",
        "calendar_through": "2027-02-25",
    }
    result = timing(data, ["2027-02-23", "2027-02-24", "2027-02-25"], "2027-02-22T15:00:00-06:00")
    assert result.kind == "delayed" and result.due.isoformat() == "2027-02-25"


def test_respa_heloc_missing_evidence_cannot_infer_election_or_delay():
    for data in (
        {"election": "1026.40", "eligible": False},
        {
            "election": "1026.40",
            "eligible": True,
            "channel": "mail",
            "application_received_at": "2027-02-22T13:00:00-06:00",
        },
        {
            "election": "1026.40",
            "eligible": True,
            "channel": "telephone",
            "application_received_at": "2027-02-22T13:00:00-06:00",
        },
    ):
        assert timing(data, [], "2027-02-22T15:00:00-06:00").kind == "review"


def test_respa_heloc_direct_timing_cannot_count_one_hour_late():
    from los.deadlines.respa_heloc_timing import timely

    result = timing(
        {
            "election": "1026.40",
            "eligible": True,
            "channel": "direct",
            "application_provided_at": "2027-02-22T09:00:00-06:00",
        },
        [],
        "2027-02-22T13:00:00-06:00",
    )
    assert timely(result, "2027-02-22T09:00:00-06:00") is True
    assert timely(result, "2027-02-22T10:00:00-06:00") is False
