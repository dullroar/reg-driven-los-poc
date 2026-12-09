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
    fields = {}
    for record, rows in records.items():
        record_id = int(record)
        result = []
        for row in rows:
            n = row["number"]
            values = tuple(row["values"])
            sentinels = tuple(v for v in values if record_id == 2 and (n in _NUMERIC_SENTINELS or v == "1111"))
            codes = tuple(v for v in values if v not in sentinels)
            optional = record_id == 2 and n in _BLANK
            na = "NA" if record_id == 2 and n in _NA else None
            exempt = "Exempt" if record_id == 2 and n in _TEXT_EXEMPT else ("1111" if "1111" in sentinels else None)
            result.append(
                Field(
                    n,
                    row["name"],
                    row["kind"],
                    codes,
                    sentinels,
                    "Conditional; see annual FIG edits" if record_id == 2 else "Annual submission",
                    "Blank when permitted by FIG" if optional else "Missing value is not established",
                    na,
                    exempt,
                    row["data_point"],
                )
            )
        fields[record_id] = tuple(result)
    return Guide(year, _YEARS[year], f"https://ffiec.cfpb.gov/documentation/fig/{year}/overview", fields)
