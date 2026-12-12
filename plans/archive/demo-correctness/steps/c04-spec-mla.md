---
id: c04-spec-mla
status: done
depends_on: [c03-respa-duties]
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/CHANGELOG.md
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/institution
  - data/reference
  - tests
  - docs/data-dictionary.md
  - docs/glossary.md
  - plans/archive/demo-correctness/records
lane: none
gate: python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_issues.py && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T20:28:30Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Specify the Military Lending Act

## Why

The owner brought the Military Lending Act in (decision D-17).

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-17. `plans/archive/demo-correctness/reference/military-lending-act.md`: each section.
- Specification: Part I section E; section 5 (AR-03); sections 3.6, 3.7, 7.3, 7.5, 8 and 9.

## Change

- Add a group "MLA" to Part I section E. Number its requirements from 240.
- Add the rule `AR-21` (Military Lending Act coverage) from the decision table of the note. Credit that Regulation Z does not cover is outside. The exclusions of the note apply.
- Covered-borrower check: a recorded fact with its method, its source, its date and its result. Say when the check must happen and what record keeps the safe harbor. The product has no real connection: a person records the result, or the fictional credit bureau gives it.
- The military annual percentage rate (MAPR): the charges that it includes and the limit of 36 percent. It uses the APR method of the product.
- The limitations on terms: one check for each limitation of the note that an origination system can read from the loan terms.
- The disclosures: one notice with the statement of the MAPR and the description of the payment obligation, and a record of the oral disclosure.
- Add the conditions to G-03 and G-05, and the regime `mla` to section 7.5.
- The Servicemembers Civil Relief Act stays out of scope. Say so.
- The regulation text in the reference notes decides. You have no web access, so do not cite a paragraph that the notes do not hold. Where a note says `NOT VERIFIED` or "inference of the author", mark the specification text **[U]** and write an issue file with the status `deferred` for the owner.
- Mark the text of an owner decision **[P: owner decision 2026-12-09; counsel to confirm]**.
- Give each new rule, deadline, notice, gate condition and acceptance test the next free number of its kind, unless this step names the number. Add each new ID to `plans/archive/demo-correctness/records/new-ids.md` with one line that says what it is. Later steps read that file.
- Section 3 and section 4 are also data. For each attribute, entity and code that you add there, add the catalog row in your own files `data/reference/attributes.d/<step-id>.csv`, `data/reference/code_sets.d/<step-id>.csv` and `data/reference/entities.d/<step-id>.csv`. Then run `python3 scripts/gen_data_dictionary.py`. A new `OI-` item needs a row in `docs/institution/decisions.csv`.
- Add each acceptance test to section 11 with its inputs and its expected result. Take the cases from the "Test cases" section of the reference note where it has them.
- Add the changes to the entry of revision 4 in `docs/spec/CHANGELOG.md`.
- Change no product code. Do not remove a row of `docs/spec/deferred.csv`: the code step that builds a requirement removes its row.

## Done when

- AR-21, the MAPR, the limitations, the notice and the regime have acceptance tests from the test cases of the note.
- `plans/archive/demo-correctness/records/new-ids.md` lists each new ID.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- Read the Military Lending Act part of the [primary source check](../records/c-source-audit.md). Distinguish the safe harbor, the simulation, the supported MAPR calculation and the actual disclosure and terms tests.
