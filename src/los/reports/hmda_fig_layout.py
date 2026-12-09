"""Published annual FIG layouts, without asserting eligibility or edit compliance."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

_YEARS = {2026: "1.0", 2027: "1.0"}
_BLANK = {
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
    65,
    67,
    69,
    70,
    71,
    72,
    76,
    77,
    97,
    98,
    99,
    100,
    101,
    103,
    104,
    105,
    106,
    107,
}
_NA = {4, 13, 14, 15, 16, 17, 18, 57, 59, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 88, 92, 95}
_TEXT_EXEMPT = {13, 14, 16, 59, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 88, 92, 95}
_NUMERIC_SENTINELS = {55, 56, 62, 63}
_ACTION_CONTEXT = {
    4: "Action 6 uses NA; other actions use a date.",
    7: "Actions 3, 4, 5, 6 use 2; actions 7, 8 use 1.",
    58: "Actions 2, 3, 4, 5, 7, 8 use 0.",
    59: "Actions 3, 4, 5, 6, 7 use NA or an eligible exemption.",
    60: "Actions 2, 3, 4, 5, 7, 8 use 3.",
    68: "Actions 3 and 7 use a denial reason; other actions use 10 or an eligible exemption.",
    73: "Actions 2, 3, 4, 5, 7, 8 use NA or an eligible exemption.",
    74: "Actions 2, 3, 4, 5, 6, 7, 8 use NA or an eligible exemption.",
    75: "Actions 2, 3, 4, 5, 7, 8 use NA or an eligible exemption.",
    76: "Actions 2, 3, 4, 5, 7, 8 use NA or an eligible exemption.",
    77: "Actions 2, 3, 4, 5, 7, 8 use NA or an eligible exemption.",
    78: "Actions 3, 4, 5, 7 use NA or an eligible exemption.",
    79: "Action 6 uses NA or an eligible exemption.",
    80: "Actions 4, 5, 6 use NA or an eligible exemption.",
    81: "Actions 4, 5, 6 use NA or an eligible exemption.",
    88: "Actions 4, 5 use NA or an eligible exemption.",
    93: "Action 6 uses 3 or an eligible exemption; 3 is reserved for action 6.",
    94: "Action 6 uses 3 or an eligible exemption; action 1 uses 1, 2 or an eligible exemption.",
    96: "Action 6 uses 6 or an eligible exemption.",
    102: "Action 6 uses 17 or an eligible exemption.",
}


def _applicability(record: int, n: int, name: str) -> str:
    """Field-level reporting context; the annual edits supply additional checks."""
    if record == 1:
        return f"Annual transmittal: {name}."
    if n in _ACTION_CONTEXT:
        return _ACTION_CONTEXT[n] + " Other FIG conditions also apply."
    if n in {19, 20, 21, 22, 23, 24, 33, 34, 35, 36, 37, 38, 39, 40}:
        return "Report the first applicant's selections or associated text; additional selections may be blank."
    if n in {25, 26, 27, 28, 29, 30, 41, 42, 43, 44, 45, 46, 47, 48}:
        return "Report the first co-applicant's selections or associated text; apply no-co-applicant codes when absent."
    if n in {31, 32, 49, 50, 51, 52, 53, 54, 55, 56}:
        return "Report for the identified person; use applicable non-natural-person or no-co-applicant values."
    if n in {62, 63, 64, 65, 66, 67}:
        return "Report the identified person's score and model; actions 4, 5 and 6 use the not-applicable values."
    if 68 <= n <= 72:
        return "Report denial reasons for a denial; additional reasons and other-reason text are conditional."
    if 73 <= n <= 83:
        return "Report the applicable cost or loan term; action and loan characteristics can require NA or exemption."
    if 96 <= n <= 107:
        return "Report used underwriting systems and corresponding results; extra slots and other text are conditional."
    if n in {13, 14, 15, 16, 17, 18}:
        return "Report the property location; NA or exemption applies only where permitted for this field."
    if n == 57:
        return "Report relied-on income in thousands; certain applicant and property conditions require NA."
    if n in {84, 85, 86, 87}:
        return "Report the presence or absence of the loan feature, or a proven exemption."
    if n in {89, 90}:
        return "Report the manufactured-home attribute; use not applicable for other property."
    if n == 92:
        return "Report multifamily affordable units when applicable; otherwise use the permitted value."
    if n in {108, 109, 110}:
        return "Report whether the loan has this attribute, or a proven exemption."
    return f"Report {name} for the covered application or loan; apply the annual FIG conditions."


@dataclass(frozen=True)
class Field:
    number: int
    name: str
    kind: str
    codes: tuple[str, ...]
    sentinels: tuple[str, ...]
    applicability: str
    missing: str
    na: str | None
    exempt: str | None
    data_point: str


@dataclass(frozen=True)
class Guide:
    year: int
    version: str
    url: str
    fields: dict[int, tuple[Field, ...]]


def load_guide(reference_dir: str | Path, year: int | str) -> Guide | None:
    """Load the published layout for the data year; unknown editions have no guide.

    These are field-table values, not the complete annual validity edits. In
    particular, an exemption value is not evidence that an institution qualifies.
    """
    try:
        year = int(year)
    except (TypeError, ValueError):
        return None
    if year not in _YEARS:
        return None
    path = Path(reference_dir) / "hmda_fig_layout_2026_2027.json"
    records = json.loads(path.read_text(encoding="utf-8"))["records"]
    conditions_path = Path(reference_dir) / "hmda_fig_conditions_57_95.json"
    conditions = json.loads(conditions_path.read_text(encoding="utf-8"))["fields"]
    fields = {}
    for record, rows in records.items():
        record_id = int(record)
        result = []
        for row in rows:
            n = row["number"]
            name = row["name"]
            if record_id == 2 and n in {15, 19, 33}:
                name = name[:-1].rstrip()
            values = tuple(row["values"])
            sentinels = tuple(v for v in values if record_id == 2 and (n in _NUMERIC_SENTINELS or v == "1111"))
            codes = tuple(v for v in values if v not in sentinels)
            optional = record_id == 2 and n in _BLANK
            na = "NA" if record_id == 2 and n in _NA else None
            exempt = "Exempt" if record_id == 2 and n in _TEXT_EXEMPT else ("1111" if "1111" in sentinels else None)
            result.append(
                Field(
                    n,
                    name,
                    row["kind"],
                    codes,
                    sentinels,
                    conditions[str(n)] if record_id == 2 and 57 <= n <= 95 else _applicability(record_id, n, name),
                    "Blank when permitted by FIG" if optional else "Missing value is not established",
                    na,
                    exempt,
                    row["data_point"],
                )
            )
        fields[record_id] = tuple(result)
    return Guide(year, _YEARS[year], f"https://ffiec.cfpb.gov/documentation/fig/{year}/overview", fields)
