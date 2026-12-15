"""Check a named subset of published annual HMDA FIG edits.

This is not a filing certification. Edits not executed remain explicit.
"""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from los.reports.hmda_fig_layout import Guide

_INDEX_FILE = "hmda_fig_published_edits.json"
_IMPLEMENTED = {
    "S300",
    "S301",
    "S302",
    "S304",
    "S306",
    "V600",
    "V601",
    "V602",
    "V603",
    "V604",
    "V605",
    "V606",
    "V607",
    "V608",
    "V609",
    "V610",
    "V654",
    "V618",
    "V619",
    "V661",
    "V663",
    "V664",
    "V666",
    "V671",
    "V672",
    "V673",
    "V674",
    "V675",
    "V676",
    "V677",
    "V678",
    "V679",
    "V680",
    "V695",
    "V710",
    "V711",
    "V712",
}
_COST_QUALITY_EDITS = {"Q615", "Q616"}
_STATES = set(
    (
        "AL AK AS AZ AR CA CO CT DE DC FL FM GA GU HI ID IL IN IA KS KY LA ME MD MA MH MI MN MS MO MP MT NE NV NH NJ "
        "NM NY NC ND OH OK OR PA PR PW RI SC SD TN TX UT VT VI VA WA WV WI WY"
    ).split()
)


def _date(value: str):
    if not re.fullmatch(r"[0-9]{8}", value):
        return None
    try:
        return datetime.strptime(value, "%Y%m%d").date()
    except ValueError:
        return None


def _uli_valid(value: str) -> bool:
    if not re.fullmatch(r"[A-Za-z0-9]{21,43}[0-9]{2}", value):
        return False
    remainder = 0
    for c in value.upper():
        for digit in str(ord(c) - 55) if c.isalpha() else c:
            remainder = (remainder * 10 + int(digit)) % 97
    return remainder == 1


def _nonnegative(value: str) -> bool:
    return bool(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value)) and Decimal(value) >= 0


def _positive(value: str) -> bool:
    return _nonnegative(value) and Decimal(value) > 0


def _cost_field_edits(v, check, line, year):
    """Validate disclosure-derived fields and compare applicable positive amounts."""
    not_applicable = {"NA", "Exempt"}
    disallowed_costs = v(11) in {"2", "3", "4", "5", "7", "8"} or any(v(pos) == "1" for pos in (108, 109, 110))
    for edit, position, amount_ok, description in (
        ("V674", 75, _nonnegative(v(75)), "Borrower-paid origination charges"),
        ("V675", 76, not v(76) or _positive(v(76)), "Discount points"),
        ("V676", 77, not v(77) or _positive(v(77)), "Lender credits"),
    ):
        check(
            v(position) in not_applicable or (amount_ok and not disallowed_costs),
            edit,
            line,
            [11, position, 108, 109, 110],
            f"{description} conflict with their numeric format, the action or loan type.",
        )
    check(
        v(78) in not_applicable or (_nonnegative(v(78)) and v(11) not in {"3", "4", "5", "7"}),
        "V677",
        line,
        [11, 78],
        "Interest rate must match the field format and apply to the reported action.",
    )
    penalty, term = v(79), v(83)
    penalty_ok = (
        bool(re.fullmatch(r"[0-9]+", penalty))
        and _positive(penalty)
        and (not re.fullmatch(r"[0-9]+", term) or Decimal(penalty) <= Decimal(term))
        and v(11) != "6"
        and v(108) != "1"
        and v(110) != "1"
    )
    check(
        penalty in not_applicable or penalty_ok,
        "V678",
        line,
        [11, 79, 83, 108, 110],
        "An applicable penalty term must be positive whole months within the loan term.",
    )
    for edit, position in (("Q615", 75), ("Q616", 76)):
        if not _positive(v(position)):
            continue
        amount = Decimal(v(position))
        for total_position in (73, 74):
            if _positive(v(total_position)):
                total = Decimal(v(total_position))
                check(
                    total > amount or (year >= 2027 and total == amount),
                    edit,
                    line,
                    [total_position, position],
                    "Review this charge against the applicable overall cost amount.",
                )
    if _positive(v(76)) and _positive(v(10)):
        check(
            Decimal(v(76)) <= Decimal(v(10)) * Decimal("0.15"),
            "Q616",
            line,
            [10, 76],
            "Review the points amount. It is greater than 15% of the loan amount.",
        )


def validate_fig(
    text: str,
    guide: Guide,
    *,
    registered_lei: str | None = None,
    exempt_fields_by_line: Mapping[int, set[int]] | None = None,
    reference_dir: str | Path,
) -> dict:
    """Validate a subset of edits; line numbers are one-based, field positions one-based."""
    index = Path(reference_dir) / _INDEX_FILE
    published = json.loads(index.read_text(encoding="utf-8"))[str(guide.year)]
    state_path = Path(reference_dir) / "hmda_state_fips_2020.csv"
    state_prefixes = {}
    if state_path.is_file():
        with state_path.open(newline="", encoding="utf-8") as handle:
            state_prefixes = {row["state"]: row["state_fips"] for row in csv.DictReader(handle)}
    findings: list[dict] = []
    exemption = exempt_fields_by_line or {}

    def fail(edit: str, line: int, fields: list[int], reason: str) -> None:
        findings.append({"edit": edit, "line": line, "fields": fields, "reason": reason})

    lines = text.removesuffix("\n").split("\n") if text else []
    rows = [line.removesuffix("\r").split("|") for line in lines]
    if not rows:
        fail("layout", 1, [], "The transmittal row is missing.")
    for line, row in enumerate(rows, 1):
        expected = 15 if line == 1 else 110
        if len(row) != expected:
            fail("layout", line, [], f"Expected {expected} fields; found {len(row)}.")
        if any("\r" in value or "\0" in value for value in row):
            fail("layout", line, [], "A field contains an embedded return or null character.")
    if not rows or any(len(row) != (15 if i == 1 else 110) for i, row in enumerate(rows, 1)):
        return {
            "ran": [],
            "findings": findings,
            "not_run": [{"edit": e, "reason": "The layout is incomplete."} for e in published],
        }

    ts, *lar = rows
    ran = (_IMPLEMENTED & set(published)) | _COST_QUALITY_EDITS
    if guide.year == 2027 and registered_lei and re.fullmatch(r"[A-Za-z0-9]{20}", registered_lei):
        ran.add("S303")
    pending = set(published) - ran
    if state_prefixes:
        ran.add("V716-prefix")
    not_run = [
        {
            "edit": e,
            "reason": "Independent registered institution LEI is required."
            if e == "S303"
            else "Duplicate transaction identity is not established."
            if e == "S305"
            else "The geographic prefix check runs separately. County existence needs verification."
            if e == "V716"
            else "This published edit is not implemented.",
        }
        for e in sorted(pending)
    ]

    if not state_prefixes:
        not_run.append({"edit": "V716-prefix", "reason": "The pinned postal and FIPS table is not available."})

    def check(ok: bool, edit: str, line: int, fields: list[int], reason: str) -> None:
        if not ok:
            fail(edit, line, fields, reason)

    check(ts[0] == "1", "S300", 1, [1], "The first record identifier must be 1.")
    check(ts[2] == str(guide.year), "S302", 1, [3], "The calendar year must match the reporting year.")
    count_valid = bool(re.fullmatch(r"[0-9]+", ts[12]))
    normalized_count = ts[12].lstrip("0") or "0"
    check(
        count_valid and normalized_count == str(len(lar)),
        "S304",
        1,
        [13],
        "The entry count must match the register rows.",
    )
    if "S303" in ran:
        check(
            ts[14].upper() == registered_lei.upper(),
            "S303",
            1,
            [15],
            "The LEI does not match the selected institution.",
        )
    check(
        bool(re.fullmatch(r"[A-Za-z0-9]{20}", ts[14])),
        "V600",
        1,
        [15],
        "The LEI must have 20 alphabetic or numeric characters.",
    )
    for p in (2, 5, 7, 8, 9):
        check(bool(ts[p - 1].strip()), "V601", 1, [p], "This transmittal field is required.")
    check(ts[3] == "4", "V602", 1, [4], "The annual quarter must be 4.")
    check(
        bool(re.fullmatch(r"[0-9]{3}-[0-9]{3}-[0-9]{4}", ts[5])),
        "V603",
        1,
        [6],
        "Use the telephone format 999-999-9999.",
    )
    check(ts[9] in _STATES, "V604", 1, [10], "Use a supported two-letter postal abbreviation.")
    check(bool(re.fullmatch(r"[0-9]{5}(?:-[0-9]{4})?", ts[10])), "V605", 1, [11], "Use a five-digit or ZIP+4 code.")
    check(count_valid and normalized_count != "0", "V606", 1, [13], "The entry count must be a positive integer.")
    check(bool(re.fullmatch(r"[0-9]{2}-[0-9]{7}", ts[13])), "V607", 1, [14], "Use the tax ID format 99-9999999.")
    originated: set[str] = set()
    transactions: set[tuple[str, ...]] = set()
    for line, row in enumerate(lar, 2):

        def v(pos: int, row: list[str] = row) -> str:
            return row[pos - 1]

        check(v(1) == "2", "S300", line, [1], "A register row must begin with 2.")
        transaction = tuple(row)
        if transaction in transactions:
            fail("S305", line, [], "An identical register transaction was reported more than once.")
        transactions.add(transaction)
        check(v(2).upper() == ts[14].upper(), "S301", line, [2], "The row LEI must match the transmittal LEI.")
        check(
            bool(re.fullmatch(r"[A-Za-z0-9]{20}", v(2))),
            "V600",
            line,
            [2],
            "The LEI must have 20 alphabetic or numeric characters.",
        )
        uli = v(3)
        if 1 <= len(uli) <= 22 and 3 not in exemption.get(line, set()):
            fail("evidence", line, [3], "NULI use needs established institution exemption eligibility.")
        if v(11) == "1":
            check(uli.upper() not in originated, "S306", line, [3, 11], "An originated ULI must not repeat.")
            originated.add(uli.upper())
        check(
            bool(re.fullmatch(r"[A-Za-z0-9]{1,45}", uli)) and uli not in {"NA", "Exempt", "1111"},
            "V608",
            line,
            [3],
            "Use a valid ULI or NULI format.",
        )
        if len(uli) >= 23:
            check(_uli_valid(uli), "V609", line, [3], "The ULI check digits do not validate.")
        application_date, action_date = _date(v(4)), _date(v(12))
        check(
            (application_date is not None or v(4) == "NA") and ((v(11) == "6") == (v(4) == "NA")),
            "V610",
            line,
            [4, 11],
            "Application date and action 6 are inconsistent.",
        )
        check(v(11) in set("12345678"), "V618", line, [11], "Action must be a code from 1 through 8.")
        check(
            action_date is not None
            and action_date.year == guide.year
            and (
                v(11) not in {"1", "2", "3", "4", "5", "7", "8"}
                or application_date is None
                or action_date >= application_date
            ),
            "V619",
            line,
            [4, 11, 12],
            "Action date must be valid, in the reporting year, and not before the application date.",
        )
        check(
            (v(62) == "8888") == (v(64) == "9"),
            "V661",
            line,
            [62, 64],
            "Applicant score 8888 and model 9 must occur together.",
        )
        for edit, score, model, other in (("V663", 62, 64, 65), ("V664", 63, 66, 67)):
            if v(11) in {"4", "5", "6"}:
                check(
                    v(score) in {"8888", "1111"} and v(model) in {"9", "1111"} and not v(other),
                    edit,
                    line,
                    [score, model, other],
                    "This action needs the not-applicable score and model or an eligible exemption.",
                )
        check(
            (v(63) == "8888") == (v(66) == "9") and (v(63) == "9999") == (v(66) == "10"),
            "V666",
            line,
            [63, 66],
            "Co-applicant score and model sentinel values must agree.",
        )
        check(
            ("9" in row[67:71]) == bool(v(72)),
            "V671",
            line,
            [68, 69, 70, 71, 72],
            "Other denial reason and code 9 must occur together.",
        )

        state, county = v(15), v(17)
        if state in state_prefixes and re.fullmatch(r"[0-9]{5}", county):
            check(
                county[:2] == state_prefixes[state],
                "V716-prefix",
                line,
                [15, 17],
                "The county FIPS prefix conflicts with the postal abbreviation. County existence needs verification.",
            )

        income, affordable_units = v(57), v(92)
        check(
            (income == "NA" or bool(re.fullmatch(r"-?[0-9]+", income)))
            and (not re.fullmatch(r"[0-9]+", affordable_units) or income == "NA"),
            "V654",
            line,
            [57, 92],
            "Income must be a signed integer or NA; a numeric affordable-unit count requires NA.",
        )

        costs, fees = v(73), v(74)
        costs_number, fees_number = _nonnegative(costs), _nonnegative(fees)
        not_applicable = {"NA", "Exempt"}
        check(
            (costs_number or costs in not_applicable)
            and (not fees_number or costs == "NA")
            and (v(108) != "1" or costs in not_applicable)
            and (v(109) != "1" or costs in not_applicable)
            and (v(110) != "1" or costs in not_applicable)
            and (v(11) not in {"2", "3", "4", "5", "7", "8"} or costs in not_applicable),
            "V672",
            line,
            [11, 73, 74, 108, 109, 110],
            "Total loan costs conflict with the action, loan type or points and fees.",
        )
        check(
            (fees_number or fees in not_applicable)
            and (v(11) not in {"2", "3", "4", "5", "6", "7", "8"} or fees in not_applicable)
            and (v(108) != "1" or fees in not_applicable)
            and (v(110) != "1" or fees in not_applicable)
            and (not costs_number or fees == "NA"),
            "V673",
            line,
            [11, 73, 74, 108, 110],
            "Total points and fees conflict with the action, loan type or loan costs.",
        )
        if costs == "Exempt" or fees == "Exempt":
            check(costs == fees == "Exempt", "V712", line, [73, 74], "The cost exemption must cover both fields.")
        _cost_field_edits(v, check, line, guide.year)
        dti_na = v(80) in {"NA", "Exempt"}
        dti_number = bool(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", v(80)))
        required_na = v(11) in {"4", "5", "6"} or bool(re.fullmatch(r"[0-9]+", v(92)))
        check(
            dti_na or (dti_number and not required_na),
            "V679",
            line,
            [11, 80, 92],
            "The ratio must be a number when applicable and otherwise use an applicable exemption or NA.",
        )
        non_natural = (v(19), v(33), v(51)) == ("4", "7", "4") and (v(25), v(41), v(52)) in {
            ("5", "8", "5"),
            ("4", "7", "4"),
        }
        check(
            not non_natural or dti_na,
            "V680",
            line,
            [19, 25, 33, 41, 51, 52, 80],
            "The ratio is not applicable when all applicants are non-natural persons.",
        )
        nmls = v(95)
        valid_nmls = nmls in {"NA", "Exempt"} or (bool(re.fullmatch(r"[0-9]{4,7}", nmls)) and 0 < int(nmls) <= 3000000)
        if guide.year == 2027 and nmls not in {"NA", "Exempt"}:
            valid_nmls = valid_nmls and not nmls.startswith("0") and nmls not in {"1111", "7777", "8888", "9999"}
        check(valid_nmls, "V695", line, [95], "The originator identifier does not meet this year's format.")
        if any(v(p) == "1111" for p in (62, 63, 64, 66)):
            check(
                all(v(p) == "1111" for p in (62, 63, 64, 66)) and not v(65) and not v(67),
                "V710",
                line,
                [62, 63, 64, 65, 66, 67],
                "The score exemption must cover all score fields and leave other-model text blank.",
            )
        if v(68) == "1111":
            check(
                not any(v(p) for p in (69, 70, 71, 72)),
                "V711",
                line,
                [68, 69, 70, 71, 72],
                "The denial exemption requires the other denial fields to be blank.",
            )
        for field in guide.fields[2]:
            value = v(field.number)
            if field.exempt is not None and value == field.exempt and field.number not in exemption.get(line, set()):
                fail(
                    "evidence",
                    line,
                    [field.number],
                    "Institution exemption eligibility and election are not established.",
                )
            if (
                value
                and field.number not in {55, 56, 62, 63}
                and (field.codes or field.sentinels)
                and value not in field.codes + field.sentinels
            ):
                fail("layout", line, [field.number], "Value is not listed for this field in the guide.")
            if value and field.kind.startswith("Numeric") and value not in {field.na, field.exempt}:
                numeric = r"[0-9]+(?:\.[0-9]+)?" if field.number == 10 else r"[0-9]+"
                if not re.fullmatch(numeric, value):
                    fail("layout", line, [field.number], "This numeric field has an invalid format.")
            width = re.search(r"Width (up to |is )(\d+) characters", field.kind)
            if value and width and ((width[1] == "is " and len(value) != int(width[2])) or len(value) > int(width[2])):
                fail("layout", line, [field.number], "The field does not meet the guide width.")
    return {"ran": sorted(ran), "findings": findings, "not_run": not_run}
