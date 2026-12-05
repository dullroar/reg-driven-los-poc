---
id: g06a-check-catalog-tables
status: done
depends_on: [g01-spec-revision-2]
touches:
  - scripts/check_catalog.py
  - tests/test_check_catalog.py
  - tests/tools/test_check_scripts.py
lane: none
gate: python3 scripts/check_catalog.py && python3 scripts/dev.py test tests/test_check_catalog.py tests/test_catalog.py && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: "Gate passed on 2026-12-04: check_catalog.py reports 0 problems; test_check_catalog.py, test_catalog.py and dev.py check pass (1804 tests). Counts before to after: names 260 to 299, IDs 136 to 149, codes 140 to 139. Helper valid_catalog in tests/tools/test_check_scripts.py now writes each spec pair under its own entity."
---

# `check_catalog.py` reads the table of 3.14 and ignores notes in the code sets

The orchestrator added this step on 2026-12-04. Step `g07-verify` stopped as blocked: `python3 scripts/check_catalog.py` reports 8 problems. The orchestrator checked them. None is a missing attribute or code. The checker reads the specification in a way that the two revisions broke:

1. Section 3.14 (added in revision 1) has the columns `Entity | Attribute | Type | Cl | Req | Meaning | Rule`. `spec_names` takes the names in backticks from the first column, so it reads the entity names (`credit_request`, `party`, ...) as attribute names. It also takes the **Req** cell from the last column, but here the last column is `Rule`. All 42 pairs (entity, attribute) of 3.14 are in the catalog.
2. Section 4, set `PartyRole` (revision 2): the cell ends with a note in parentheses that names `legal_entity` in backticks. `legal_entity` is a party kind, not a role. `spec_codes` reads it as a code.

## Change

- `scripts/check_catalog.py`:
  - `spec_names`: from each header row, find the column `Attribute` and the column `Req` by name. Take the names from the `Attribute` column and the IDs from the `Req` column. A table with no `Req` column gives no IDs. When the header also has a column `Entity`, also check that each pair (entity, attribute) of the row is an attribute of the catalog, a key, or in `catalog_differences.csv`; report a pair that is not, with the subsection. Keep the special cases of 3.10, 3.13 and `RECORD_SECTIONS`.
  - `spec_codes`: remove each part in parentheses `( ... )` from the cell before it finds the codes.
  - Update the docstring (points 3 and 5) to say this.
  - Do not remove any other check, and do not add rows to `catalog_differences.csv`. The check must not get weaker. Before you change the code, write down the number of names, IDs and codes that it finds. After the change, the names must be the old names minus the entity names of 3.14 plus the attribute names of 3.14, the IDs must be the old IDs plus the **Req** IDs of 3.14, and the codes must be the old codes minus `legal_entity`. Write these numbers in the `Record`.
- `tests/test_check_catalog.py` (new; start with a docstring with a `Run me when:` line if the other tests have one): unit tests on small text samples. A table `Attribute | ... | Req` gives its names and IDs. A table `Entity | Attribute | ... | Req | ... | Rule` gives the attribute names, the IDs of the `Req` column, and no entity names. A pair whose attribute is not in the catalog is reported. A code-set cell `a`, `b` (note: `c`) gives `a` and `b` only.

## Do not change

- The specification, the catalog files, `catalog_differences.csv`. Files outside `touches`. The `gate` command.

## Done when

- The gate passes: `python3 scripts/check_catalog.py` reports 0 problems.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date. Write the counts before and after.

## Resume notes

Reopened by the orchestrator on 2026-12-04. Your diagnosis was right, and your counts match what the step asks (names 260 to 299, IDs 136 to 149, codes 140 to 139). `tests/tools/test_check_scripts.py` is now in `touches`. Allowed change there: only the helper `valid_catalog`, so that it writes each pair of `spec_pairs(text)` under its own entity (and uses the entities that already exist). Do not change the assertions of the three tests, and keep the pair check. Your work is on the tag `keep/g06a-check-catalog-tables`. Restore it: `git checkout keep/g06a-check-catalog-tables -- scripts/check_catalog.py tests/test_check_catalog.py`, then fix the helper and run the gate.
