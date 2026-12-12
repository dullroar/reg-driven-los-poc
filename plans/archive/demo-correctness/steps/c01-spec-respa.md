---
id: c01-spec-respa
status: done
depends_on: [b07-checkpoint]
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
claimed_at: "2026-12-10T18:37:23Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Specify RESPA (Regulation X) for origination

## Why

The specification set RESPA aside (OI-10). The owner brought it in if it is still current (decision D-17). The reference note gives the answer and the text.

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-17. `plans/archive/demo-correctness/reference/respa-regulation-x.md`: each section, first the answer on whether the regulation is in force.
- Specification: Part I section E; section 5 (AR-03, AR-04); sections 7.1, 7.2, 7.5, 8 and 9; OI-10.

## Change

- If the note says that Regulation X is not in force, stop. Set this step to `blocked` and write the reason. Do not guess.
- Add a group "RESPA" to Part I section E. Number its requirements from 226.
- Add the rule `AR-20` (RESPA coverage) from the decision table of the note: the coverage, each exemption, and the partial exemption of a loan that has the integrated disclosures.
- Add one deadline for each origination duty that the decision table of the note gives to a loan of this lender, with its trigger, its due time, its calendar and its citation. Add one notice for each document that the lender must give. Do not add a duty that the note says Regulation Z supplies or that applies only to a reverse mortgage. The acreage of the property is not an input: the note says that the exemption for 25 acres or more is gone.
- Add the regime `respa` to section 7.5 with its rules and deadlines. Give its rows a status after a denial or a withdrawal.
- Escrow accounts (12 CFR 1024.17): write the limits and the initial escrow account statement as requirements. Step `t07-escrow-estimate` builds them with the escrow estimate.
- Section 8 of 12 U.S.C. 2607 (kickbacks) is a conduct rule. Specify only a record that the product can keep, if the note names one. Say that the product does not detect a kickback.
- The servicing rules stay out of scope. Say which exemption for a Farm Credit lender the note found.
- Change OI-10: RESPA and the Military Lending Act are in. The other regimes stay set aside.
- The regulation text in the reference notes decides. You have no web access, so do not cite a paragraph that the notes do not hold. Where a note says `NOT VERIFIED` or "inference of the author", mark the specification text **[U]** and write an issue file with the status `deferred` for the owner.
- Mark the text of an owner decision **[P: owner decision 2026-12-09; counsel to confirm]**.
- Give each new rule, deadline, notice, gate condition and acceptance test the next free number of its kind, unless this step names the number. Add each new ID to `plans/archive/demo-correctness/records/new-ids.md` with one line that says what it is. Later steps read that file.
- Section 3 and section 4 are also data. For each attribute, entity and code that you add there, add the catalog row in your own files `data/reference/attributes.d/<step-id>.csv`, `data/reference/code_sets.d/<step-id>.csv` and `data/reference/entities.d/<step-id>.csv`. Then run `python3 scripts/gen_data_dictionary.py`. A new `OI-` item needs a row in `docs/institution/decisions.csv`.
- Add each acceptance test to section 11 with its inputs and its expected result. Take the cases from the "Test cases" section of the reference note where it has them.
- Add the changes to the entry of revision 4 in `docs/spec/CHANGELOG.md`.
- Change no product code. Do not remove a row of `docs/spec/deferred.csv`: the code step that builds a requirement removes its row.

## Done when

- AR-20, the deadlines, the notices and the regime have acceptance tests from the test cases of the note.
- `plans/archive/demo-correctness/records/new-ids.md` lists each new ID.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- Read the RESPA part of the [primary source check](../records/c-source-audit.md) before writing coverage, exceptions or duties. Do not copy the note's abbreviated decision table as the full rule.
