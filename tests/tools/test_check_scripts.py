"""Tests for scripts/check_catalog.py and scripts/check_parameters.py.

Each test builds a small valid tree in a temporary folder from the real specification, proves that the check
passes, then breaks one thing and proves that the check fails.
"""

import csv
import datetime
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = "docs/spec/regulation-driven-loan-origination-requirements.md"


def write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "docs" / "spec").mkdir(parents=True)
    shutil.copy(ROOT / SPEC, tmp_path / SPEC)
    return tmp_path


# ------------------------------------------------------------------------------------------- check_catalog


@pytest.fixture
def catalog_check(script):
    return script("scripts/check_catalog.py")


def valid_catalog(module, root: Path) -> dict:
    """Write a catalog that passes: every name of the specification is an attribute of `party`."""
    text = (root / SPEC).read_text(encoding="utf-8")
    names, reqs = module.spec_names(text)
    reference = root / "data" / "reference"
    entities = [[name, "", "3", "N", name] for name in module.ENTITIES]
    placed = {(entity, name) for entity, name, _ in module.spec_pairs(text)}
    known = {row[0] for row in entities}
    placed = {(entity if entity in known else "party", name) for entity, name in placed}
    placed |= {("party", name) for name in names if name not in {attribute for _, attribute in placed}}
    placed |= {(entity, name) for entity, wanted in module.CHILD_ATTRIBUTES.items() for name in wanted.split()}
    attributes = [
        [entity, name, "Text", "", "M", "", names.get(name, "3"), name, ""] for entity, name in sorted(placed)
    ]
    attributes[0][5] = " ".join(sorted(reqs))
    codes = {**{k: v.split() for k, v in module.FIXED_CODES.items()}, **module.spec_codes(text)}
    code_rows = [
        [name, code, code, "", "", str(i), "4"] for name, values in codes.items() for i, code in enumerate(values)
    ]
    data = {"entities": entities, "attributes": attributes, "codes": code_rows, "reference": reference}
    write_catalog(module, data)
    return data


def write_catalog(module, data: dict) -> None:
    write_csv(data["reference"] / "entities.csv", module.HEADERS["entities.csv"], data["entities"])
    write_csv(data["reference"] / "attributes.csv", module.HEADERS["attributes.csv"], data["attributes"])
    write_csv(data["reference"] / "code_sets.csv", module.HEADERS["code_sets.csv"], data["codes"])


def test_catalog_valid_tree_passes(catalog_check, tree):
    valid_catalog(catalog_check, tree)
    problems, info = catalog_check.check(tree)
    assert problems == []
    assert "attributes" in info[0]


def test_catalog_missing_specification_name_fails(catalog_check, tree):
    data = valid_catalog(catalog_check, tree)
    data["attributes"] = [row for row in data["attributes"] if row[1] != "legal_name"]
    write_catalog(catalog_check, data)
    problems, _ = catalog_check.check(tree)
    assert any("`legal_name`" in line for line in problems)
    # A recorded difference with a reason makes the name acceptable.
    write_csv(
        data["reference"] / "catalog_differences.csv",
        ["spec_name", "where_it_went", "reason"],
        [["legal_name", "nowhere", "a test of the difference file"]],
    )
    assert catalog_check.check(tree)[0] == []


def test_catalog_requirement_without_attribute_fails(catalog_check, tree):
    data = valid_catalog(catalog_check, tree)
    data["attributes"][0][5] = data["attributes"][0][5].replace("003", "")
    write_catalog(catalog_check, data)
    assert any(line.startswith("requirement 003") for line in catalog_check.check(tree)[0])


@pytest.mark.parametrize(
    ("column", "value", "expected"),
    [(2, "Float", "unknown type"), (4, "X", "the class must be"), (0, "ghost", "not in entities.csv")],
)
def test_catalog_bad_row_fails(catalog_check, tree, column, value, expected):
    data = valid_catalog(catalog_check, tree)
    data["attributes"][5][column] = value
    write_catalog(catalog_check, data)
    assert any(expected in line for line in catalog_check.check(tree)[0])


def test_catalog_code_attribute_needs_a_code_set(catalog_check, tree):
    data = valid_catalog(catalog_check, tree)
    data["attributes"][5][2:4] = ["Code", "NoSuchSet"]
    write_catalog(catalog_check, data)
    assert any("needs a code set" in line for line in catalog_check.check(tree)[0])


def test_catalog_fixed_names_and_codes_are_required(catalog_check, tree):
    data = valid_catalog(catalog_check, tree)
    data["attributes"] = [row for row in data["attributes"] if row[:2] != ["structure", "residential_use"]]
    data["codes"] = [row for row in data["codes"] if row[:2] != ["AppStatus", "under_review"]]
    data["entities"] = [row for row in data["entities"] if row[0] != "fee"]
    write_catalog(catalog_check, data)
    problems = catalog_check.check(tree)[0]
    assert any("structure.residential_use" in line for line in problems)
    assert any("AppStatus" in line and "under_review" in line for line in problems)
    assert any("entity fee is missing" in line for line in problems)


def test_catalog_too_many_differences_fails(catalog_check, tree):
    data = valid_catalog(catalog_check, tree)
    rows = [[f"name_{i}", "elsewhere", "a long enough reason"] for i in range(catalog_check.MAX_DIFFERENCES + 1)]
    write_csv(data["reference"] / "catalog_differences.csv", ["spec_name", "where_it_went", "reason"], rows)
    assert any("the limit is" in line for line in catalog_check.check(tree)[0])


def test_catalog_extension_folders_are_read(catalog_check, tree):
    data = valid_catalog(catalog_check, tree)
    extra = [["party", "extra_code", "Code", "extra.set", "M", "", "5", "Extra", ""]]
    write_csv(data["reference"] / "attributes.d" / "step.csv", catalog_check.HEADERS["attributes.csv"], extra)
    assert any("needs a code set" in line for line in catalog_check.check(tree)[0])
    codes = [["extra.set", "a", "A", "", "", "1", "5"]]
    write_csv(data["reference"] / "code_sets.d" / "step.csv", catalog_check.HEADERS["code_sets.csv"], codes)
    assert catalog_check.check(tree)[0] == []


# ---------------------------------------------------------------------------------------- check_parameters


@pytest.fixture
def parameter_check(script):
    return script("scripts/check_parameters.py")


def valid_parameters(module, root: Path) -> dict:
    text = (root / SPEC).read_text(encoding="utf-8")
    import re

    items = sorted(set(re.findall(r"^\| (OI-\d+[a-z]?) \|", text, re.M)))
    decisions = [
        [i, "q", "d", "", "", "from a source", "S", "https://example.org/a", "2026-12-04", "high", "yes"] for i in items
    ]
    parameters = [
        [n, "institution", "x", "Text", "", "2026-01-01", "", "P", "decision", items[0]] for n in module.INSTITUTION
    ]
    parameters += [
        [n, "regulatory", "1.5000", "Ratio", "", "2026-01-01", "", "V", "12 CFR 1"] + [""] for n in module.REGULATORY
    ]
    holidays = []
    for year in module.YEARS:
        for number in range(module.HOLIDAYS_IN_A_YEAR):
            day = (datetime.date(year, 1, 1) + datetime.timedelta(days=30 * number)).isoformat()
            holidays.append([day, f"holiday {number}", day])
    annual = [
        [table, year, key, "100.00", "source"]
        for table, keys in module.ANNUAL_KEYS.items()
        for key in keys
        for year in ("2026", "2027")
    ]
    data = {
        "root": root,
        "decisions": decisions,
        "parameters": parameters,
        "holidays": holidays,
        "annual": annual,
        "apor": [["2027-03-01", "fixed", "30", "6.550"]],
        "territory": [["19", "19153", "Polk"]],
    }
    write_parameters(module, data)
    return data


def write_parameters(module, data: dict) -> None:
    reference = data["root"] / "data" / "reference"
    write_csv(data["root"] / "docs" / "institution" / "decisions.csv", module.DECISION_COLUMNS, data["decisions"])
    write_csv(reference / "parameters" / "base.csv", module.PARAMETER_COLUMNS, data["parameters"])
    write_csv(reference / "holidays.csv", ["date", "name", "observed_date"], data["holidays"])
    write_csv(reference / "office_closed.csv", ["date", "reason"], [])
    write_csv(reference / "annual_tables.csv", ["table_name", "year", "key", "value", "source"], data["annual"])
    write_csv(reference / "apor.csv", ["table_date", "rate_type", "term_years", "apor"], data["apor"])
    write_csv(reference / "territory.csv", ["state_fips", "county_fips", "county_name"], data["territory"])


def problems_after(module, data: dict) -> list[str]:
    write_parameters(module, data)
    return module.check(data["root"])


def test_parameters_valid_tree_passes(parameter_check, tree):
    valid_parameters(parameter_check, tree)
    assert parameter_check.check(tree) == []


def test_parameters_missing_name_fails(parameter_check, tree):
    data = valid_parameters(parameter_check, tree)
    data["parameters"] = [row for row in data["parameters"] if row[0] != "lending_limit_pct"]
    assert "parameter lending_limit_pct: no row" in problems_after(parameter_check, data)


@pytest.mark.parametrize(
    ("type_name", "value", "valid"),
    [
        ("Money", "1000.00", True),
        ("Money", "1000.0", False),
        ("Rate", "1.500", True),
        ("Rate", "1.5", False),
        ("Ratio", "0.1500", True),
        ("Int", "30", True),
        ("Int", "30.0", False),
        ("Bool", "true", True),
        ("Bool", "yes", False),
        ("Tri", "Unknown", True),
        ("Date", "2025-01-01", True),
        ("Date", "01/01/2025", False),
        ("Set", "territory.csv", True),
        ("Nonsense", "1", False),
    ],
)
def test_parameter_value_forms(parameter_check, type_name, value, valid):
    assert parameter_check.value_parses(value, type_name) is valid


def test_parameters_institution_value_needs_a_decision(parameter_check, tree):
    data = valid_parameters(parameter_check, tree)
    data["parameters"][0][9] = "OI-99"
    assert any("is not in decisions.csv" in line for line in problems_after(parameter_check, data))


def test_parameters_each_open_item_needs_a_decision(parameter_check, tree):
    data = valid_parameters(parameter_check, tree)
    removed = data["decisions"].pop()
    # The parameters that named the removed decision would also fail; point them at another one.
    assert any(f"open item {removed[0]}" in line for line in problems_after(parameter_check, data))


def test_parameters_decision_needs_a_source_or_a_plain_statement(parameter_check, tree):
    data = valid_parameters(parameter_check, tree)
    data["decisions"][1][7] = ""
    assert any("has no source" in line for line in problems_after(parameter_check, data))
    data["decisions"][1][5] = "No published example was found; a reasoned default."
    assert problems_after(parameter_check, data) == []
    data["decisions"][2][7] = "http://example.org/not-https"
    assert any("not an https link" in line for line in problems_after(parameter_check, data))


def test_parameters_tables_are_checked(parameter_check, tree):
    data = valid_parameters(parameter_check, tree)
    data["holidays"].pop()
    data["annual"] = [row for row in data["annual"] if row[:3] != ["nfip_limit", "2027", "non_residential_building"]]
    data["apor"] = [["2027-03-01", "fixed", "30", "6.500"]]
    data["territory"] = [["19", "153", "Polk"]]
    problems = problems_after(parameter_check, data)
    assert any("holidays in 2028" in line for line in problems)
    assert any("no row nfip_limit 2027 non_residential_building" in line for line in problems)
    assert any("AT-08" in line for line in problems)
    assert any("5-digit" in line for line in problems)
