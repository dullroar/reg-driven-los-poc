"""Published annual FIG layouts, without asserting eligibility or edit compliance."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

_YEARS = {2026: "1.0", 2027: "1.0"}
_OVERVIEW_DIGESTS = {
    2026: "397fedbe73d637d91339dd69788ebed3808188086cb4d1da0bec7a1c0f9e8c4a",
    2027: "d18af8e56d9e56ccc6f68f009a9189d2d534bff5713e98579214d5eedb6a06f8",
}
_BLANK = {
    19,
    25,
    33,
    41,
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


def _monitoring_applicability(n: int) -> str:
    first = {19: "ethnicity", 25: "ethnicity", 33: "race", 41: "race"}
    secondary = {20, 21, 22, 23, 26, 27, 28, 29, 34, 35, 36, 37, 42, 43, 44, 45}
    text = {24, 30, 38, 39, 40, 46, 47, 48}
    observations = {31, 32, 49, 50, 53, 54}
    co_only = set(range(25, 31)) | set(range(41, 49)) | {32, 50, 52, 54, 56}
    who = "first co-applicant or co-borrower" if n in co_only else "applicant or borrower"
    no_co = "Use the no-co-applicant code only when no co-applicant exists." if n in co_only else ""
    if n in first:
        return (
            f"Report the {who}'s first {first[n]} selection; a text-only response can leave it blank. "
            f"Use the unavailable code for an unprovided remote response or the distinct not-applicable code. {no_co}"
        ).strip()
    if n in secondary:
        return f"Report up to five distinct selections from the same {who}; leave an unused slot blank."
    if n in text:
        return f"Report the specified free-form response of the same {who} only if provided; otherwise leave it blank."
    if n in observations:
        return f"Identify visual observation or surname use for the {who}, or report not applicable. {no_co}".strip()
    if n in {51, 52}:
        return (
            f"Report what the {who} selected, including both options; distinguish remote non-provision "
            f"from not applicable. {no_co}"
        ).strip()
    if n in {55, 56}:
        return f"Report whole years at the application date for the {who}, or the not-applicable value. {no_co}".strip()
    raise ValueError(f"No reporting condition for field {n}.")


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


def supported_year(year: int | str) -> bool:
    """Report whether a local layout exists, without establishing its source binding."""
    try:
        return int(year) in _YEARS
    except (TypeError, ValueError):
        return False


def load_scoped_guide(rt, year: int | str) -> Guide | None:
    """Bind annual runtime output to its released overview metadata and sealed local layout."""
    from los.suite_data import project_reference, read_los_setting

    try:
        year = int(year)
        if year not in _YEARS:
            return None
        reference = Path(rt.reference_dir)
        root = reference.parent.parent
        if reference != root / "data" / "reference":
            return None
        selected = read_los_setting(
            rt.conn,
            "hmda.fig.overview_by_reporting_year",
            date(year, 1, 1),
            unit="none",
            selector="event_date",
            value_type="object",
            root=root,
        )
        digest = _OVERVIEW_DIGESTS[year]
        if (
            selected is None
            or selected.row_id != f"hmda-fig-overview-{year}"
            or selected.value
            != {"content": "captured_guide", "format": "html", "reporting_year": str(year), "sha256": digest}
            or selected.start != f"{year}-01-01"
            or selected.end != f"{year + 1}-01-01"
        ):
            return None
        project_reference(root)
        config = json.loads((root / "suite_data/config/lending.json").read_bytes())
        settings = [item for item in config["settings"] if item.get("key") == "hmda.fig.overview_by_reporting_year"]
        if (
            len(settings) != 1
            or settings[0].get("kind") != "reference_data"
            or settings[0].get("scope") != "hmda_reporting_year"
            or settings[0].get("reference") != "hmda-fig-2026"
        ):
            return None
        index = json.loads((root / "suite_data/authorities/index.json").read_bytes())
        sources = [item for item in index["requests"] if item.get("request_id") == f"hmda-fig-{year}"]
        if len(sources) != 1 or any(
            sources[0].get(key) != expected
            for key, expected in {
                "status": "acquired",
                "format": "html",
                "sha256": digest,
                "url": f"https://ffiec.cfpb.gov/documentation/fig/{year}/overview",
            }.items()
        ):
            return None
        return load_guide(reference, year)
    except (OSError, ValueError, TypeError, KeyError):
        return None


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
    edges = json.loads((Path(reference_dir) / "hmda_fig_conditions_edges.json").read_text(encoding="utf-8"))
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
            applicable = edges[record].get(str(n))
            if record_id == 2 and 57 <= n <= 95:
                applicable = conditions[str(n)]
            result.append(
                Field(
                    n,
                    name,
                    row["kind"],
                    codes,
                    sentinels,
                    applicable or _monitoring_applicability(n),
                    "Blank when permitted by FIG" if optional else "Missing value is not established",
                    na,
                    exempt,
                    row["data_point"],
                )
            )
        fields[record_id] = tuple(result)
    return Guide(year, _YEARS[year], f"https://ffiec.cfpb.gov/documentation/fig/{year}/overview", fields)
