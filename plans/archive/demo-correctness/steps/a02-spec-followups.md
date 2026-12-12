---
id: a02-spec-followups
status: done
depends_on: [a01-spec-decisions]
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
claimed_at: "2026-12-09T19:03:23Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Write the older follow-ups D-9 and D-10 into the specification, and sweep the claims

## Why

Earlier revisions left follow-ups for code. Some have no specification text yet. Decision D-1 also showed that a requirement can be marked `done` with only a catalog row. This step finds each such claim.

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`: rows D-1, D-9 and D-10.
- `docs/spec/issues/s01-spec-revision-3-code-followups.md` (items 1 and 6 to 8) and `docs/spec/issues/g01-spec-revision-2-code-followups.md` (each line).
- `plans/archive/demo-correctness/reference/fca-duties-flood-territory-rights.md`: sections C and E. `plans/archive/demo-correctness/reference/fca-credit-structure.md`: the section on 12 CFR 617.7125.
- Each issue file with `status: deferred` in `docs/spec/issues/`.
- Specification: section 5 (AR-09, AR-14), section 6.2, section 7.2, section 10 (IC-1, IC-4).

## Change

- Check that the specification states the target of each follow-up. Write the text that is missing:
- AR-14 answers `not_applicable` when AR-01 is `consumer`, if section E of the note supports it.
- IC-1: each decision has a decider and a delegation, also a seeded decision. Remove the exception for the seeded decision.
- Completion events: DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-31 and DL-32 each need an event and an act that meets the row. DL-23 needs the event `evaluator_list_received`.
- IC-4: a locked HMDA register row keeps the fact, parameter and determination version IDs that built it.
- AR-09 and OI-06: a closing group, the costs that the group shares and the share of each loan. The shares sum to the cost. Requests on one application do not always close together.
- A duty that opens again: say when a change makes a new duty (for example a new structure as collateral makes a new DL-26), and that an act meets only the duty that it names.
- Follow-ups 6 to 8: the HMDA code and the sample words of each denial reason; the person who wrote the credit narrative as its source; an event for the receipt of a credit report.
- Sweep the claims. Run `python3 scripts/trace.py matrix`. Find each requirement of Part I that is `done`, has only a catalog file as evidence, and whose text names a calculation, a determination, a generation, a delivery, a check or a reconciliation. Write `plans/archive/demo-correctness/records/claims-sweep.md`: the ID, the text, the evidence, and one disposition: the code exists (name the file), a step of this plan builds it (name the step from `plan.md`), or it is not built. For "not built", add a row to `docs/spec/deferred.csv` with the reason.
- Write `plans/archive/demo-correctness/records/issue-dispositions.md`: for each issue file that is `deferred`, say if this revision applies it, if a step of this plan covers it (name the step), or if it stays deferred and why.
- The regulation text in the reference notes decides. You have no web access, so do not cite a paragraph that the notes do not hold. Where a note says `NOT VERIFIED` or "inference of the author", mark the specification text **[U]** and write an issue file with the status `deferred` for the owner.
- Mark the text of an owner decision **[P: owner decision 2026-12-09; counsel to confirm]**.
- Give each new rule, deadline, notice, gate condition and acceptance test the next free number of its kind, unless this step names the number. Add each new ID to `plans/archive/demo-correctness/records/new-ids.md` with one line that says what it is. Later steps read that file.
- Section 3 and section 4 are also data. For each attribute, entity and code that you add there, add the catalog row in your own files `data/reference/attributes.d/<step-id>.csv`, `data/reference/code_sets.d/<step-id>.csv` and `data/reference/entities.d/<step-id>.csv`. Then run `python3 scripts/gen_data_dictionary.py`. A new `OI-` item needs a row in `docs/institution/decisions.csv`.
- Add each acceptance test to section 11 with its inputs and its expected result. Take the cases from the "Test cases" section of the reference note where it has them.
- Add the changes to the entry of revision 4 in `docs/spec/CHANGELOG.md`.
- Change no product code. Do not remove a row of `docs/spec/deferred.csv`: the code step that builds a requirement removes its row.

## Done when

- Each follow-up of D-9 and D-10 has specification text and an acceptance test or a control test.
- `claims-sweep.md` has one row for each data-only claim, and each row has a disposition.
- `issue-dispositions.md` has one row for each deferred issue.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- Read the [primary source check](../records/a02-source-audit.md). The FCA note does not support a blanket YBS exclusion based on Regulation Z purpose. Record the limits of the demo rule.
- For the claims sweep, check 077, 152, 162, 165, 168 and 207 as catalog-only candidates. Decide their disposition from the full requirement, not a word match. Include 177 separately because D-1 names it.
- Complete the data definition for the AR-08 property-use test specified in s01. Section 3.5's `agricultural_land` is an FCA HVCRE input, not evidence of the HMDA primary use of the real property that contains the securing dwelling. Specify a separate versioned collateral fact `hmda_primary_agricultural_use` of type `Tri`, with the effective date, source and supporting evidence of F-1. Add its catalog row and regenerate the dictionary here. Step s03 implements the use of the fact. Do not change product code in this step.
