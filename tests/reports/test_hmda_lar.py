"""The HMDA register file: the layout of the filing guide, the codes and the gap list (finding F-20)."""

import csv
import re
from pathlib import Path

import pytest

from los import monitoring
from los.errors import FactError, RestrictedError, WorkflowError
from los.reports import hmda
from los.reports.hmda_fig_layout import load_guide
from los.workflow.gates.g08 import lock_quarter
from tests.reports.test_compliance_file import REFERENCE_DIR, book_a_home_loan, run
from tests.reports.test_reports import (  # noqa: F401 - `hrt` is a fixture
    APP,
    COMPLIANCE,
    CR,
    LEI,
    PARTY,
    _determine,
    _fact,
    _row,
    hrt,
)

ROOT = Path(__file__).resolve().parents[2]
YEAR = "2027"
QUARTERS = [f"{YEAR}Q{number}" for number in range(1, 5)]


def layout_of_the_guide() -> dict[int, dict[int, tuple[str, set[str]]]]:
    """`{record: {field number: (name, codes)}}` from the field reference of the plan."""
    (path,) = ROOT.glob("plans/**/reference/hmda-lar-fields.md")
    found: dict[int, dict] = {1: {}, 2: {}}
    record = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            record = 1 if line.startswith("## Table 1") else 2 if line.startswith("## Table 2") else 0
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if record and line.startswith("| ") and cells[0].isdigit():
            codes = {code for code in cells[3].replace(" ", "").split(",") if code}
            name = (
                re.sub(r"\s+\(footnote \d\)", "", cells[1]).replace("’", "'").replace(" – Value is " + str(record), "")
            )
            found[record][int(cells[0])] = (name, codes)
    return found


GUIDE = layout_of_the_guide()


def codes_table() -> list[dict[str, str]]:
    with (REFERENCE_DIR / "hmda_fig_codes.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def fields_of(content: str) -> list[list[str]]:
    assert content.endswith("\n")
    return [line.split("|") for line in content[:-1].split("\n")]


def gap_numbers(found: dict, record: int = 2) -> set[int]:
    return {gap["field_number"] for gap in found["gaps"] if gap["record"] == record}


def make(rt, *, draft=False, roles=COMPLIANCE) -> dict:
    return hmda.lar_file(rt, YEAR, by="u-compliance", user_roles=roles, draft=draft)


def lock_the_year(rt) -> None:
    for quarter in QUARTERS:
        hmda.build_quarter(rt, quarter, by="u-compliance", user_roles=COMPLIANCE)
        lock_quarter(rt, quarter, by="u-compliance")


# -- the table of codes ---------------------------------------------------------------------------


def test_the_table_has_each_field_of_the_guide_in_order():
    assert (len(GUIDE[1]), len(GUIDE[2])) == (15, 110)
    layout = hmda.load_layout(REFERENCE_DIR)
    for record, wanted in GUIDE.items():
        assert [item.number for item in layout[record]] == list(wanted)
        assert [item.name for item in layout[record]] == [name for name, _ in wanted.values()]


def test_each_code_of_the_table_is_a_code_of_the_guide():
    for line in codes_table():
        if line["fig_code"]:
            assert line["fig_code"] in GUIDE[int(line["record"])][int(line["field_number"])][1], line


@pytest.mark.parametrize(
    ("register_value", "internal"),
    [
        ("loan_purpose", {"home_purchase", "home_improvement", "refinancing", "other"}),
        ("business_purpose_flag", {"true", "false"}),
        ("lien_status", {"1", "2"}),
        ("action_taken", None),
        ("occupancy", None),
        ("sex", None),
    ],
)
def test_each_internal_code_of_a_register_field_has_a_row(rt, register_value, internal):
    if internal is None:
        code_set = {
            "action_taken": "ActionTaken",
            "occupancy": "collateral.occupancy",
            "sex": "monitoring_information.sex",
        }[register_value]
        internal = {item.code for item in rt.catalog.codes(code_set)}
    found = {line["internal_code"] for line in codes_table() if line["register_value"] == register_value}
    assert internal - found == set()


def test_the_action_codes_are_the_external_codes_of_the_code_set(rt):
    table = {
        line["internal_code"]: line["fig_code"]
        for line in codes_table()
        if (line["record"], line["field_number"]) == ("2", "11")
    }
    assert table == {item.code: item.external_code for item in rt.catalog.codes("ActionTaken")}


def test_each_register_value_of_a_row_has_a_field_in_the_table(hrt):  # noqa: F811
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    sources = {line["register_value"] for line in codes_table()}
    # Identity and protected payload metadata are not output cells. Derived source cells must use actual positions.
    others = {
        "application_id",
        "credit_request_id",
        "hpml",
        "action_taken_external",
        "monitoring",
        "applicant_slots",
        "fig_values",
    }
    assert set(row) - others <= sources
    assert row["applicant_slots"]["applicant_id"] == PARTY
    assert row["applicant_slots"]["co_applicant_state"] == "none"
    assert set(map(int, row["fig_values"])) <= set(GUIDE[2])
    assert all(len(cell) == 2 and all(isinstance(part, str) for part in cell) for cell in row["fig_values"].values())


# -- the file -------------------------------------------------------------------------------------


@pytest.mark.spec("080", "G-08")
def test_a_year_with_an_open_quarter_gives_no_file(hrt):  # noqa: F811
    with pytest.raises(WorkflowError, match="2027Q1"):
        make(hrt)
    lock_quarter(hrt, "2027Q2", by="u-compliance")
    with pytest.raises(WorkflowError, match="not locked"):
        make(hrt)


def test_a_text_that_is_not_a_year_is_refused(hrt):  # noqa: F811
    for text in ("27", "2027Q1", "year", ""):
        with pytest.raises(FactError):
            hmda.lar_file(hrt, text, by="u-compliance", user_roles=COMPLIANCE, draft=True)


@pytest.mark.spec("080")
def test_a_draft_file_has_the_word_draft_and_the_layout_of_the_guide(hrt):  # noqa: F811
    _fact(hrt, "credit_request", CR, "reverse_mortgage", False)
    found = make(hrt, draft=True)
    assert (found["draft"], found["file_name"]) == (True, "hmda-lar-2027-DRAFT.txt")
    sheet, line = fields_of(found["content"])
    assert found["line_count"] == 2
    assert (len(sheet), len(line)) == (15, 110)
    assert (sheet[0], sheet[2], sheet[3], sheet[12], sheet[14]) == ("1", "2027", "4", "1", LEI)
    assert sheet[1] == "Demonstration Farm Credit, ACA"
    assert (found["guide"]["year"], found["guide"]["version"], found["filing_review"]) == (2027, "1.0", "edits_pending")
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    wanted = {
        1: "2",
        2: LEI,
        3: row["uli"],
        4: "20270110",
        6: "1",
        9: "1",
        10: "250000.00",
        11: "1",
        12: "20270215",
        18: "12345678901",
        25: "5",
        32: "4",
        41: "8",
        50: "4",
        51: "2",
        52: "5",
        54: "4",
        56: "9999",
        57: "86",
        59: "2.100",
        61: "1",
        63: "9999",
        66: "10",
        68: "10",
        108: "2",
        110: "2",
    }
    assert {number: text for number, text in enumerate(line, 1) if text} == wanted


@pytest.mark.spec("080")
def test_each_empty_required_field_is_in_the_gap_list_not_each_legal_blank(hrt):  # noqa: F811
    found = make(hrt, draft=True)
    sheet, line = fields_of(found["content"])
    assert gap_numbers(found, 1) == {number for number, text in enumerate(sheet, 1) if not text}
    legal_blanks = {
        20,
        21,
        22,
        23,
        24,
        26,
        27,
        28,
        29,
        30,
        34,
        35,
        36,
        37,
        38,
        39,
        40,
        42,
        43,
        44,
        45,
        46,
        47,
        48,
        67,
        69,
        70,
        71,
        72,
    }
    empty = {number for number, text in enumerate(line, 1) if not text}
    assert legal_blanks <= empty
    assert gap_numbers(found) == empty - legal_blanks
    reasons = hmda.deferred_reasons()
    by_requirement = {gap["requirement"]: gap["reason"] for gap in found["gaps"] if gap["record"] == 2}
    for requirement in ("106", "107", "110", "111", "113", "116", "117", "118"):
        assert by_requirement[requirement] == reasons[requirement]
    position_reason = {gap["field_number"]: gap["reason"] for gap in found["gaps"] if gap["record"] == 2}
    assert all("t10-hmda-cost-fields" in position_reason[number] for number in range(73, 78))
    assert len({position_reason[number] for number in range(73, 78)}) == 5
    assert "t11-dti" in position_reason[80] and "b03-organization" in position_reason[95]
    assert all(gap["name"] and gap["reason"] for gap in found["gaps"])


@pytest.mark.parametrize(
    ("attribute", "entity", "entity_id", "value", "number"),
    [
        ("occupancy", "collateral", "COL1", "not_a_dwelling", 9),
        ("census_tract", "collateral", "COL1", "tract 12", 18),
    ],
)
def test_a_value_with_no_code_of_the_guide_stays_empty(hrt, attribute, entity, entity_id, value, number):  # noqa: F811
    hrt.store.set(entity, entity_id, attribute, value, source="applicant_stated", collected_by="t", change_reason="t")
    found = make(hrt, draft=True)
    assert fields_of(found["content"])[1][number - 1] == ""
    assert number in gap_numbers(found)


def test_with_two_applicants_the_file_does_not_guess_who_is_the_applicant(hrt):  # noqa: F811
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    row["monitoring"] = {"P1": {"sex": "female"}, "P2": {"sex": "male"}}
    row.pop("applicant_slots")  # A stored snapshot written before this step has no collection-role proof.
    content, gaps = hmda.lar_text(hrt, YEAR, [row], withheld=False)
    line = fields_of(content)[1]
    assert (line[50], line[51], line[55]) == ("", "", "")
    assert {51, 52, 56} <= {gap["field_number"] for gap in gaps}


@pytest.mark.spec("080", "108", "109", "127")
def test_two_applicants_fill_distinct_columns_even_when_coapplicant_sorts_first(hrt):  # noqa: F811
    co = "TEST-CO-APPLICANT"
    _row(hrt, "party", co)
    _fact(hrt, "party", co, "party_kind", "individual")
    _row(hrt, "application_party", "A0", application_id=APP, party_id=co)
    _fact(hrt, "application_party", "A0", "role", "co_applicant")
    monitoring.record(
        hrt,
        APP,
        PARTY,
        {"ethnicity": {"categories": ["hispanic_or_latino", "mexican"]}, "race": {"categories": ["white"]}},
        by="tests",
        user_roles=COMPLIANCE,
    )
    monitoring.record(
        hrt,
        APP,
        co,
        {"ethnicity": {"categories": ["not_hispanic_or_latino"]}, "race": {"categories": ["asian"]}, "sex": "male"},
        by="tests",
        user_roles=COMPLIANCE,
    )
    line = fields_of(make(hrt, draft=True)["content"])[1]
    assert [line[n - 1] for n in (19, 20, 25, 33, 41, 51, 52)] == ["1", "11", "2", "5", "2", "2", "1"]


@pytest.mark.spec("080")
def test_fig_reportability_uses_reg_z_spread_evidence_not_hpml(hrt):  # noqa: F811
    _fact(hrt, "credit_request", CR, "reverse_mortgage", False)
    _determine(hrt, "AR-05", CR, "not_hpml")
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    assert row["rate_spread"] is None  # The existing G-08 row retains its separate HPML meaning.
    found = make(hrt, draft=True)
    assert fields_of(found["content"])[1][58] == "2.100"
    _row(hrt, "pricing_terms", "UNRELATED-TERM-VERSION", credit_request_id=CR)
    ambiguous = make(hrt, draft=True)
    assert fields_of(ambiguous["content"])[1][58] == "" and 59 in gap_numbers(ambiguous)


@pytest.mark.spec("080")
def test_proved_application_disposition_is_not_a_missing_cd_or_score(hrt):  # noqa: F811
    _fact(hrt, "application", APP, "status", "withdrawn", source="system_derived")
    _fact(hrt, "application", APP, "action_taken", "withdrawn", source="system_derived")
    outcome = make(hrt, draft=True)
    line = fields_of(outcome["content"])[1]
    assert (line[6], line[58], line[61], line[62], line[63], line[65]) == ("2", "NA", "8888", "8888", "9", "9")
    assert line[72:78] == ["NA"] * 6
    assert not {7, 59, 62, 63, 64, 66, *range(73, 79)} & gap_numbers(outcome)


def test_fig_values_cannot_create_fields_or_claim_unproved_exemption(hrt):  # noqa: F811
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    row["fig_values"].update({"13": ["Street|City\nNew row", ""], "59": ["Exempt", ""]})
    text, gaps = hmda.lar_text(hrt, YEAR, [row], withheld=False)
    sheet, line = fields_of(text)
    assert len(sheet) == 15 and len(line) == 110 and not line[12] and not line[58]
    reasons = {gap["field_number"]: gap["reason"] for gap in gaps if gap["record"] == 2}
    assert "separator" in reasons[13] and "eligibility" in reasons[59]


@pytest.mark.spec("080", "127")
def test_a_locked_year_gives_the_stored_rows_and_logs_the_read(hrt):  # noqa: F811
    lock_the_year(hrt)
    hrt.store.set(
        "collateral", "COL1", "census_tract", "99999999999", source="applicant_stated", collected_by="t",
        change_reason="t",
    )  # fmt: skip
    before = len(monitoring.access_log_of(hrt, APP))
    found = make(hrt)
    assert (found["draft"], found["locked"], found["file_name"]) == (True, True, "hmda-lar-2027-DRAFT.txt")
    line = fields_of(found["content"])[1]
    assert (line[17], line[50]) == ("12345678901", "2")
    log = monitoring.access_log_of(hrt, APP)[before:]
    assert [(item.party_id, item.action, item.allowed) for item in log] == [(PARTY, "read", True)]


@pytest.mark.spec("127", "MI-2")
def test_the_examiner_gets_the_file_with_no_monitoring_value(hrt):  # noqa: F811
    lock_the_year(hrt)
    found = make(hrt, roles=["examiner"])
    assert found["locked"] and found["draft"] and found["redacted"]
    line = fields_of(found["content"])[1]
    assert [line[number - 1] for number in (25, 32, 41, 50, 51, 52, 54, 55, 56)] == [""] * 9
    sex = next(gap for gap in found["gaps"] if gap["field_number"] == 51)
    assert sex["reason"] == hmda.WITHHELD


@pytest.mark.spec("127")
def test_the_examiner_cannot_make_a_draft_of_an_open_quarter(hrt):  # noqa: F811
    with pytest.raises(RestrictedError):
        make(hrt, draft=True, roles=["examiner"])


def test_the_quarters_of_a_year_with_rows(hrt):  # noqa: F811
    found = hmda.quarters_with_rows(hrt)
    assert [(item["quarter"], item["row_count"]) for item in found] == [
        (quarter, 1 if quarter == "2027Q1" else 0) for quarter in QUARTERS
    ]
    assert not any(item["locked"] for item in found)


# -- the booked home loan of the test data --------------------------------------------------------


@pytest.mark.spec("080")
def test_the_file_of_the_booked_home_loan_follows_the_layout(tmp_path):
    db_path, application_id = book_a_home_loan(tmp_path / "booked.sqlite3")

    def check(rt) -> None:
        (item,) = [pair for pair in hmda.final_actions(rt, "2027Q1") if pair[0] == application_id]
        row = hmda.build_row(rt, item[1], by="u-compliance", user_roles=COMPLIANCE)
        found = make(rt, draft=True)
        lines = fields_of(found["content"])
        assert len(lines) == found["line_count"] == 2
        assert [len(line) for line in lines] == [len(GUIDE[1]), len(GUIDE[2])]
        line = lines[1]
        assert (line[0], line[2], line[10]) == ("2", row["uli"], "1")
        assert line[3] == row["application_date"].replace("-", "")
        assert line[11] == row["action_date"].replace("-", "")
        assert line[9] == row["loan_amount"]
        assert (
            line[5]
            == {"home_purchase": "1", "home_improvement": "2", "refinancing": "", "other": "4"}[row["loan_purpose"]]
        )
        assert line[8] == {"principal_residence": "1", "second_residence": "2", "investment": "3"}[row["occupancy"]]
        assert line[60] == ("1" if row["lien_status"] == 1 else "2")
        assert line[109] == ("1" if row["business_purpose_flag"] else "2")
        assert line[56] == (row["income_thousands"] or "")
        metadata = load_guide(rt.reference_dir, YEAR).fields[2]
        gaps = gap_numbers(found)
        for number, text in enumerate(line, 1):
            if text:
                assert number not in gaps, number
            elif not metadata[number - 1].missing.startswith("Blank"):
                assert number in gaps, number
            codes = GUIDE[2][number][1]
            if text and codes and number not in (55, 56, 62, 63):
                assert text in codes, number

    run(db_path, check)


def test_locked_export_preserves_negative_income_in_thousands(hrt):  # noqa: F811
    from decimal import Decimal

    _fact(hrt, "financial_statement", "FS1", "income_relied_on", Decimal("-12500.00"))
    lock_the_year(hrt)
    found = make(hrt, draft=True)
    lines = fields_of(found["content"])
    assert lines[1][56] == "-13"
    assert 57 not in gap_numbers(found)


def test_selected_collateral_county_survives_locked_fig_export(hrt):  # noqa: F811
    import json

    from tests.reports.test_reports import COL

    _fact(hrt, "collateral", COL, "county_fips", "19153")
    fact_id = hrt.store.get("collateral", COL, "county_fips").fact_id
    lock_the_year(hrt)
    stored = hrt.conn.execute(
        "SELECT sources FROM hmda_register_lineage WHERE credit_request_id = ? AND quarter = ?", (CR, "2027Q1")
    ).fetchone()
    assert any(source["kind"] == "fact" and source["id"] == fact_id for source in json.loads(stored[0])["fig:17"])
    _fact(hrt, "collateral", COL, "county_fips", "17017")
    found = make(hrt, draft=True)
    assert fields_of(found["content"])[1][16] == "19153"


def test_uli_letter_suffix_is_rejected_by_register_and_fig_export(hrt):  # noqa: F811
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    invalid = row["uli"][:-2] + "AB"
    row["uli"] = invalid
    assert not hmda.check_uli(invalid)
    assert "uli has a wrong check digit" in hmda.validate_row(row)
    content, gaps = hmda._render(hrt, load_guide(hrt.reference_dir, YEAR), [row], withheld=False)
    assert fields_of(content)[1][2] == ""
    assert any(gap["field_number"] == 3 and gap["record"] == 2 for gap in gaps)


def test_reverse_mortgage_unknown_is_not_false_or_automatic_na(hrt):  # noqa: F811
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    assert "108" not in row["fig_values"]
    assert row["fig_values"]["59"][0] == ""
    assert "reverse" in row["fig_values"]["59"][1].lower()
    _fact(hrt, "credit_request", CR, "reverse_mortgage", False)
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    assert row["fig_values"]["108"] == ["2", ""]
    assert row["fig_values"]["59"][0] not in {"", "NA"}
    _fact(hrt, "credit_request", CR, "reverse_mortgage", True)
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    assert row["fig_values"]["108"] == ["1", ""]
    assert row["fig_values"]["59"] == ["NA", ""]


def test_locked_reverse_scope_does_not_change_after_live_fact_edit(hrt):  # noqa: F811
    _fact(hrt, "credit_request", CR, "reverse_mortgage", True)
    lock_the_year(hrt)
    before = fields_of(make(hrt, draft=True)["content"])[1]
    assert (before[58], before[107]) == ("NA", "1")
    _fact(hrt, "credit_request", CR, "reverse_mortgage", False)
    after = fields_of(make(hrt, draft=True)["content"])[1]
    assert (after[58], after[107]) == ("NA", "1")


def test_locked_export_reports_state_county_conflict_with_unchanged_transmittal(hrt):  # noqa: F811
    from tests.reports.test_reports import COL

    _fact(hrt, "collateral", COL, "address", {"state": "IA", "city": "Ames", "line1": "1 Main", "postal_code": "50010"})
    _fact(hrt, "collateral", COL, "county_fips", "17017")
    lock_the_year(hrt)
    found = make(hrt, draft=True)
    sheet, row = fields_of(found["content"])
    assert sheet[0] == "1" and sheet[14] == LEI
    assert (row[14], row[16]) == ("IA", "17017")
    assert any(item["edit"] == "V716-prefix" for item in found["validation"]["findings"])
    assert any(item["edit"] == "V716" for item in found["validation"]["not_run"])


def test_unknown_reverse_keeps_independent_reg_z_exemption_na(hrt):  # noqa: F811
    _determine(hrt, "AR-03", CR, "exempt_business_or_agricultural_purpose")
    row = hmda.build_row(hrt, CR, by="u-compliance", user_roles=COMPLIANCE)
    assert "108" not in row["fig_values"]
    assert row["fig_values"]["59"] == ["NA", ""]


def test_locked_hmda_scoped_channel_uses_captured_fact_version(hrt):  # noqa: F811
    import json

    _fact(hrt, "application", APP, "channel", "online")
    monitoring.record(
        hrt,
        APP,
        PARTY,
        {
            "sex": "not_provided",
            "applicant_declined": {"sex": True},
            "collected_by_observation_or_surname": {"sex": False},
            "collection_context": {"channel": "online_no_video", "present": True},
        },
        by="u-compliance",
        user_roles=COMPLIANCE,
    )
    row_id = hrt.conn.execute(
        "SELECT id FROM monitoring_information WHERE application_id=? AND party_id=?", (APP, PARTY)
    ).fetchone()[0]
    original = hrt.store.get("monitoring_information", row_id, "collection_context", restricted_ok=True)
    lock_the_year(hrt)
    lineage = json.loads(
        hrt.conn.execute(
            "SELECT sources FROM hmda_register_lineage WHERE credit_request_id=? AND quarter='2027Q1'", (CR,)
        ).fetchone()[0]
    )
    assert any(source["id"] == original.fact_id for source in lineage[f"monitoring:{PARTY}:collection_context"])
    assert fields_of(make(hrt)["content"])[1][50] == "3"
    monitoring.record(
        hrt,
        APP,
        PARTY,
        {"collection_context": {"channel": "online_video", "present": True}},
        by="u-compliance",
        user_roles=COMPLIANCE,
    )
    assert fields_of(make(hrt)["content"])[1][50] == "3"
    redacted = make(hrt, roles=["examiner"])
    assert fields_of(redacted["content"])[1][50] == ""
    from los.reports.lineage import lineage_of_report_value

    key = f"monitoring:{PARTY}:collection_context"
    with pytest.raises(RestrictedError):
        lineage_of_report_value(hrt, "hmda", CR, key, by="u-exam", user_roles=("examiner",), quarter="2027Q1")
    captured = lineage_of_report_value(hrt, "hmda", CR, key, by="u-compliance", user_roles=COMPLIANCE, quarter="2027Q1")
    assert captured.fact.fact_id == original.fact_id
    assert captured.value == {"channel": "online_no_video", "present": True}
