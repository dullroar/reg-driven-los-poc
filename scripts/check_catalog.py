#!/usr/bin/env python3
"""Check that the catalog files and the data definitions of the specification agree.

Run me when: I changed a catalog file in `data/reference/` or section 3 or 4 of the specification.

The catalog (`entities.csv`, `attributes.csv`, `code_sets.csv` and the folders `attributes.d/` and
`code_sets.d/`) is the specification as data. This check fails when:

1. a catalog file is missing, has other columns than the fixed ones, or has a bad row: an unknown type, a
   class that is not M, E, D or O, a `Code` attribute with no code set or with an unknown one, an entity that
   is not in `entities.csv`, a duplicate (entity, attribute);
2. an entity of the fixed list is not in `entities.csv`, or a fixed attribute of a child entity is missing;
3. a name that section 3 of the specification gives in backticks in the `Attribute` column of a table (or in the
   lists of 3.10 and 3.13) is not an attribute, not a key, and not in `catalog_differences.csv`; where the table
   also has an `Entity` column, the same holds for each pair (entity, attribute);
4. a requirement ID of a `Req` column of section 3 is in no `spec_id` cell;
5. a code that section 4 gives for a set, or a code of a set that the design fixes, is not in that set. The
   check ignores a note in parentheses in the cell of a set.

`data/reference/catalog_differences.csv` (columns `spec_name,where_it_went,reason`) holds the names that are
in the specification and are, on purpose, not attributes. It can hold 30 rows at most, each with a reason.

Usage: check_catalog.py [--root DIR]. Standard library only. It reads files; it changes nothing.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_NAME = "docs/spec/regulation-driven-loan-origination-requirements.md"
TYPES = {
    "Id",
    "Code",
    "Money",
    "Rate",
    "Ratio",
    "Int",
    "Year",
    "Decimal",
    "Date",
    "Timestamp",
    "Tri",
    "Bool",
    "Text",
    "Record",
}
CLASSES = {"M", "E", "D", "O"}
HEADERS = {
    "entities.csv": ["entity", "parents", "spec_section", "restricted", "description"],
    "attributes.csv": [
        "entity",
        "attribute",
        "type",
        "code_set",
        "obligation_class",
        "spec_id",
        "spec_section",
        "label",
        "help",
    ],
    "code_sets.csv": ["code_set", "code", "label", "external_scheme", "external_code", "sort_order", "spec_section"],
}
ENTITIES = (
    "party address party_relationship application application_party credit_request purpose_allocation "
    "collateral structure collateral_link prior_lien valuation financial_statement income_line "
    "repayment_source credit_report credit_score pricing_terms fee stock_purchase monitoring_information "
    "flood_determination insurance_policy credit_decision loan disbursement document"
).split()
CHILD_ATTRIBUTES = {
    "address": "address_type line1 city state postal_code county_fips",
    "structure": "structure_kind residential_use detached_from_primary_residence insurable_value",
    "prior_lien": "holder balance balance_as_of",
    "income_line": "source_category amount agricultural recurring ownership_share_pct public_assistance_income",
    "repayment_source": "rank description depends_on_collateral_sale depends_on_refinancing "
    "depends_on_real_estate_rental depends_on_future_income_of_property",
    "credit_score": "score model_name model_version score_date range_low range_high key_factors",
}
FIXED_CODES = {
    "Tri": "Y N Unknown",
    "AppStatus": "inquiry received incomplete closed_incomplete complete underwriting approved counter_offered denied "
    "approved_not_accepted closing_prep consummated funded booked under_review withdrawn",
    "party.formation_jurisdiction": "us_federal us_state tribal foreign",
    "valuation.appraisal_exemption_basis": "business_loan_not_real_estate_dependent abundance_of_caution "
    "lien_not_required_other_reasons subsequent_transaction us_agency_guaranteed",
    "fact_source": "applicant_stated document third_party system_derived staff_observed seed",
}
# Sections whose tables describe record tables (events, determinations), not fact-pattern attributes.
RECORD_SECTIONS = ("3.9", "3.10")
MAX_DIFFERENCES = 30
BACKTICK = re.compile(r"`([^`]+)`")


def read_csv(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def expand_ids(cell: str) -> set[str]:
    """`176–180, 212` -> {176, ..., 180, 212} as 3-digit texts."""
    found: set[str] = set()
    for first, last in re.findall(r"(\d{3})\s*[–-]\s*(\d{3})", cell):
        found.update(f"{n:03d}" for n in range(int(first), int(last) + 1))
    found.update(re.findall(r"\d{3}", cell))
    return found


def clean(name: str) -> str:
    return name.replace("[]", "").strip()


def spec_section(text: str, start: str, end: str) -> list[str]:
    lines = text.splitlines()
    first = next(i for i, line in enumerate(lines) if line.startswith(start))
    last = next(i for i, line in enumerate(lines) if i > first and line.startswith(end))
    return lines[first:last]


def spec_names(text: str) -> tuple[dict[str, str], set[str]]:
    """Return ({attribute name: subsection}, {requirement IDs of the Req column}) from section 3."""
    names, reqs, _ = scan_tables(text)
    return names, reqs


def spec_pairs(text: str) -> list[tuple[str, str, str]]:
    """Return [(entity, attribute, subsection)] for each row of a table of section 3 that has an Entity column."""
    return scan_tables(text)[2]


def scan_tables(text: str) -> tuple[dict[str, str], set[str], list[tuple[str, str, str]]]:
    """Read section 3. The columns come from the header row of each table: `Attribute`, `Req` and `Entity`."""
    names: dict[str, str] = {}
    reqs: set[str] = set()
    pairs: list[tuple[str, str, str]] = []
    section = ""
    columns: dict[str, int] = {}
    for line in spec_section(text, "### 3. Data definitions", "### 4. Code sets"):
        if line.startswith("#### "):
            section = line.split()[1]
            continue
        if section.startswith(RECORD_SECTIONS):
            if section.startswith("3.10") and line.startswith("`DOCUMENT`:"):
                for name in BACKTICK.findall(line.split(":", 1)[1]):
                    names.setdefault(clean(name), section)
            continue
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if "Attribute" in cells:
                columns = {cell: i for i, cell in enumerate(cells)}
            elif columns and not set(cells[0]) <= set("-: ") and len(cells) == len(columns):
                found = [clean(name) for name in BACKTICK.findall(cells[columns["Attribute"]])]
                for name in found:
                    names.setdefault(name, section)
                if "Entity" in columns:
                    for entity in BACKTICK.findall(cells[columns["Entity"]]):
                        pairs += [(entity, name, section) for name in found]
                if "Req" in columns:
                    reqs |= expand_ids(cells[columns["Req"]])
        elif section.startswith("3.13") and re.match(r"`(LOAN|DISBURSEMENT)`:", line):
            for name in BACKTICK.findall(line.split(":", 1)[1]):
                names.setdefault(clean(name), section)
    return names, reqs, pairs


def spec_codes(text: str) -> dict[str, list[str]]:
    """Return {set name: [codes]} for each set of section 4 that lists codes in backticks."""
    found: dict[str, list[str]] = {}
    for line in spec_section(text, "### 4. Code sets", "### 5. Applicability rules"):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) == 2 and BACKTICK.fullmatch(cells[0]):
            note_free = re.sub(r"\([^)]*\)", "", cells[1])
            codes = [code for code in BACKTICK.findall(note_free) if re.fullmatch(r"[a-z0-9_]+", code)]
            if codes:
                found[cells[0].strip("`")] = codes
    return found


def load_rows(reference: Path, name: str, extra_folder: str, problems: list[str]) -> list[dict]:
    files = [reference / name] + sorted((reference / extra_folder).glob("*.csv"))
    rows: list[dict] = []
    for path in files:
        if not path.is_file():
            problems.append(f"{path.relative_to(reference.parent.parent)}: the file is missing")
            continue
        header, found = read_csv(path)
        if header != HEADERS[name]:
            problems.append(f"{path.name}: the columns must be {','.join(HEADERS[name])}")
            continue
        rows += found
    return rows


def check(root: Path) -> tuple[list[str], list[str]]:
    """Return (problems, information lines)."""
    problems: list[str] = []
    reference = root / "data" / "reference"
    text = (root / SPEC_NAME).read_text(encoding="utf-8")

    entities = load_rows(reference, "entities.csv", "entities.d", problems)
    attributes = load_rows(reference, "attributes.csv", "attributes.d", problems)
    codes = load_rows(reference, "code_sets.csv", "code_sets.d", problems)
    entity_names = {row["entity"] for row in entities}
    code_sets: dict[str, set[str]] = {}
    for row in codes:
        code_sets.setdefault(row["code_set"], set()).add(row["code"])

    for name in ENTITIES:
        if name not in entity_names:
            problems.append(f"entities.csv: the entity {name} is missing")
    seen: set[tuple[str, str]] = set()
    for row in attributes:
        where = f"attribute {row['entity']}.{row['attribute']}"
        if (row["entity"], row["attribute"]) in seen:
            problems.append(f"{where}: defined two times")
        seen.add((row["entity"], row["attribute"]))
        if row["entity"] not in entity_names:
            problems.append(f"{where}: the entity is not in entities.csv")
        if row["type"] not in TYPES:
            problems.append(f"{where}: unknown type {row['type']}")
        if row["obligation_class"] not in CLASSES:
            problems.append(f"{where}: the class must be M, E, D or O")
        if row["type"] == "Code" and row["code_set"] not in code_sets:
            problems.append(f"{where}: a Code attribute needs a code set that exists (got '{row['code_set']}')")
    for entity, wanted in CHILD_ATTRIBUTES.items():
        for attribute in wanted.split():
            if (entity, attribute) not in seen:
                problems.append(f"attribute {entity}.{attribute}: the design fixes this name and it is missing")
    for name, wanted in {**{k: v.split() for k, v in FIXED_CODES.items()}, **spec_codes(text)}.items():
        for code in wanted:
            if code not in code_sets.get(name, set()):
                problems.append(f"code set {name}: the code {code} is missing")

    differences: dict[str, str] = {}
    difference_file = reference / "catalog_differences.csv"
    if difference_file.is_file():
        header, rows = read_csv(difference_file)
        if header != ["spec_name", "where_it_went", "reason"]:
            problems.append("catalog_differences.csv: the columns must be spec_name,where_it_went,reason")
        elif len(rows) > MAX_DIFFERENCES:
            problems.append(f"catalog_differences.csv: {len(rows)} rows; the limit is {MAX_DIFFERENCES}")
        else:
            for row in rows:
                if len(row["reason"].strip()) < 10 or not row["where_it_went"].strip():
                    problems.append(f"catalog_differences.csv: {row['spec_name']} needs a place and a reason")
                differences[row["spec_name"]] = row["reason"]

    attribute_names = {attribute for _, attribute in seen}
    keys = {f"{name}_id" for name in entity_names}
    for row in entities:
        keys.update(row["parents"].split())
    names, reqs = spec_names(text)
    pairs = spec_pairs(text)
    for name, section in names.items():
        if name not in attribute_names and name not in keys and name not in differences:
            problems.append(f"specification {section}: `{name}` is not an attribute and not a recorded difference")
    for entity, name, section in pairs:
        if (entity, name) not in seen and name not in keys and name not in differences:
            problems.append(
                f"specification {section}: `{entity}.{name}` is not an attribute and not a recorded difference"
            )
    carried: set[str] = set()
    for row in attributes:
        carried |= expand_ids(row["spec_id"])
    for req in sorted(reqs - carried):
        problems.append(f"requirement {req}: section 3 names it and no attribute carries it in `spec_id`")

    all_reqs = {m.group(1) for m in re.finditer(r"^\| (\d{3}) \|", text, re.M)}
    info = [f"{len(seen)} attributes, {len(entity_names)} entities, {len(code_sets)} code sets"]
    info.append(f"requirements of Part I that no attribute carries: {len(all_reqs - carried)} (other steps cover them)")
    return problems, info


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        problems, info = check(args.root.resolve())
    except (OSError, StopIteration, KeyError) as err:
        print(f"check_catalog: cannot read the catalog or the specification: {err!r}")
        return 1
    for line in problems:
        print(line)
    for line in info:
        print(line)
    print(f"check_catalog: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
