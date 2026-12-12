---
id: t02-spec-atr
status: done
depends_on: [t01-spec-trid]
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
claimed_at: "2026-12-11T18:04:10Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Specify ability to repay, the debt-to-income ratio and the qualified mortgage test

## Why

The specification says that ability to repay is "not specified in this draft" (OI-08). The owner put it in scope (decision D-12).

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-12. `plans/archive/demo-correctness/reference/ability-to-repay-qm.md`: each section.
- Specification: Part I rows 017, 018 and 038; section 3.6; section 5 (AR-03, AR-05); section 7.3; OI-08 and its answer; `docs/spec/deferred.csv` row 038.

## Change

- Add the rule `AR-22` (ability to repay and qualified mortgage): the scope, the eight factors, the verification with third-party records, and the payment that the determination uses.
- 038: define total monthly debt, total monthly income and the ratio, in the words of the note. The product also gives residual income.
- The small creditor portfolio qualified mortgage: each condition of the note, the points and fees limit with the amounts of 2026 and 2027 as parameters, and the small creditor test with its thresholds as parameters. Mark an amount that the note could not verify **[U]**.
- Safe harbor or rebuttable presumption: the test and its thresholds.
- Gates: G-03 needs an ability-to-repay determination for a covered transaction. Say what G-05 needs. AR-05 reads the qualified mortgage result for the appraisal exemption.
- Retention: the evidence stays for the period that the note gives.
- Change OI-08 and its answer. The HMDA debt-to-income field reads the ratio.
- The regulation text in the reference notes decides. You have no web access, so do not cite a paragraph that the notes do not hold. Where a note says `NOT VERIFIED` or "inference of the author", mark the specification text **[U]** and write an issue file with the status `deferred` for the owner.
- Mark the text of an owner decision **[P: owner decision 2026-12-09; counsel to confirm]**.
- Give each new rule, deadline, notice, gate condition and acceptance test the next free number of its kind, unless this step names the number. Add each new ID to `plans/archive/demo-correctness/records/new-ids.md` with one line that says what it is. Later steps read that file.
- Section 3 and section 4 are also data. For each attribute, entity and code that you add there, add the catalog row in your own files `data/reference/attributes.d/<step-id>.csv`, `data/reference/code_sets.d/<step-id>.csv` and `data/reference/entities.d/<step-id>.csv`. Then run `python3 scripts/gen_data_dictionary.py`. A new `OI-` item needs a row in `docs/institution/decisions.csv`.
- Add each acceptance test to section 11 with its inputs and its expected result. Take the cases from the "Test cases" section of the reference note where it has them.
- Add the changes to the entry of revision 4 in `docs/spec/CHANGELOG.md`.
- Change no product code. Do not remove a row of `docs/spec/deferred.csv`: the code step that builds a requirement removes its row.

## Done when

- AR-22, the ratio and the qualified mortgage test have acceptance tests from the test cases of the note.
- `plans/archive/demo-correctness/records/new-ids.md` lists each new ID.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `02a3c5b`. The catalog, parameter, issue, dictionary, context, scope, and secret checks passed, with 4,569 tests and 23 subtests.
- AR-22 and AT-81 through AT-94 specify evidence and outcomes for later implementation. Ability to repay is separate from QM status and the QM appraisal exemption. The 2027 points-and-fees tiers are published. The 2027 small-creditor asset threshold, cross-year table selection, and unmodeled appraisal and filing details stay in `t02-atr-unverified`.

## Resume notes

- Read the ability-to-repay and qualified-mortgage rows in the [primary source check](../records/t-source-audit.md). Identify conditional factors and avoid treating an unverified table as current law.
