#!/usr/bin/env python3
"""Make the data dictionary of all tables from the catalog files and the SQL files.

Run me when: I changed a catalog file (entities, attributes, code sets), a file in `src/los/db/schema/`, or
a file with descriptions of system tables (`system_tables.csv` or `system_tables.d/`).

Usage:
  python3 scripts/gen_data_dictionary.py            write `docs/data-dictionary.md`
  python3 scripts/gen_data_dictionary.py --check    write nothing; fail if the document is not current
  --root DIR                                        read and write another tree

What the script reads:
  - `data/reference/entities.csv`, `attributes.csv`, `code_sets.csv` and the folders `entities.d/`,
    `attributes.d/` and `code_sets.d/`;
  - each `CREATE TABLE` of `src/los/db/schema/*.sql`, with its unique indexes and its triggers;
  - `data/reference/system_tables.csv` and then each file of `data/reference/system_tables.d/`, in the order of
    the file names. Each file has the columns `table,column,description`. An empty `column` describes the
    table. Each table and each column of the SQL files needs one row, in one file only. The folder can be
    absent. A step that adds a table or a column adds its rows in its own file `system_tables.d/<step-id>.csv`.
    A later step can fold these files into `system_tables.csv`.

The key table of each entity comes from the rule of `src/los/db/schema.py`, and the view from the rule of
`src/los/db/views.py`. If one of these rules changes, change this script too.

The same input gives the same document. Lists are in the order of the alphabet. The columns of a system table
keep the order of the SQL file. The codes of a code set keep their `sort_order`.

Exit 0 when all pass, 1 when the document is not current, 2 when the input is wrong or incomplete.
Standard library only. It does not import the product and it needs no database.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = Path("data/reference")
SCHEMA = Path("src/los/db/schema")
OUTPUT = Path("docs/data-dictionary.md")
DESCRIPTIONS = REFERENCE / "system_tables.csv"

ENTITY_COLUMNS = ["entity", "parents", "spec_section", "restricted", "description"]
ATTRIBUTE_COLUMNS = [
    "entity",
    "attribute",
    "type",
    "code_set",
    "obligation_class",
    "spec_id",
    "spec_section",
    "label",
    "help",
]
CODE_COLUMNS = ["code_set", "code", "label", "external_scheme", "external_code", "sort_order", "spec_section"]
DESCRIPTION_COLUMNS = ["table", "column", "description"]

CLASS_WORDS = {"M": "Legal requirement", "E": "Election", "D": "Derived", "O": "Internal"}
# Logical type: (what it is, how the text form looks). The text form is that of `src/los/types.py`.
DATA_TYPES = {
    "Bool": ("A value that is true or false.", "`true` or `false`"),
    "Code": ("One code of a code set.", "The code"),
    "Date": ("A calendar date.", "`YYYY-MM-DD`"),
    "Decimal": ("An exact decimal number.", "Decimal digits, with no exponent"),
    "Id": ("An identifier with no meaning.", "Text, usually 32 hexadecimal characters"),
    "Int": ("A whole number.", "Decimal digits"),
    "Money": ("An amount of money.", "Decimal text with exactly 2 decimal places"),
    "Rate": ("A rate in percent.", "Decimal text with 3 decimal places or more"),
    "Ratio": ("A ratio or a share.", "Decimal text with 4 decimal places or more"),
    "Record": ("A group of values.", "JSON with the keys in order"),
    "Text": ("Free text.", "The text"),
    "Timestamp": ("A moment in time.", "ISO 8601 with a UTC offset"),
    "Tri": ("Yes, no or not known.", "`Y`, `N` or `Unknown`"),
    "Year": ("A calendar year.", "Decimal digits"),
}

CREATE_TABLE = re.compile(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?\"?(\w+)\"?\s*\(", re.I)
UNIQUE_INDEX = re.compile(
    r"CREATE\s+UNIQUE\s+INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?\"?(\w+)\"?\s+ON\s+\"?(\w+)\"?\s*([^;]+);", re.I
)
TRIGGER = re.compile(
    r"CREATE\s+TRIGGER\s+(?:IF\s+NOT\s+EXISTS\s+)?\"?(\w+)\"?\s+(?:BEFORE|AFTER)\s+(\w+)(?:\s+OF\s+[\w, ]+?)?"
    r"\s+ON\s+\"?(\w+)\"?(.*?)\bEND\s*;",
    re.I | re.S,
)
TABLE_CONSTRAINT = re.compile(r"(?:PRIMARY\s+KEY|UNIQUE|CHECK|FOREIGN\s+KEY|CONSTRAINT)\b", re.I)


class InputError(Exception):
    """An input file is wrong or incomplete."""


@dataclass
class Column:
    name: str
    type: str
    constraints: str


@dataclass
class Table:
    name: str
    file: str
    columns: list[Column]
    constraints: list[str]
    strict: bool
    indexes: list[str] = field(default_factory=list)
    triggers: list[str] = field(default_factory=list)


# --- The CSV files -----------------------------------------------------------------------------------------


def read_csv(path: Path, columns: list[str]) -> list[dict[str, str]]:
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if list(reader.fieldnames or []) != columns:
                raise InputError(f"{path.name}: the columns must be {','.join(columns)}")
            return list(reader)
    except OSError as exc:
        raise InputError(f"{path.name}: cannot read ({exc.strerror})") from exc


def catalog_rows(root: Path, stem: str, columns: list[str]) -> list[dict[str, str]]:
    """Return the rows of `<stem>.csv` and of each file in `<stem>.d/`."""
    reference = root / REFERENCE
    rows: list[dict[str, str]] = []
    for path in [reference / f"{stem}.csv", *sorted((reference / f"{stem}.d").glob("*.csv"))]:
        rows += read_csv(path, columns)
    return rows


# --- The SQL files -----------------------------------------------------------------------------------------


def strip_comments(sql: str) -> str:
    """Remove the `--` comments. A `--` inside quoted text stays."""
    return re.sub(r"('(?:[^']|'')*'|\"(?:[^\"]|\"\")*\")|--[^\n]*", lambda m: m.group(1) or "", sql)


def split_body(sql: str, start: int) -> tuple[list[str], int]:
    """Split the text after an opening parenthesis at its top-level commas. Return (items, end position)."""
    items: list[str] = []
    depth = 0
    quote = ""
    last = start
    for index in range(start, len(sql)):
        char = sql[index]
        if quote:
            if char == quote:
                quote = ""
        elif char in "'\"":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            if depth == 0:
                items.append(sql[last:index])
                return [" ".join(item.split()) for item in items if item.strip()], index + 1
            depth -= 1
        elif char == "," and depth == 0:
            items.append(sql[last:index])
            last = index + 1
    raise InputError("a CREATE TABLE statement has no closing parenthesis")


def parse_column(table: str, item: str) -> Column:
    match = re.match(r"(\"[^\"]+\"|\w+)\s+(\w+)\s*(.*)$", item)
    if not match:
        raise InputError(f"table {table}: cannot read the column: {item}")
    return Column(match[1].strip('"'), match[2], match[3])


def system_tables(root: Path) -> dict[str, Table]:
    """Read the tables of the SQL files. The first definition of a table counts, as in the database."""
    files = sorted((root / SCHEMA).glob("*.sql"))
    if not files:
        raise InputError(f"{SCHEMA}: no SQL file")
    texts = [(path.name, strip_comments(path.read_text(encoding="utf-8"))) for path in files]
    tables: dict[str, Table] = {}
    for file, sql in texts:
        for match in CREATE_TABLE.finditer(sql):
            name = match[1]
            if name in tables:
                continue
            items, end = split_body(sql, match.end())
            columns = [parse_column(name, item) for item in items if not TABLE_CONSTRAINT.match(item)]
            constraints = [item for item in items if TABLE_CONSTRAINT.match(item)]
            strict = bool(re.match(r"[^;]*\bSTRICT\b", sql[end:], re.I))
            tables[name] = Table(name, file, columns, constraints, strict)
    for _, sql in texts:
        for match in UNIQUE_INDEX.finditer(sql):
            if match[2] in tables:
                tables[match[2]].indexes.append(" ".join(match[3].split()))
        for match in TRIGGER.finditer(sql):
            if match[3] in tables:
                message = re.search(r"RAISE\s*\(\s*ABORT\s*,\s*'((?:[^']|'')*)'", match[4], re.I)
                reason = message[1].replace("''", "'") if message else "see the SQL file"
                tables[match[3]].triggers.append(f"`{match[1]}` ({match[2].lower()}): {cell(reason)}")
    return tables


def descriptions(root: Path, tables: dict[str, Table]) -> dict[tuple[str, str], str]:
    """Return {(table, column): description}. Fail for a missing, double, empty or unknown row."""
    found: dict[tuple[str, str], str] = {}
    problems: list[str] = []
    source: dict[tuple[str, str], str] = {}
    reference = root / REFERENCE
    for path in [root / DESCRIPTIONS, *sorted((reference / f"{DESCRIPTIONS.stem}.d").glob("*.csv"))]:
        name = path.relative_to(reference).as_posix()
        for row in read_csv(path, DESCRIPTION_COLUMNS):
            key = (row["table"], row["column"] or "")
            if key in found:
                problems.append(f"{name}: two rows for {label(key)}, also in {source[key]}")
            else:
                source[key] = name
            found[key] = (row["description"] or "").strip()
    wanted = [(t.name, "") for t in tables.values()]
    wanted += [(t.name, c.name) for t in tables.values() for c in t.columns]
    problems += [f"{DESCRIPTIONS.name}: no description for {label(key)}" for key in wanted if not found.get(key)]
    problems += [
        f"{source[key]}: a row for {label(key)}, which the SQL files do not have" for key in set(found) - set(wanted)
    ]
    if problems:
        raise InputError("\n".join(sorted(problems)))
    return found


def label(key: tuple[str, str]) -> str:
    return f"the column {key[0]}.{key[1]}" if key[1] else f"the table {key[0]}"


# --- The document ------------------------------------------------------------------------------------------


def cell(text: str) -> str:
    """Make text safe for a table cell or a line of Markdown."""
    return " ".join(text.split()).replace("<", "&lt;").replace("|", "\\|")


def code(text: str) -> str:
    """Put text in a code span that can be in a table cell."""
    return f"`{' '.join(text.split())}`".replace("|", "\\|") if text.strip() else ""


def row(*cells: str) -> str:
    return "| " + " | ".join(value or "-" for value in cells) + " |"


def header(*names: str) -> list[str]:
    return [row(*names), row(*["---"] * len(names))]


def parent_table(column: str, entities: set[str]) -> str:
    """The same rule as `los.db.schema.parent_table`: `from_party_id` gives `party`."""
    name = column.removesuffix("_id")
    for candidate in (name, name.removeprefix("from_"), name.removeprefix("to_")):
        if column.endswith("_id") and candidate in entities:
            return candidate
    raise InputError(f"the parent key {column} names no entity")


def storage_part() -> list[str]:
    return [
        "## How the data is stored",
        "",
        "The database is SQLite. It has two kinds of tables.",
        "",
        "- Each entity of the catalog has one **key table** with the name of the entity. It holds the ID of the row,",
        "  the IDs of its parents, and who made the row and when. It holds no business value.",
        "- The **system tables** hold records that are not entities, for example events and deadlines.",
        "",
        "Each value of an entity is a row of the table `fact`. The row has the value as text, its source, who",
        "collected it and when, and its verification status. A change makes a new row. The old row gets the time of",
        "the change in `superseded_at`. Thus the history of a value stays. No fact is deleted.",
        "",
        "Each entity has a view `<entity>_current` that shows the current values as columns. The view has the key",
        "columns `id` and the parent IDs, and one text column for each attribute. A column is null when no value was",
        "collected. The value `Unknown` is not null.",
        "",
        "A **restricted** entity has no view. Its values are also rows of `fact`. Read them only through the product,",
        "which checks the role of the user and records each read in `access_log`.",
        "",
        "### Example: read one application with SQL",
        "",
        "Give the ID of the application as the parameter `:application_id`.",
        "The first query reads the current values of the application.",
        "The second query reads its parties and their roles.",
        "The third query reads the history of one value.",
        "",
        "```sql",
        "SELECT * FROM application_current WHERE id = :application_id;",
        "",
        "SELECT p.legal_name, ap.role",
        "FROM application_party_current AS ap",
        "JOIN party_current AS p ON p.id = ap.party_id",
        "WHERE ap.application_id = :application_id;",
        "",
        "SELECT value, source, collected_at, collected_by, superseded_at, changed_by, change_reason",
        "FROM fact",
        "WHERE entity = 'application' AND entity_id = :application_id AND attribute = 'status'",
        "ORDER BY fact_id;",
        "```",
    ]


def entity_part(entities: list[dict[str, str]], attributes: list[dict[str, str]]) -> list[str]:
    names = {e["entity"] for e in entities}
    if len(names) != len(entities):
        raise InputError("entities: an entity is defined two times")
    by_entity: dict[str, list[dict[str, str]]] = {name: [] for name in names}
    for attribute in attributes:
        where = f"attribute {attribute['entity']}.{attribute['attribute']}"
        if attribute["entity"] not in names:
            raise InputError(f"{where}: unknown entity")
        if attribute["type"] not in DATA_TYPES:
            raise InputError(f"{where}: unknown type {attribute['type']}")
        if attribute["obligation_class"] not in CLASS_WORDS:
            raise InputError(f"{where}: unknown obligation class {attribute['obligation_class']}")
        by_entity[attribute["entity"]].append(attribute)

    lines = ["## Entities"]
    for entity in sorted(entities, key=lambda e: e["entity"]):
        name = entity["entity"]
        parents = entity["parents"].split()
        restricted = entity["restricted"] == "Y"
        parent_text = ", ".join(f"`{parent_table(c, names)}` (column `{c}`)" for c in parents) or "none"
        columns = ", ".join(f"`{c}`" for c in ["id", *parents, "created_at", "created_by"])
        view = "none, because the entity is restricted" if restricted else f"`{name}_current`"
        lines += [
            "",
            f"### Entity `{name}`",
            "",
            cell(entity["description"]),
            "",
            f"- Parents: {parent_text}",
            f"- Key table: `{name}` with the columns {columns}",
            f"- View: {view}",
            f"- Restricted: {'**yes**' if restricted else 'no'}",
            f"- Specification section: {cell(entity['spec_section'])}",
            "",
        ]
        if not by_entity[name]:
            lines.append("This entity has no attribute.")
            continue
        lines += header("Name", "Label", "Data type", "Code set", "Obligation class", "Requirement IDs", "Help")
        for a in sorted(by_entity[name], key=lambda a: a["attribute"]):
            lines.append(
                row(
                    code(a["attribute"]),
                    cell(a["label"]),
                    a["type"],
                    code(a["code_set"]),
                    CLASS_WORDS[a["obligation_class"]],
                    cell(", ".join(sorted(a["spec_id"].split()))),
                    cell(a["help"]),
                )
            )
    return lines


def system_part(tables: dict[str, Table], texts: dict[tuple[str, str], str]) -> list[str]:
    lines = ["## System tables"]
    for name in sorted(tables):
        table = tables[name]
        strict = " It is a `STRICT` table." if table.strict else ""
        lines += [
            "",
            f"### Table `{name}`",
            "",
            cell(texts[(name, "")]),
            "",
            f"SQL file: `{(SCHEMA / table.file).as_posix()}`.{strict}",
            "",
        ]
        lines += header("Column", "Type", "Constraints", "Description")
        for column in table.columns:
            lines.append(
                row(code(column.name), column.type, code(column.constraints), cell(texts[(name, column.name)]))
            )
        rules = [f"- Table constraint: {code(item)}".replace("\\|", "|") for item in table.constraints]
        rules += [f"- Unique index: {code(item)}".replace("\\|", "|") for item in sorted(table.indexes)]
        rules += [f"- Trigger {item}" for item in sorted(table.triggers)]
        if rules:
            lines += ["", *rules]
    return lines


def code_part(codes: list[dict[str, str]]) -> list[str]:
    sets: dict[str, list[tuple[int, str, dict[str, str]]]] = {}
    for item in codes:
        try:
            order = int(item["sort_order"] or 0)
        except ValueError:
            raise InputError(f"code set {item['code_set']}: sort_order must be a whole number") from None
        sets.setdefault(item["code_set"], []).append((order, item["code"], item))
    lines = ["## Code sets"]
    for name in sorted(sets):
        lines += ["", f"### Code set `{name}`", ""]
        lines += header("Code", "Label", "External scheme", "External code")
        for _, value, item in sorted(sets[name], key=lambda entry: entry[:2]):
            lines.append(
                row(code(value), cell(item["label"]), cell(item["external_scheme"]), cell(item["external_code"]))
            )
    return lines


def type_part() -> list[str]:
    lines = [
        "## Data types",
        "",
        "The table `fact` holds each value as text in the column `value`. A view also shows text.",
        "The product reads money, rates and ratios as exact decimal numbers, never as floating point numbers.",
        "",
    ]
    lines += header("Data type", "Meaning", "Stored text")
    lines += [row(name, meaning, stored) for name, (meaning, stored) in sorted(DATA_TYPES.items())]
    return lines


def render(root: Path) -> str:
    entities = catalog_rows(root, "entities", ENTITY_COLUMNS)
    attributes = catalog_rows(root, "attributes", ATTRIBUTE_COLUMNS)
    codes = catalog_rows(root, "code_sets", CODE_COLUMNS)
    tables = system_tables(root)
    texts = descriptions(root, tables)
    lines = [
        "# Data dictionary",
        "",
        "<!-- Generated by scripts/gen_data_dictionary.py. Do not edit by hand. -->",
        "",
        "This document lists each table of the database. A script makes it from the catalog files and the SQL files.",
        "To change it, change the input files. Then run `python3 scripts/gen_data_dictionary.py`.",
        "",
        "The data of the demonstration is fictional. Nothing here is legal advice.",
        "",
        "- [How the data is stored](#how-the-data-is-stored)",
        "- [Entities](#entities)",
        "- [System tables](#system-tables)",
        "- [Code sets](#code-sets)",
        "- [Data types](#data-types)",
        "",
    ]
    for part in (
        storage_part(),
        entity_part(entities, attributes),
        system_part(tables, texts),
        code_part(codes),
        type_part(),
    ):
        lines += [*part, ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="write nothing; fail if the document is not current")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        text = render(root)
    except InputError as exc:
        print(f"gen_data_dictionary: {exc}", file=sys.stderr)
        return 2
    path = root / OUTPUT
    if args.check:
        if not path.is_file() or path.read_bytes() != text.encode("utf-8"):
            print(f"{OUTPUT.as_posix()} is not current: run python3 scripts/gen_data_dictionary.py")
            return 1
        print(f"{OUTPUT.as_posix()} is current")
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
