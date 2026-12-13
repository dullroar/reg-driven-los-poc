"""FIG monitoring cells keep selections and observations specific to each reporting role."""

import pytest

from los.reports.hmda_fig_monitoring import BLANK, WITHHELD, role_cells


@pytest.mark.spec("080", "108", "109", "127")
def test_fig_monitoring_roles_keep_choices_text_and_observation_separate():
    first = role_cells(
        {
            "ethnicity": {"categories": ["hispanic_or_latino", "mexican"]},
            "race": {"categories": ["asian", "other_asian"], "other_asian": "Example category"},
            "sex": "female",
            "age": 38,
            "collected_by_observation_or_surname": {"ethnicity": False, "race": False, "sex": False},
        },
        co=False,
    )
    second = role_cells(
        {
            "ethnicity": {"categories": ["not_hispanic_or_latino"]},
            "race": {"categories": ["white"]},
            "sex": "male",
            "age": 42,
            "collected_by_observation_or_surname": {"ethnicity": True, "race": True, "sex": True},
        },
        co=True,
    )
    assert {i: item for i, item in first.items() if item != BLANK} == {
        19: ("1", ""),
        20: ("11", ""),
        31: ("2", ""),
        33: ("2", ""),
        34: ("27", ""),
        39: ("Example category", ""),
        49: ("2", ""),
        51: ("2", ""),
        53: ("2", ""),
        55: ("38", ""),
    }
    assert {i: item for i, item in second.items() if item != BLANK} == {
        25: ("2", ""),
        32: ("1", ""),
        41: ("5", ""),
        50: ("1", ""),
        52: ("1", ""),
        54: ("1", ""),
        56: ("42", ""),
    }
    assert set(first).isdisjoint(second) and set(first) | set(second) == set(range(19, 57))


def test_fig_monitoring_unobserved_remote_refusal_is_not_in_person_refusal_or_unknown():
    values = {"applicant_declined": {"sex": True, "ethnicity": True, "race": True}}
    phone = role_cells(values, channel="telephone", co=False)
    assert [phone[n][0] for n in (19, 33, 51)] == ["3", "6", "3"]
    assert phone[31][0] == "" and phone[31][1]
    for channel in ("", "in_person", "online"):
        unknown = role_cells(values, channel=channel, co=False)
        assert all(not unknown[n][0] and unknown[n][1] for n in (19, 33, 51))


def test_fig_monitoring_withheld_is_not_no_coapplicant_or_not_applicable():
    missing = role_cells(None, co=True, missing_role="No explicit role is recorded.")
    assert missing[25] == ("", "No explicit role is recorded.")
    known = role_cells(None, co=True, no_coapplicant=True)
    assert (known[25], known[41], known[52], known[56]) == (("5", ""), ("8", ""), ("5", ""), ("9999", ""))
    entity = role_cells(None, co=False, not_applicable=True)
    assert (entity[19], entity[33], entity[51], entity[55]) == (("4", ""), ("7", ""), ("4", ""), ("8888", ""))
    redacted = role_cells({"sex": "female"}, co=True, no_coapplicant=True, withheld=True)
    assert set(redacted.values()) == {("", WITHHELD)}


def test_fig_monitoring_text_only_response_is_a_legal_empty_selection():
    actual = role_cells({"race": {"other_asian": "Example category"}}, co=False)
    assert actual[33] == BLANK and actual[39] == ("Example category", "")
    assert actual[19][1]


def test_fig_scoped_online_video_nonvideo_and_absent_first_coapplicant():
    refused = {
        "applicant_declined": {"sex": True, "ethnicity": True, "race": True},
        "collected_by_observation_or_surname": {"sex": False, "ethnicity": False, "race": False},
    }
    remote = role_cells(
        {**refused, "collection_context": {"channel": "online_no_video", "present": True}}, co=False, channel="online"
    )
    assert [remote[n][0] for n in (19, 33, 51)] == ["3", "6", "3"]
    video = role_cells(
        {**refused, "collection_context": {"channel": "online_video", "present": True}}, co=False, channel="online"
    )
    assert all(not video[n][0] and video[n][1] for n in (19, 33, 51))
    absent = role_cells({"collection_context": {"present": False}}, co=True, channel="in_person")
    assert [absent[n][0] for n in (25, 41, 52)] == ["3", "6", "3"]
    answered = role_cells({"sex": "female", "collection_context": {"present": False}}, co=True, channel="in_person")
    assert answered[52][0] == "2"
    conflict = role_cells(
        {**refused, "collection_context": {"channel": "online_no_video", "present": True}},
        co=False,
        channel="in_person",
    )
    assert all(not conflict[n][0] and conflict[n][1] for n in (19, 33, 51))


def test_fig_observation_conflicts_hold_only_the_affected_fields():
    values = {
        "ethnicity": {"categories": ["mexican"]},
        "race": {"categories": ["white"]},
        "sex": "female",
        "collected_by_observation_or_surname": {"ethnicity": True, "race": False, "sex": False},
        "collection_context": {"channel": "online_no_video", "present": True},
    }
    remote = role_cells(values, co=False, channel="online")
    assert remote[19][0] == "" and remote[19][1]
    assert remote[31][0] == "" and remote[31][1]
    assert remote[33][0] == "5" and remote[51][0] == "2"
    values["collection_context"] = {"channel": "online_video", "present": True}
    video = role_cells(values, co=False, channel="online")
    assert video[19][0] == "" and video[19][1]
    assert video[33][0] == "5" and video[51][0] == "2"
    absent = role_cells(
        {"race": {"categories": ["white"]}, "collection_context": {"present": False}}, co=True, channel="in_person"
    )
    assert absent[41][0] == "5" and absent[25][0] == "3"


def test_fig_observed_free_text_cannot_be_inferred():
    values = {
        "race": {"american_indian_or_alaska_native_tribe": "Example"},
        "collected_by_observation_or_surname": {"race": True},
    }
    result = role_cells(values, co=False, channel="in_person")
    assert result[38][0] == "" and result[38][1]


@pytest.mark.parametrize("context", [{"channel": []}, {"channel": {}}, {"present": 1}, [], "bad"])
def test_fig_malformed_saved_context_stays_review(context):
    values = {
        "sex": "not_provided",
        "collection_context": context,
        "collected_by_observation_or_surname": {"sex": True},
    }
    result = role_cells(values, co=False, channel="online")
    assert result[51][0] == "" and result[51][1]
    assert result[53][0] == "" and result[53][1]
