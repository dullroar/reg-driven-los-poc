"""A15 denial reason regression draft: FIG categories and actual notice wording."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from los.notices.render import notice_of_action_data
from los.reports.hmda_fig_rows import fig_values
from tests.notices.test_n01_n03 import APP, DECISION
from tests.notices.test_n04_n11 import put
from tests.reports.test_hmda_fig_rows import fixture

pytest_plugins = ["tests.notices.test_n01_n03"]


@pytest.mark.parametrize(
    "reason",
    [
        "delinquency",
        "collection_or_public_record",
        "high_revolving_use",
        "recent_delinquency",
        "many_balances",
        "recent_inquiries",
        "short_history",
        "high_installment_balance",
        "few_account_types",
    ],
)
def test_denial_reason_fig_credit_history_factor_codes_are_supported(reason):
    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "adverse_reasons")] = [reason]
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["cr"]})],
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
    assert cells["68"] == ["3", ""]
    assert [cells[str(i)][0] for i in range(69, 73)] == ["", "", "", ""]


def test_denial_reason_fig_deduplicates_categories_without_losing_specific_notice(app_rt):
    put(
        app_rt,
        "credit_decision",
        DECISION,
        "adverse_reasons",
        [
            {"rank": 1, "code": "high_revolving_use"},
            {"rank": 2, "code": "recent_inquiries"},
        ],
    )
    data = notice_of_action_data(app_rt, APP, DECISION)
    assert [item["code"] for item in data["reasons"]] == ["high_revolving_use", "recent_inquiries"]
    assert data["reasons"][0]["label"] != data["reasons"][1]["label"]


def test_denial_reason_fig_never_infers_adverse_reasons_from_bureau_factors():
    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "credit_reports_used")] = [{"credit_report_id": "r", "credit_score_ids": ["s"]}]
    values[("credit_score", "s", "key_factors")] = ["Recent inquiries"]
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["cr"]})],
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
    assert cells["68"][0] == "" and cells["68"][1]


def test_denial_reason_fig_other_must_use_real_specific_text():
    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "adverse_reasons")] = ["out_of_territory"]
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["cr"]})],
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
    assert cells["68"] == ["9", ""]
    assert cells["72"][0] and "territor" in cells["72"][0].lower()


@pytest.mark.parametrize("reason", ["repayment_capacity", "insufficient_information"])
def test_denial_reason_generic_ambiguous_basis_remains_review(reason):
    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "adverse_reasons")] = [reason]
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["cr"]})],
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
    assert cells["68"][0] == "" and cells["68"][1]


def test_denial_reason_rank_order_and_distinct_categories_are_preserved():
    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "adverse_reasons")] = [
        "collateral_value",
        "high_revolving_use",
        "recent_inquiries",
        "out_of_territory",
    ]
    values[("credit_score", "s", "key_factors")] = ["Unadopted score factor"]
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["cr"]})],
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
    assert [cells[str(n)][0] for n in range(68, 72)] == ["4", "3", "9", ""]
    assert "territor" in cells["72"][0].lower() and not cells["72"][1]


def test_denial_reason_multiple_other_never_silently_loses_a_reason():
    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "adverse_reasons")] = ["out_of_territory", "lending_limit"]
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["cr"]})],
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
    assert cells["68"] == ["9", ""]
    assert cells["72"] == [
        "Outside the chartered territory; The requested credit would exceed the lender's lending limit.",
        "",
    ]


def test_denial_reason_n01_shows_exact_adopted_score_factor_words(app_rt):
    from los.notices.render import render

    put(app_rt, "credit_decision", DECISION, "adverse_reasons", [{"rank": 1, "code": "high_revolving_use"}])
    text = render("N-01", notice_of_action_data(app_rt, APP, DECISION)).text
    assert "The balances on revolving accounts are high in relation to the limits" in text
    assert "There are many recent requests for the credit report" not in text


def test_denial_reason_mapping_covers_all_catalog_codes_and_factor_linkages(rt):
    import csv

    from los.denial_reasons import REASONS, VERSION

    catalog_codes = {entry.code for entry in rt.catalog.codes("DenialReason")}
    assert set(REASONS) == catalog_codes and VERSION == "denial-reason-mapping-v1"
    with (rt.reference_dir / "scorecard_reasons.csv").open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            reason = REASONS[row["denial_reason"]]
            assert reason.factor_code == row["factor_code"] and reason.fig_code == "3" and reason.notice_text


def test_denial_reason_ranked_decision_record_controls_fig_order():
    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "adverse_reasons")] = [
        {"rank": 3, "code": "out_of_territory"},
        {"rank": 2, "code": "recent_inquiries"},
        {"rank": 1, "code": "collateral_value"},
        {"rank": 4, "code": "high_revolving_use"},
    ]
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["cr"]})],
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
    assert [cells[str(n)][0] for n in range(68, 72)] == ["4", "3", "9", ""]
    assert cells["72"] == ["Outside the chartered territory", ""]


def test_denial_reason_wrong_request_decision_is_not_used():
    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "adverse_reasons")] = ["high_revolving_use"]
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["other-request"]})],
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
    assert cells["68"][0] == "" and cells["68"][1]


def test_denial_reason_fig_lineage_records_mapping_version():
    from los.reports.hmda_register_evidence import Evidence

    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "adverse_reasons")] = ["high_revolving_use"]
    evidence = Evidence()
    evidence.fact = lambda rt, entity, identifier, attribute, *fields: fact(rt, entity, identifier, attribute)
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(event_id=42, payload={"decision_id": "d", "affected_request_ids": ["cr"]})],
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr", evidence=evidence)
    assert cells["68"] == ["3", ""]
    assert {"kind": "basis", "id": "denial-reason-mapping-v1", "name": "denial_reason_mapping"} in evidence.source()[
        "fig:68"
    ]


def test_denial_reason_missing_one_other_text_requires_review():
    from los.denial_reasons import Reason

    rt, values, fact = fixture()
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    values[("credit_decision", "d", "adverse_reasons")] = ["out_of_territory", "lending_limit"]
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    event = SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["cr"]})
    with (
        patch("los.reports.hmda_fig_rows.events_of", return_value=[event]),
        patch.dict("los.reports.hmda_fig_rows.REASONS", {"lending_limit": Reason("9", other_text="  ")}),
    ):
        cells = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
    assert cells["68"][0] == "" and cells["68"][1]
    assert cells["72"][0] == "" and cells["72"][1]
