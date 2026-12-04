---
id: a01-catalog
status: done
depends_on: []
touches:
  - data/reference/entities.csv
  - data/reference/attributes.csv
  - data/reference/code_sets.csv
  - data/reference/catalog_differences.csv
  - src/los/catalog.py
  - tests/test_catalog.py
  - docs/spec/issues/a01-catalog-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_context.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:42:32Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Turn the data definitions of the specification into the catalog files

The catalog is the specification as data. Screens, storage, validation and traceability all read it. This step writes the catalog from Part II sections 3 and 4 of the specification. A check script proves that the catalog and the specification agree.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 0.2, 0.3, 3 (all of it) and 4.
- `plans/los-poc/architecture.md`: sections 5, 6 and 8.

## Change

- `data/reference/entities.csv`: one row for each entity of architecture section 6, with the columns of section 8. `parents` holds the parent key columns with spaces between them. `restricted` is `Y` only for `monitoring_information`.
- `data/reference/attributes.csv`: one row for each attribute of specification sections 3.1 to 3.13. A table cell that names several attributes (`` `tax_id`, `tax_id_type` ``) gives one row for each name, with the types in the same order. A name with `[]` whose records have a child entity in architecture section 6 (`addresses[]`, `structures[]`, `prior_liens[]`, `income_lines[]`, `repayment_sources[]`, `scores[]`) gives no row on the parent: write the attributes of the child entity that architecture section 6 fixes. Other `Record` and list attributes stay one row of type `Record`.
- Section 3.13 gives `LOAN` and `DISBURSEMENT` as plain lists. Write each name as an attribute of `loan` or `disbursement`. Take the requirement IDs from the Part I tables for CECL, ICFR and FCA reporting (183 to 225) where the match is plain; leave `spec_id` empty where it is not, and name those rows in an issue file.
- `spec_id`: the IDs of the **Req** column, with spaces between them. Expand a range (`176–180` becomes `176 177 178 179 180`). `obligation_class`: the **Cl** column. `label`: a short screen label in sentence case. `help`: the rule text of the specification, shortened to one sentence.
- `data/reference/code_sets.csv`: each set of section 4, and each list of values that a section 3 table gives for a `Code` attribute. Name an inline set `<entity>.<attribute>`. For `ActionTaken`, put the number in `external_code` with `external_scheme` `hmda`. Add the set `Tri` (`Y`, `N`, `Unknown`), the set `fact_source` of architecture section 7, the sets that architecture section 6 fixes and the set `AppStatus` with the states of architecture section 11. Where the specification names a `Code` attribute and gives no values, choose a short list of plain values and name the attribute in an issue file.
- `src/los/catalog.py`: `load_catalog(reference_dir) -> Catalog`. It reads `entities.csv`, `attributes.csv`, every file of `attributes.d/`, `code_sets.csv` and every file of `code_sets.d/` (the two folders can be absent) into frozen dataclasses. Public methods: `entities()`, `entity(name)`, `attributes(entity)`, `attribute(entity, name)`, `codes(code_set)`, `has_code(code_set, code)`. Loading fails with a clear message for: an unknown type name, a `Code` attribute with no code set or an unknown code set, a class that is not `M`, `E`, `D` or `O`, a duplicate (entity, attribute).
- `python3 scripts/check_catalog.py` is the check of this step. Read its docstring first. It compares your files with the specification and with the names that the design fixes. A name of the specification that is, on purpose, not an attribute goes in `data/reference/catalog_differences.csv` (`spec_name,where_it_went,reason`); the list names with a child entity (`addresses`, `structures`, `prior_liens`, `income_lines`, `repayment_sources`, `scores`) belong there. The file can hold 30 rows at most: it is for real differences, not a way to pass the check.
- Tests: `tests/test_catalog.py` (loading the real catalog, each failure above on a small fixture, the folders `attributes.d` and `code_sets.d`).
- Write `docs/spec/issues/a01-catalog-<name>.md` for each place where section 3 is unclear, where two tables disagree, or where a Part I requirement has no attribute. One issue can list several requirements of the same kind.

## Do not change

- The specification file. This step reports problems; it does not correct the specification.
- `scripts/check_catalog.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `python3 scripts/check_catalog.py` passes on the real specification.
- `python3 scripts/trace.py reqs` runs and shows fewer than 225 missing requirements.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

- Files: `data/reference/entities.csv` (27 entities), `attributes.csv` (276 attributes), `code_sets.csv` (58 code sets), `catalog_differences.csv` (7 rows).
- API: `from los.catalog import load_catalog, Catalog, CatalogError`. `load_catalog(reference_dir)` gives a `Catalog` with `entities()`, `entity(name)`, `attributes(entity)`, `attribute(entity, name)`, `codes(code_set)`, `has_code(code_set, code)` and `code_sets()`. `Attribute.spec_ids` is a tuple. Unknown names raise `KeyError`; a bad file raises `CatalogError`.
- An attribute named like the key of its entity (`party_id`, `application_id`, `credit_request_id`, `collateral_id`, `loan_id`, `document_id`) is the identity, type `Id`. Parent key columns (`from_party_id`, and so on) are not attributes.
- Every list attribute of section 3 with no child entity is one row of type `Record`. `policy` became the entity `insurance_policy`.
- Inline code sets are named `<entity>.<attribute>`. The values that the step chose are listed in the issue files `docs/spec/issues/a01-catalog-*.md`.
- Gate: `python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_context.py`.

## Resume notes

(none)
