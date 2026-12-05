"""Tests of the table and code-set readers of `scripts/check_catalog.py`, on small text samples.

Run me when: I changed `scripts/check_catalog.py`.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import check_catalog  # noqa: E402

SPEC_HEAD = "### 3. Data definitions\n\n#### 3.1 Sample\n\n"
SPEC_TAIL = "\n### 4. Code sets\n"


def read_names(body: str):
    text = SPEC_HEAD + body + SPEC_TAIL
    names, reqs = check_catalog.spec_names(text)
    return names, reqs, check_catalog.spec_pairs(text)


def test_attribute_table_gives_names_and_ids():
    body = "| Attribute | Type | Req |\n|---|---|---|\n| `alpha` | Text | 012, 020–022 |\n| `beta[]` | Text | |\n"
    names, reqs, pairs = read_names(body)
    assert set(names) == {"alpha", "beta"}
    assert reqs == {"012", "020", "021", "022"}
    assert pairs == []


def test_attribute_table_without_req_gives_no_ids():
    names, reqs, _ = read_names("| Attribute | Type |\n|---|---|\n| `alpha` | Text 123 |\n")
    assert set(names) == {"alpha"}
    assert reqs == set()


def test_entity_table_gives_attributes_not_entities():
    body = (
        "| Entity | Attribute | Type | Cl | Req | Meaning | Rule |\n"
        "|---|---|---|---|---|---|---|\n"
        "| `party` | `alpha` | Bool | M | 009 | The `meaning` | AR-01 |\n"
        "| `credit_request` | `beta` | Bool | M | | Text | AR-04 |\n"
    )
    names, reqs, pairs = read_names(body)
    assert set(names) == {"alpha", "beta"}
    assert reqs == {"009"}
    assert pairs == [("party", "alpha", "3.1"), ("credit_request", "beta", "3.1")]


def test_code_set_note_in_parentheses_is_ignored():
    text = "### 4. Code sets\n\n| `PartyRole` | `a`, `b` (note: `c`) |\n\n### 5. Applicability rules\n"
    assert check_catalog.spec_codes(text) == {"PartyRole": ["a", "b"]}


def _write(path: Path, header: str, rows: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")


def test_unknown_pair_is_reported(tmp_path):
    spec = (
        SPEC_HEAD
        + "| Entity | Attribute | Req |\n|---|---|---|\n| `party` | `alpha` | |\n| `address` | `alpha` | |\n"
        + SPEC_TAIL
        + "\n### 5. Applicability rules\n"
    )
    (tmp_path / "docs/spec").mkdir(parents=True)
    (tmp_path / check_catalog.SPEC_NAME).write_text(spec, encoding="utf-8")
    reference = tmp_path / "data" / "reference"
    _write(reference / "entities.csv", ",".join(check_catalog.HEADERS["entities.csv"]), ["party,,3.1,N,A party"])
    _write(
        reference / "attributes.csv",
        ",".join(check_catalog.HEADERS["attributes.csv"]),
        ["party,alpha,Text,,M,,3.1,Alpha,Help"],
    )
    _write(reference / "code_sets.csv", ",".join(check_catalog.HEADERS["code_sets.csv"]), [])
    _write(reference / "catalog_differences.csv", "spec_name,where_it_went,reason", [])
    problems, _ = check_catalog.check(tmp_path)
    assert "specification 3.1: `address.alpha` is not an attribute and not a recorded difference" in problems
    assert not any("`party.alpha`" in line for line in problems)
