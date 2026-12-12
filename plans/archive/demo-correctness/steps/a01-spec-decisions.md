---
id: a01-spec-decisions
status: done
depends_on: [s01-spec]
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
claimed_at: "2026-12-09T18:52:59Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Write the owner decisions D-1 to D-8 into the specification

## Why

The owner decided eight open questions on 2026-12-09. The specification leads the code, so the decisions go into the specification before a code step builds them.

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`: rows D-1 to D-8 and the working readings.
- `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`: sections 2, 4 and 5. `plans/archive/demo-correctness/reference/fca-duties-flood-territory-rights.md`: sections A, B and D.
- The issue files `systest-o1-hpml-status-hidden`, `systest-o2-joint-intent-timing`, `systest-o3-hmda-lock-pending-application`, `systest-o4-consumer-repayment-source`, `systest-s04-purpose-analysis-stale`, `systest-s01-flood-escrow` and `systest-s02-flood-coverage` in `docs/spec/issues/`.
- Specification: section 3.1 (`tax_id`), section 5 (AR-01, AR-05, AR-13, AR-16), section 7.2, section 7.3 (G-03, G-05, G-08) and section 11.

## Change

- D-1: keep requirement 177 as it is in section 3.1. Add a row for 177 to `docs/spec/deferred.csv`: the tax ID is stored as plain text, and the owner set security work aside on 2026-12-09. Look at the screens: say in the reason if the displays mask the tax ID or not. Correct the help text of the attribute `tax_id` in the catalog so that it does not say that the value is encrypted.
- D-2: give AR-05 a result with two parts. The HPML status comes from the coverage, the lien, the size and the rate spread. The second-appraisal part is `pending` until the facts of the seller's acquisition and of the consumer's contract are on file. Escrow and the first appraisal follow the HPML status and do not wait for the second-appraisal part. Say what each gate reads.
- D-3: G-03 needs the evidence of joint intent when the application has two applicants or more. Write the working reading of D-3 on evidence with a later date.
- D-4: write the working reading of D-4 for G-08: what a final action is, and the two refusals with their reasons.
- D-5: in AR-13, limit the test of the primary repayment source to business loans, in the words of 12 CFR 614.4260 from the note. A consumer loan does not wait on a repayment source.
- D-6: in AR-01, write the working reading of D-6: a stale analysis, the `indeterminate` result and the task for a named person.
- D-7: in section 7.2, write for each of DL-17, DL-26, DL-27, DL-28, DL-29, DL-33 and DL-34 the status after a denial, after a withdrawal and after a reversed denial. Use the trigger words of each regulation from section A of the note. The statuses can differ. Where the text does not decide, keep the row due (the more restrictive reading) and write a deferred issue.
- D-8: in AR-16, say how the escrow result joins across collateral links, what the attribute holds when AR-16 is `indeterminate` or has an approved override, and when notice N-07 goes out for escrow that "may become required". Make the code set `escrow_exception_basis` hold each exception of 12 CFR 614.4935 that the note lists.
- Set each issue file above to `applied` with a `## Resolution` section, or to `deferred` with the reason.
- The regulation text in the reference notes decides. You have no web access, so do not cite a paragraph that the notes do not hold. Where a note says `NOT VERIFIED` or "inference of the author", mark the specification text **[U]** and write an issue file with the status `deferred` for the owner.
- Mark the text of an owner decision **[P: owner decision 2026-12-09; counsel to confirm]**.
- Give each new rule, deadline, notice, gate condition and acceptance test the next free number of its kind, unless this step names the number. Add each new ID to `plans/archive/demo-correctness/records/new-ids.md` with one line that says what it is. Later steps read that file.
- Section 3 and section 4 are also data. For each attribute, entity and code that you add there, add the catalog row in your own files `data/reference/attributes.d/<step-id>.csv`, `data/reference/code_sets.d/<step-id>.csv` and `data/reference/entities.d/<step-id>.csv`. Then run `python3 scripts/gen_data_dictionary.py`. A new `OI-` item needs a row in `docs/institution/decisions.csv`.
- Add each acceptance test to section 11 with its inputs and its expected result. Take the cases from the "Test cases" section of the reference note where it has them.
- Add the changes to the entry of revision 4 in `docs/spec/CHANGELOG.md`.
- Change no product code. Do not remove a row of `docs/spec/deferred.csv`: the code step that builds a requirement removes its row.

## Done when

- Each of D-1 to D-8 has specification text with the mark of the owner decision.
- Each of D-2 to D-8 has one acceptance test or more in section 11, with an expected result.
- `plans/archive/demo-correctness/records/new-ids.md` lists each new ID.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- Ralph attempt 1 failed: 26 failed, 94 errors, 3,052 passed. The catalog changed `escrow_required` from Bool to Tri, but existing engine writes use Python bool. Restore Bool; FactStore encodes and reads Unknown for Bool. The independent exact gate must run again on the candidate.

- Read the [primary source check](../records/a01-source-audit.md). Keep each rule predicate distinct. Where the check qualifies a reference note, record the correction and any reading that still needs counsel.
