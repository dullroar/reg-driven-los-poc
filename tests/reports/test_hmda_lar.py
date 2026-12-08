"""The HMDA register file: the layout of the filing guide, the codes and the gap list (finding F-20)."""

import csv
import re
from pathlib import Path

import pytest

from los import monitoring
from los.errors import FactError, RestrictedError, WorkflowError
from los.reports import hmda
from los.workflow.gates.g08 import lock_quarter
from tests.reports.test_compliance_file import REFERENCE_DIR, book_a_home_loan, run
from tests.reports.test_reports import APP, COMPLIANCE, CR, LEI, PARTY, hrt  # noqa: F401 - `hrt` is a fixture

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
    # The first two are IDs. `hpml` decides the rate spread, and the external action code is in the table.
    others = {"application_id", "credit_request_id", "hpml", "action_taken_external", "monitoring"}
    assert set(row) - others <= sources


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
    found = make(hrt, draft=True)
    assert (found["draft"], found["file_name"]) == (True, "hmda-lar-2027-DRAFT.txt")
    sheet, line = fields_of(found["content"])
    assert found["line_count"] == 2
    assert (len(sheet), len(line)) == (15, 110)
    assert (sheet[0], sheet[2], sheet[3], sheet[12], sheet[14]) == ("1", "2027", "4", "1", LEI)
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
        110: "2",
    }
    assert {number: text for number, text in enumerate(line, 1) if text} == wanted


@pytest.mark.spec("080")
def test_each_empty_field_is_in_the_gap_list_with_its_reason(hrt):  # noqa: F811
    found = make(hrt, draft=True)
    sheet, line = fields_of(found["content"])
    assert gap_numbers(found, 1) == {number for number, text in enumerate(sheet, 1) if not text}
    assert gap_numbers(found) == {number for number, text in enumerate(line, 1) if not text}
    reasons = hmda.deferred_reasons()
    by_requirement = {gap["requirement"]: gap["reason"] for gap in found["gaps"] if gap["record"] == 2}
    for requirement in ("106", "107", "110", "111", "113", "114", "116", "117", "118", "119"):
        assert by_requirement[requirement] == reasons[requirement]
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
    content, gaps = hmda.lar_text(hrt, YEAR, [row], withheld=False)
    line = fields_of(content)[1]
    assert (line[50], line[51], line[55]) == ("", "", "")
    assert {51, 52, 56} <= {gap["field_number"] for gap in gaps}


@pytest.mark.spec("080", "127")
def test_a_locked_year_gives_the_stored_rows_and_logs_the_read(hrt):  # noqa: F811
    lock_the_year(hrt)
    hrt.store.set(
        "collateral", "COL1", "census_tract", "99999999999", source="applicant_stated", collected_by="t",
        change_reason="t",
    )  # fmt: skip
    before = len(monitoring.access_log_of(hrt, APP))
    found = make(hrt)
    assert (found["draft"], found["file_name"]) == (False, "hmda-lar-2027.txt")
    line = fields_of(found["content"])[1]
    assert (line[17], line[50]) == ("12345678901", "2")
    log = monitoring.access_log_of(hrt, APP)[before:]
    assert [(item.party_id, item.action, item.allowed) for item in log] == [(PARTY, "read", True)]


@pytest.mark.spec("127", "MI-2")
def test_the_examiner_gets_the_file_with_no_monitoring_value(hrt):  # noqa: F811
    lock_the_year(hrt)
    found = make(hrt, roles=["examiner"])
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
        for number, text in enumerate(line, 1):
            assert (text == "") == (number in gap_numbers(found)), number
            codes = GUIDE[2][number][1]
            if text and codes and number not in (55, 56):
                assert text in codes, number

    run(db_path, check)
