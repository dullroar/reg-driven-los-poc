"""Tests of the regulatory reports: the HMDA register, G-08, the YBS report, the lineage, the batches, the board."""

import json
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from los import monitoring
from los.clock import INSTITUTION_ZONE
from los.errors import ControlError, FactError, RestrictedError
from los.reports import board, hmda, interfaces, lineage, ybs
from los.rules import determinations
from los.workflow.gates import GATES, check
from los.workflow.gates import g08 as g08_module

APP = "APP1"
CR = "CR1"
PARTY = "P1"
COL = "COL1"
LINK = "CL1"
PRICING = "PT1"
STATEMENT = "FS1"
QUARTER = "2027Q1"
COMPLIANCE = ["compliance"]
LEI = "DEMO00FARMCREDIT0000"


def _row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), "setup"]
    rt.conn.execute(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})", values)


def _fact(rt, entity, entity_id, attribute, value, source="applicant_stated"):
    rt.store.set(entity, entity_id, attribute, value, source=source, collected_by="setup", change_reason="test")


def _determine(rt, rule_id, subject_id, outcome, *, facts_read=None, outcomes_read=None, **details):
    rt.conn.execute(
        "UPDATE determination SET superseded_at = 'x' WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
        (rule_id, subject_id),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, missing_facts,"
        " facts_read, params_read, outcomes_read, rationale, cites, evaluated_at)"
        " VALUES (?, '1', 'x', ?, ?, ?, '[]', ?, '{}', ?, '', '[]', ?)",
        (
            rule_id,
            subject_id,
            outcome,
            json.dumps(details),
            json.dumps(facts_read or {}),
            json.dumps(outcomes_read or {}),
            rt.clock.now().isoformat(),
        ),
    )


def _fact_id(rt, entity, entity_id, attribute):
    return str(rt.store.get(entity, entity_id, attribute).fact_id)


def _add_request(rt, request_id, application_id=APP, *, amount="100000.00"):
    _row(rt, "credit_request", request_id, application_id=application_id)
    _fact(rt, "credit_request", request_id, "note_amount", Decimal(amount))
    _determine(rt, "AR-08", request_id, "reportable", collect_demographics=True, hmda_purpose="home_purchase",
               hmda_business_purpose_flag=False, exclusion_reason="")  # fmt: skip


@pytest.fixture
def hrt(rt):
    """A runtime with one finished application that AR-08 calls reportable, with a complete register row."""
    zone = ZoneInfo(INSTITUTION_ZONE)
    _row(rt, "party", PARTY)
    _fact(rt, "party", PARTY, "party_kind", "individual")
    _row(rt, "application", APP)
    _row(rt, "application_party", "AP1", application_id=APP, party_id=PARTY)
    _fact(rt, "application_party", "AP1", "role", "applicant")
    _fact(rt, "application", APP, "received_at", datetime(2027, 1, 10, 10, 0, tzinfo=zone))
    _fact(rt, "application", APP, "action_taken", "originated", source="system_derived")
    _fact(rt, "application", APP, "status", "booked", source="system_derived")
    _fact(rt, "application", APP, "action_taken_date", date(2027, 2, 15), source="system_derived")
    _row(rt, "credit_request", CR, application_id=APP)
    _fact(rt, "credit_request", CR, "note_amount", Decimal("250000.00"))
    _row(rt, "collateral", COL)
    _fact(rt, "collateral", COL, "occupancy", "principal_residence")
    _fact(rt, "collateral", COL, "census_tract", "12345678901")
    _row(rt, "collateral_link", LINK, credit_request_id=CR, collateral_id=COL)
    _fact(rt, "collateral_link", LINK, "lien_position", 1)
    _row(rt, "pricing_terms", PRICING, credit_request_id=CR)
    _fact(rt, "pricing_terms", PRICING, "rate_spread", Decimal("2.100"), source="system_derived")
    _row(rt, "financial_statement", STATEMENT, party_id=PARTY)
    _fact(rt, "financial_statement", STATEMENT, "income_relied_on", Decimal("85500.00"))
    _determine(rt, "AR-02", COL, "dwelling", dwelling_reg_c=True)
    _determine(rt, "AR-07", CR, "applies", monitoring_information_required=True)
    _determine(rt, "AR-08", CR, "reportable", collect_demographics=True, hmda_purpose="home_purchase",
               hmda_business_purpose_flag=False, exclusion_reason="")  # fmt: skip
    amount_id = _fact_id(rt, "credit_request", CR, "note_amount")
    _determine(rt, "AR-03", CR, "covered", facts_read={f"credit_request:{CR}:note_amount": amount_id})
    _determine(
        rt,
        "AR-05",
        CR,
        "hpml",
        facts_read={f"pricing_terms:{PRICING}:rate_spread": _fact_id(rt, "pricing_terms", PRICING, "rate_spread")},
        outcomes_read={f"AR-03:{CR}": "covered"},
    )
    monitoring.record(rt, APP, PARTY, {"sex": "female"}, by="u-compliance", user_roles=COMPLIANCE)
    return rt


# -- the ULI --------------------------------------------------------------------------------------


@pytest.mark.spec("105", "080")
def test_uli_has_two_check_digits_that_verify():
    value = hmda.uli(LEI, "loan123")
    assert value.startswith(LEI + "LOAN123")
    assert len(value) == len(LEI) + len("LOAN123") + 2
    assert value[-2:].isdigit()
    assert hmda.check_uli(value)


@pytest.mark.spec("105")
@pytest.mark.parametrize("length", [1, 23])
def test_uli_accepts_both_loan_id_length_limits(length):
    assert hmda.check_uli(hmda.uli(LEI, "A" * length))


@pytest.mark.spec("105")
def test_uli_check_digits_catch_a_change():
    value = hmda.uli(LEI, "LOAN123")
    changed = value[:25] + ("4" if value[25] != "4" else "5") + value[26:]
    assert not hmda.check_uli(changed)
    assert not hmda.check_uli("SHORT")


@pytest.mark.spec("105")
def test_uli_refuses_a_bad_lei_or_loan_id():
    with pytest.raises(FactError):
        hmda.uli("TOO-SHORT", "LOAN1")
    with pytest.raises(FactError):
        hmda.uli(LEI, "A" * 24)
    with pytest.raises(FactError):
        hmda.uli(LEI, "LOAN-1")


@pytest.mark.spec("105")
def test_loan_id_is_capitals_and_digits_with_at_most_23_characters():
    assert hmda.loan_id_for("cr-1_a") == "CR1A"
    long_id = hmda.loan_id_for("3f2b9c1e-aaaa-bbbb-cccc-0123456789ab")
    assert len(long_id) <= 23
    assert long_id == hmda.loan_id_for("3f2b9c1e-aaaa-bbbb-cccc-0123456789ab")
    assert hmda.check_uli(hmda.uli(LEI, long_id))


# -- the row --------------------------------------------------------------------------------------


@pytest.mark.spec("080", "105")
def test_row_for_a_seeded_reportable_loan(hrt):
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    assert hmda.check_uli(row["uli"])
    assert row["uli"].startswith(LEI)
    assert row["application_date"] == "2027-01-10"
    assert (row["action_taken"], row["action_taken_external"], row["action_date"]) == ("originated", "1", "2027-02-15")
    assert row["loan_amount"] == "250000.00"
    assert row["loan_purpose"] == "home_purchase"
    assert row["business_purpose_flag"] is False
    assert (row["occupancy"], row["lien_status"], row["census_tract"]) == ("principal_residence", 1, "12345678901")
    assert row["hpml"] is True
    assert row["rate_spread"] == "2.100"
    assert row["income_thousands"] == "86"
    assert row["monitoring"][PARTY]["sex"] == "female"
    assert hmda.validate_row(row) == []


@pytest.mark.spec("080")
def test_rate_spread_is_empty_when_the_loan_is_not_an_hpml(hrt):
    _determine(hrt, "AR-05", CR, "not_hpml")
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    assert row["hpml"] is False
    assert row["rate_spread"] is None
    assert hmda.validate_row(row) == []


@pytest.mark.spec("DT-1", "G-08")
def test_indeterminate_hpml_keeps_the_register_row_unvalidated(hrt):
    _determine(hrt, "AR-05", CR, "indeterminate")
    row = hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)[0]
    assert row["hpml"] is None
    assert [b.code for b in check(hrt, "G-08", "", quarter=QUARTER).blockers] == ["G08_ROW_NOT_VALID"]


@pytest.mark.spec("108", "123", "MI-2")
def test_hmda_does_not_export_reg_b_marital_status_or_a_non_applicant(hrt):
    _row(hrt, "party", "P2")
    _row(hrt, "application_party", "AP2", application_id=APP, party_id="P2")
    _fact(hrt, "application_party", "AP2", "role", "authorized_signer")
    monitoring.record(hrt, APP, PARTY, {"marital_status": "married"}, by="u-compliance", user_roles=COMPLIANCE)
    # A historical restricted row may predate the current recipient guard.
    _row(hrt, "monitoring_information", "historical-p2", application_id=APP, party_id="P2")
    hrt.store.set(
        "monitoring_information",
        "historical-p2",
        "sex",
        "male",
        source="applicant_stated",
        collected_by="u-compliance",
        change_reason="historical fixture",
        restricted_ok=True,
    )
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    assert row["monitoring"] == {PARTY: {"sex": "female"}}


@pytest.mark.spec("080")
def test_validate_row_names_each_missing_field(hrt):
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    row["census_tract"] = None
    row["income_thousands"] = ""
    row["monitoring"] = {}
    row["uli"] = row["uli"][:-1] + ("0" if row["uli"][-1] != "0" else "1")
    assert hmda.validate_row(row) == [
        "census_tract is missing",
        "income_thousands is missing",
        "uli has a wrong check digit",
        "monitoring is missing",
    ]


@pytest.mark.spec("080")
def test_row_is_refused_for_a_loan_that_is_not_reportable_or_not_final(hrt):
    _determine(hrt, "AR-08", CR, "excluded", exclusion_reason="under_minimum_amount")
    with pytest.raises(Exception, match="not reportable"):
        hmda.build_row(hrt, CR, by="u", user_roles=COMPLIANCE)


@pytest.mark.spec("080", "127")
def test_underwriter_cannot_build_a_row_with_monitoring_information(hrt):
    with pytest.raises(RestrictedError):
        hmda.build_row(hrt, CR, by="u-underwriter", user_roles=["underwriter"])
    refused = [r for r in monitoring.access_log_of(hrt, APP) if not r.allowed]
    assert len(refused) == 1
    assert refused[0].user_id == "u-underwriter"
    assert refused[0].action == "read"
    with pytest.raises(RestrictedError):
        hmda.build_quarter(hrt, QUARTER, by="u-underwriter", user_roles=["underwriter"])


# -- G-08 -----------------------------------------------------------------------------------------


@pytest.mark.spec("G-08")
def test_g08_is_registered():
    assert "G-08" in GATES
    assert g08_module.register_lock_gate is GATES["G-08"]


@pytest.mark.spec("080", "G-08")
def test_a_request_that_became_excluded_does_not_stay_in_the_quarter(hrt):
    assert len(hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)) == 1
    _determine(hrt, "AR-08", CR, "excluded", exclusion_reason="under_minimum_amount")
    assert [b.code for b in check(hrt, "G-08", "", quarter=QUARTER).blockers] == ["G08_ROW_STALE"]
    assert hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE) == []
    assert hrt.conn.execute("SELECT count(*) FROM hmda_register_row").fetchone()[0] == 0
    assert check(hrt, "G-08", "", quarter=QUARTER).passed


@pytest.mark.spec("080", "G-08")
def test_documented_exclusion_removes_an_existing_register_row(hrt):
    hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
    hmda.document_exclusion(hrt, CR, "Not a covered loan.", by="u-compliance")
    g08_module.lock_quarter(hrt, QUARTER, by="u-compliance")
    assert hrt.conn.execute("SELECT count(*) FROM hmda_register_row").fetchone()[0] == 0


@pytest.mark.spec("G-08", "080")
def test_a_missing_row_blocks_the_lock_and_a_complete_row_lets_it_pass(hrt):
    result = check(hrt, "G-08", "", quarter=QUARTER)
    assert [b.code for b in result.blockers] == ["G08_ROW_MISSING"]
    with pytest.raises(ControlError, match="G08_ROW_MISSING"):
        g08_module.lock_quarter(hrt, QUARTER, by="u-compliance")
    rows = hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
    assert len(rows) == 1
    assert check(hrt, "G-08", "", quarter=QUARTER).passed
    g08_module.lock_quarter(hrt, QUARTER, by="u-compliance")
    assert hmda.is_locked(hrt, QUARTER)
    assert [b.code for b in check(hrt, "G-08", "", quarter=QUARTER).blockers] == ["G08_ALREADY_LOCKED"]
    with pytest.raises(ControlError, match="locked"):
        hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)


@pytest.mark.spec("G-08")
def test_a_row_with_a_missing_field_blocks_the_lock_and_a_documented_exclusion_lets_it_pass(hrt):
    # A second loan with no collateral facts: its row can not be complete.
    _row(hrt, "application", "APP2")
    _fact(hrt, "application", "APP2", "action_taken", "denied", source="system_derived")
    _fact(hrt, "application", "APP2", "status", "denied", source="system_derived")
    _fact(hrt, "application", "APP2", "action_taken_date", date(2027, 3, 20), source="system_derived")
    _add_request(hrt, "CR2", "APP2")
    hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
    result = check(hrt, "G-08", "", quarter=QUARTER)
    assert [b.code for b in result.blockers] == ["G08_ROW_NOT_VALID"]
    assert "CR2" in result.blockers[0].text
    with pytest.raises(ControlError):
        g08_module.lock_quarter(hrt, QUARTER, by="u-compliance")
    hmda.document_exclusion(hrt, "CR2", "Reviewed by compliance: the loan is outside the institution scope.", by="u-c")
    assert check(hrt, "G-08", "", quarter=QUARTER).passed
    g08_module.lock_quarter(hrt, QUARTER, by="u-compliance")


@pytest.mark.spec("G-08")
def test_an_indeterminate_or_absent_ar08_blocks_and_another_quarter_is_not_checked(hrt):
    _determine(hrt, "AR-08", CR, "indeterminate")
    assert [b.code for b in check(hrt, "G-08", "", quarter=QUARTER).blockers] == ["AR-08_INDETERMINATE"]
    assert check(hrt, "G-08", "", quarter="2027Q2").passed
    assert [b.code for b in check(hrt, "G-08", "", quarter="2027-Q1").blockers] == ["G08_QUARTER_INVALID"]


def test_quarter_bounds():
    assert hmda.quarter_bounds("2027Q1") == (date(2027, 1, 1), date(2027, 3, 31))
    assert hmda.quarter_bounds("2027Q4") == (date(2027, 10, 1), date(2027, 12, 31))


# -- the YBS report and the lineage ---------------------------------------------------------------


def _book(rt, loan_id, *, flags, amount, credit_request_id=CR, determination_id=None):
    _row(rt, "loan", loan_id, credit_request_id=credit_request_id)
    determination = {"rule_id": "AR-14", "details": flags}
    if determination_id is not None:
        determination["determination_id"] = determination_id
    content = {"determinations": [determination], "term_sets": {"booked": {"amount": amount, "rate": "6.250"}}}
    rt.conn.execute(
        "INSERT INTO origination_snapshot (loan_id, written_at, written_by, content) VALUES (?,?,?,?)",
        (loan_id, rt.clock.now().isoformat(), "u-book", json.dumps(content)),
    )


@pytest.mark.spec("104")
def test_ybs_report_equals_the_snapshots_after_a_fact_changes(hrt):
    _fact(hrt, "party", PARTY, "date_of_birth", date(1995, 5, 5))
    _determine(hrt, "AR-14", CR, "ybs", young=True, beginning=False, small=True)
    _book(hrt, "LN1", flags={"young": True, "beginning": False, "small": True}, amount="250000.00")
    _row(hrt, "credit_request", "CR9", application_id=APP)
    _book(
        hrt,
        "LN2",
        flags={"young": False, "beginning": False, "small": False},
        amount="100000.00",
        credit_request_id="CR9",
    )
    before = ybs.ybs_report(hrt, date(2027, 1, 1), date(2027, 3, 31))
    assert before["loans"] == 2
    assert before["amount"] == Decimal("350000.00")
    assert before["young"] == {"count": 1, "amount": Decimal("250000.00")}
    assert before["beginning"] == {"count": 0, "amount": Decimal(0)}
    assert before["small"]["count"] == 1
    assert before["any_flag"]["count"] == 1
    assert before["no_flag"] == {"count": 1, "amount": Decimal("100000.00")}
    assert before["unflagged"] == []
    # The party gets older: the facts and the current determination change. The snapshots do not.
    _fact(hrt, "party", PARTY, "date_of_birth", date(1960, 1, 1))
    _determine(hrt, "AR-14", CR, "not_ybs", young=False, beginning=False, small=False)
    assert ybs.ybs_report(hrt, date(2027, 1, 1), date(2027, 3, 31)) == before
    assert ybs.ybs_report(hrt, date(2027, 4, 1), date(2027, 6, 30))["loans"] == 0


@pytest.mark.spec("104", "AR-14")
@pytest.mark.parametrize("details", [{}, {"young": True, "beginning": False, "small": True}])
def test_ybs_report_leaves_out_a_loan_with_ar14_not_applicable(hrt, details):
    """The second case is an approved override to `not_applicable`: the details keep the flags.

    The snapshot also holds the AR-14 result of another credit request. It does not count for this loan.
    """
    _row(hrt, "loan", "LN4", credit_request_id=CR)
    content = {
        "credit_request_id": CR,
        "determinations": [
            {
                "rule_id": "AR-14",
                "subject_id": "CR-OTHER",
                "effective_outcome": "ybs",
                "details": {"young": True, "beginning": True, "small": True},
            },
            {"rule_id": "AR-14", "subject_id": CR, "effective_outcome": "not_applicable", "details": details},
        ],
        "term_sets": {"booked": {"amount": "90000.00"}},
    }
    hrt.conn.execute(
        "INSERT INTO origination_snapshot (loan_id, written_at, written_by, content) VALUES (?,?,?,?)",
        ("LN4", hrt.clock.now().isoformat(), "u-book", json.dumps(content)),
    )
    report = ybs.ybs_report(hrt, date(2027, 1, 1), date(2027, 3, 31))
    assert report["unflagged"] == []
    assert report["loans"] == 0
    assert report["amount"] == Decimal(0)
    assert report["any_flag"]["count"] == report["no_flag"]["count"] == 0


@pytest.mark.spec("104")
def test_ybs_report_lists_a_snapshot_without_flags(hrt):
    _row(hrt, "loan", "LN3", credit_request_id=CR)
    hrt.conn.execute(
        "INSERT INTO origination_snapshot (loan_id, written_at, written_by, content) VALUES (?,?,?,?)",
        ("LN3", hrt.clock.now().isoformat(), "u-book", "{}"),
    )
    report = ybs.ybs_report(hrt, date(2027, 1, 1), date(2027, 3, 31))
    assert report["unflagged"] == ["LN3"]
    assert report["loans"] == 0


@pytest.mark.spec("IC-4")
def test_lineage_of_a_rate_spread_value_reaches_a_fact_with_a_source(hrt):
    found = lineage.lineage_of_report_value(hrt, "hmda", CR, "rate_spread")
    assert found.value == "2.100"
    assert found.fact.source == "system_derived"
    assert found.fact.collected_by == "setup"
    assert found.lineage.determination.rule_id == "AR-05"
    keys = [f.key for f in found.lineage.all_facts()]
    assert f"pricing_terms:{PRICING}:rate_spread" in keys
    # the earlier determination AR-03 is reached through `outcomes_read`
    assert [e.determination.rule_id for e in found.lineage.earlier] == ["AR-03"]
    assert f"credit_request:{CR}:note_amount" in keys


@pytest.mark.spec("IC-4")
def test_lineage_follows_the_earlier_determinations_to_any_depth(hrt):
    occupancy_id = _fact_id(hrt, "collateral", COL, "occupancy")
    _determine(hrt, "AR-01", CR, "consumer", facts_read={f"collateral:{COL}:occupancy": occupancy_id})
    _determine(hrt, "AR-03", CR, "covered", outcomes_read={f"AR-01:{CR}": "consumer"})
    _determine(hrt, "AR-05", CR, "hpml", outcomes_read={f"AR-03:{CR}": "covered"})
    top = determinations.current(hrt.conn, "AR-05", CR)
    tree = lineage.lineage(hrt, top.determination_id)
    assert [e.determination.rule_id for e in tree.earlier] == ["AR-03"]
    assert [e.determination.rule_id for e in tree.earlier[0].earlier] == ["AR-01"]
    assert f"collateral:{COL}:occupancy" in [f.key for f in tree.all_facts()]
    with pytest.raises(FactError):
        lineage.lineage(hrt, 99999)


@pytest.mark.spec("IC-4")
def test_lineage_of_register_facts_and_a_ybs_flag(hrt):
    tract = lineage.lineage_of_report_value(hrt, "hmda", CR, "census_tract")
    assert tract.fact.key == f"collateral:{COL}:census_tract" and tract.lineage is None
    purpose = lineage.lineage_of_report_value(hrt, "hmda", CR, "loan_purpose")
    assert purpose.lineage.determination.rule_id == "AR-08"
    income = lineage.lineage_of_report_value(hrt, "hmda", CR, "income_thousands")
    assert income.fact.key == f"financial_statement:{STATEMENT}:income_relied_on"
    _fact(hrt, "party", PARTY, "date_of_birth", date(1995, 5, 5))
    _determine(
        hrt,
        "AR-14",
        CR,
        "ybs",
        young=True,
        beginning=False,
        small=False,
        facts_read={f"party:{PARTY}:date_of_birth": _fact_id(hrt, "party", PARTY, "date_of_birth")},
    )
    _book(hrt, "LN1", flags={"young": True, "beginning": False, "small": False}, amount="1.00")
    young = lineage.lineage_of_report_value(hrt, "ybs", "LN1", "young")
    assert young.value is True
    assert f"party:{PARTY}:date_of_birth" in [f.key for f in young.lineage.all_facts()]
    with pytest.raises(FactError):
        lineage.lineage_of_report_value(hrt, "ybs", "LN1", "colour")
    with pytest.raises(FactError):
        lineage.lineage_of_report_value(hrt, "other", "x", "y")


@pytest.mark.spec("IC-4")
def test_register_lineage_uses_the_same_collateral_as_the_row(hrt):
    _row(hrt, "collateral", "COL0")
    _row(hrt, "collateral_link", "CL0", credit_request_id=CR, collateral_id="COL0")
    _fact(hrt, "collateral", "COL0", "census_tract", "00000000000")
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    found = lineage.lineage_of_report_value(hrt, "hmda", CR, "census_tract")
    assert found.value == row["census_tract"]
    assert found.fact.key == f"collateral:{COL}:census_tract"


@pytest.mark.spec("IC-4")
def test_register_income_lineage_uses_the_same_statement_and_rounding_as_the_row(hrt):
    _fact(hrt, "financial_statement", STATEMENT, "period_end", date(2026, 12, 31))
    _row(hrt, "financial_statement", "FS9", party_id=PARTY)
    _fact(hrt, "financial_statement", "FS9", "period_end", date(2025, 12, 31))
    _fact(hrt, "financial_statement", "FS9", "income_relied_on", Decimal("1.00"))
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    found = lineage.lineage_of_report_value(hrt, "hmda", CR, "income_thousands")
    assert found.fact.key == f"financial_statement:{STATEMENT}:income_relied_on"
    assert found.value == row["income_thousands"] == "86"


@pytest.mark.spec("IC-4")
def test_lineage_does_not_follow_a_determination_written_later_at_the_same_time(hrt):
    top = determinations.current(hrt.conn, "AR-05", CR)
    original = determinations.current(hrt.conn, "AR-03", CR)
    _determine(hrt, "AR-03", CR, "exempt")
    assert (
        lineage.lineage(hrt, top.determination_id).earlier[0].determination.determination_id
        == original.determination_id
    )


# -- the interface batches ------------------------------------------------------------------------


@pytest.mark.spec("IC-5")
@pytest.mark.parametrize("record", [None, {"amount": "NaN"}, {"amount": "Infinity"}])
def test_a_batch_with_an_unusable_record_is_held(hrt, record):
    batch = interfaces.build_batch(hrt, "test", [{"amount": "1.00"}], "amount")
    assert interfaces.receive_batch(hrt, batch.batch_id, [record]).status == "held"


def _records(count):
    return [{"loan_id": f"L{n}", "amount": f"{n}00.50"} for n in range(1, count + 1)]


@pytest.mark.spec("IC-5")
def test_a_batch_with_one_record_dropped_is_held(hrt):
    batch = interfaces.build_batch(hrt, "core_booked_loans", _records(3), "amount")
    assert (batch.record_count, batch.control_total, batch.status) == (3, Decimal("601.50"), "built")
    interfaces.mark_sent(hrt, batch.batch_id)
    received = interfaces.receive_batch(hrt, batch.batch_id, _records(3)[:2])
    assert received.status == "held"
    with pytest.raises(ControlError):
        interfaces.receive_batch(hrt, batch.batch_id, _records(3))


@pytest.mark.spec("IC-5")
def test_a_complete_batch_is_accepted_and_a_changed_amount_is_held(hrt):
    good = interfaces.build_batch(hrt, "core_booked_loans", _records(3), "amount")
    assert interfaces.receive_batch(hrt, good.batch_id, _records(3)).status == "accepted"
    other = interfaces.build_batch(hrt, "core_booked_loans", _records(3), "amount")
    changed = _records(3)
    changed[1]["amount"] = "200.51"
    assert interfaces.receive_batch(hrt, other.batch_id, changed).status == "held"
    empty = interfaces.build_batch(hrt, "x", [], "amount")
    assert (empty.record_count, empty.control_total) == (0, Decimal(0))
    with pytest.raises(FactError):
        interfaces.build_batch(hrt, "x", [{"amount": "abc"}], "amount")


@pytest.mark.spec("IC-5")
def test_the_core_export_of_booked_loans_round_trips_through_csv(hrt):
    _book(hrt, "LN1", flags={"young": False, "beginning": False, "small": False}, amount="250000.00")
    batch, text = interfaces.export_booked_loans(hrt)
    assert text.splitlines()[0] == "loan_id,credit_request_id,amount,rate,booked_at"
    assert batch.record_count == 1 and batch.control_total == Decimal("250000.00")
    received = interfaces.from_csv(text)
    assert interfaces.receive_batch(hrt, batch.batch_id, received).status == "accepted"
    dropped = interfaces.build_batch(hrt, "core_booked_loans", received, "amount")
    assert interfaces.receive_batch(hrt, dropped.batch_id, []).status == "held"


# -- the board report -----------------------------------------------------------------------------


@pytest.mark.spec("IC-6")
def test_board_report_lists_an_override_an_exception_and_a_compensating_control(hrt):
    _determine(hrt, "AR-10", APP, "indeterminate")
    found = determinations.current(hrt.conn, "AR-10", APP)
    override_id = determinations.request_override(
        hrt.conn, found.determination_id, "farmer_rancher_aquatic", "Documented by the credit officer.", "u-a"
    )
    determinations.approve_override(hrt.conn, override_id, "u-b", "credit committee", hrt.clock)
    _row(hrt, "credit_decision", "D1", application_id=APP)
    _fact(hrt, "credit_decision", "D1", "decided_at", hrt.clock.now(), source="system_derived")
    _fact(
        hrt, "credit_decision", "D1", "exceptions", [{"standard": "DSCR", "approver": "u-b"}], source="system_derived"
    )
    hrt.conn.execute(
        "INSERT INTO compensating_control (control_id, application_id, duty_pair, reason, approved_by, approved_at)"
        " VALUES ('CC1', ?, 'order_valuation_vs_decide', 'Small office.', 'u-b', ?)",
        (APP, hrt.clock.now().isoformat()),
    )
    items = board.overrides_and_exceptions(hrt, date(2027, 1, 1), date(2027, 3, 31))
    assert [i["kind"] for i in items] == ["compensating_control", "decision_exception", "determination_override"]
    override = items[2]
    assert override["subject"] == APP
    assert override["details"]["rule_id"] == "AR-10"
    assert override["details"]["original_outcome"] == "indeterminate"
    assert override["details"]["outcome"] == "farmer_rancher_aquatic"
    assert override["details"]["approved_by"] == "u-b"
    assert items[1]["details"]["exception"]["standard"] == "DSCR"
    assert board.overrides_and_exceptions(hrt, date(2027, 1, 1), date(2027, 3, 31)) == items
    assert board.overrides_and_exceptions(hrt, date(2027, 4, 1), date(2027, 6, 30)) == []


@pytest.mark.spec("104", "AR-14")
@pytest.mark.parametrize(
    "flags",
    [
        {"young": True, "beginning": False, "small": True},
        {"young": "unknown", "beginning": False, "small": True},
    ],
)
def test_ybs_unresolved_snapshot_never_counts_stale_flags(hrt, flags):
    _row(hrt, "loan", "UNRESOLVED", credit_request_id=CR)
    content = {
        "credit_request_id": CR,
        "determinations": [
            {"rule_id": "AR-14", "subject_id": CR, "effective_outcome": "indeterminate", "details": flags}
        ],
        "term_sets": {"booked": {"amount": "200000.00"}},
    }
    hrt.conn.execute(
        "INSERT INTO origination_snapshot (loan_id, written_at, written_by, content) VALUES (?,?,?,?)",
        ("UNRESOLVED", hrt.clock.now().isoformat(), "u-book", json.dumps(content)),
    )
    report = ybs.ybs_report(hrt, date(2027, 1, 1), date(2027, 3, 31))
    assert report["loans"] == 0 and report["unflagged"] == ["UNRESOLVED"]
    assert report["amount"] == Decimal(0)


@pytest.mark.spec("104", "AR-14")
def test_ybs_report_requires_strict_boolean_flags_even_for_decided_scope(hrt):
    _row(hrt, "loan", "MALFORMED", credit_request_id=CR)
    content = {
        "credit_request_id": CR,
        "determinations": [
            {
                "rule_id": "AR-14",
                "subject_id": CR,
                "effective_outcome": "ybs",
                "details": {"young": "unknown", "beginning": False, "small": True},
            }
        ],
        "term_sets": {"booked": {"amount": "200000.00"}},
    }
    hrt.conn.execute(
        "INSERT INTO origination_snapshot (loan_id, written_at, written_by, content) VALUES (?,?,?,?)",
        ("MALFORMED", hrt.clock.now().isoformat(), "u-book", json.dumps(content)),
    )
    report = ybs.ybs_report(hrt, date(2027, 1, 1), date(2027, 3, 31))
    assert report["loans"] == 0 and report["unflagged"] == ["MALFORMED"]


@pytest.mark.spec("104", "AR-14")
def test_ybs_report_keeps_legacy_boolean_snapshot_without_outcome(hrt):
    _book(hrt, "LEGACY", flags={"young": True, "beginning": False, "small": True}, amount="200000.00")
    report = ybs.ybs_report(hrt, date(2027, 1, 1), date(2027, 3, 31))
    assert report["loans"] == 1 and report["young"]["count"] == 1 and not report["unflagged"]


@pytest.mark.spec("104", "AR-14")
def test_ybs_report_counts_consumer_producer_and_excludes_verified_nonfarmer(hrt):
    for loan, outcome, details in (
        ("FARMER", "ybs", {"young": True, "beginning": False, "small": True}),
        ("NONFARM", "not_applicable", {}),
    ):
        _row(hrt, "loan", loan, credit_request_id=CR)
        content = {
            "credit_request_id": CR,
            "determinations": [
                {"rule_id": "AR-01", "subject_id": CR, "effective_outcome": "consumer"},
                {"rule_id": "AR-14", "subject_id": CR, "effective_outcome": outcome, "details": details},
            ],
            "term_sets": {"booked": {"amount": "200000.00"}},
        }
        hrt.conn.execute(
            "INSERT INTO origination_snapshot (loan_id, written_at, written_by, content) VALUES (?,?,?,?)",
            (loan, hrt.clock.now().isoformat(), "u-book", json.dumps(content)),
        )
    report = ybs.ybs_report(hrt, date(2027, 1, 1), date(2027, 3, 31))
    assert report["loans"] == 1 and report["young"]["count"] == 1 and not report["unflagged"]


@pytest.mark.spec("104", "AR-14")
@pytest.mark.parametrize("determinations", [None, "bad", [{"rule_id": "AR-14", "details": None}]])
def test_ybs_malformed_snapshot_evidence_is_unflagged(determinations):
    content = {"determinations": determinations}
    assert ybs.snapshot_flags(content) is None
    assert not ybs.snapshot_not_applicable(content)


@pytest.mark.spec("104", "AR-14")
def test_ybs_scoped_snapshot_cannot_use_override_as_scope_proof():
    item = {
        "rule_id": "AR-14",
        "outcome": "indeterminate",
        "effective_outcome": "ybs",
        "details": {"scope_status": "included", "young": True, "beginning": False, "small": False},
    }
    assert ybs.snapshot_flags({"determinations": [item]}) is None
    item.update(effective_outcome="not_applicable", details={"scope_status": "excluded"})
    assert not ybs.snapshot_not_applicable({"determinations": [item]})
