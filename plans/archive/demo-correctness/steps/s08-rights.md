---
id: s08-rights
status: done
depends_on: [s07-score-notice]
touches:
  - src/los
  - data/reference
  - data/seed
  - data/demo
  - tests
  - test-cases
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - docs/glossary.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T21:14:03Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Keep borrower-rights marks tied to the duties that survive

## Read first

- `plans/archive/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("FCA borrower rights after denial").
- `plans/archive/demo-correctness/reference/fca-duties-flood-territory-rights.md`, section C (12 CFR part 617), and `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, section 9.
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, items 15, 18 and 19.
- Specification section 7.2 and section 7.5.

## Change

Implement s01 items 15, 18 and 19. AR-09 decides the EIR disclosure. It does not decide all of Part 617. Evaluate coverage of each right under §§ 617.7000 and 617.7300 and the applicable subpart. Close closing-only rows when their trigger ceases to apply. Preserve written decision notice, actual receipt and the review window. Do not use a denial, a withdrawal and an FCRA notice as interchangeable events. Reopen applicable duties when a denial is reversed. Keep the evidence of the earlier state.

For items 15, 18 and 19 assert the individual rows and open tasks. DL-24 and DL-25 become `not_applicable` after denial or withdrawal. For an adverse action, DL-30 closes under § 1022.74(b) once the qualifying FCRA notice goes out. Stop the obsolete AR-18 task. Check a reversed denial, the remaining FCA notice and review duties, and the visible mark.

## Added by the owner decisions of 2026-12-09

- This step covers DL-18 to DL-25 and DL-30. Step `a03-denied-rows` covers the other seven rows (DL-17, DL-26 to DL-29, DL-33, DL-34). Build the status change after a denial, a withdrawal and a reversal in one place, so that the next step adds rows and no second mechanism.

## Done when

On a covered consumer file with no EIR duty, a missed FCA written decision notice still shows a problem. A withdrawal before a grant must not manufacture an adverse notice. A denied loan sheds closing work but keeps live notice work. A reversal restores only the duties that apply.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

- 2026-12-09: The same ordered lifecycle controls closing-only rows and their gate conditions. It distinguishes denial, express withdrawal and committee reversal even before the application state transition is stored. Completed and missed history stays on file. The next step extends `deadlines/ended_duties.py`, not a second terminal-state policy.
- A denial alone does not complete DL-30. The scoped written N-01 must contain the applicable FCRA adverse-action disclosure and prove delivery to that consumer. A review reversal reopens a fresh occurrence only for an affected request. A task stays open when another consumer of the request still needs a determination.
- Subpart D scope is independent of EIR. The [scope issue](../../../../docs/spec/issues/s08-part617-authority.md) records the evidence required of the demonstration. A valid written notice proves delivery to each primary applicant. Only actual receipt starts that applicant's review window. Applicant windows do not make a lender breach. The sources are [§ 617.7000](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-617/subpart-A/section-617.7000) and [§ 617.7300](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-617/subpart-D/section-617.7300), checked in the eCFR edition up to 2026-12-07.
- The native 980-test selected run and all 30 system cases passed. Separate projection tests used actual stored notice and receipt evidence and proved the missed written notice mark on a covered consumer file without an EIR duty. The driver records the full gate separately.

## Resume notes

(none)
