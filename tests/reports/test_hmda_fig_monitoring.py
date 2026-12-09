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
