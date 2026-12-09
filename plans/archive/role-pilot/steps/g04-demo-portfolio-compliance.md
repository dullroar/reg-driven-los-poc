---
id: g04-demo-portfolio-compliance
status: done
depends_on: [g03-demo-portfolio-core]
touches:
  - src/los/demo
  - data/demo
  - tests/demo
  - data/reference/system_tables.d/g04-demo-portfolio-compliance.csv
  - tests/api/operation_roles.d/g04-demo-portfolio-compliance.csv
lane: none
gate: python3 scripts/dev.py test tests/demo && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T05:23:37Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Add to the demonstration portfolio the applications that show each compliance mark

## Why

The compliance dashboard must show each of the four marks on the first visit: out of compliance, attention, in compliance, does not apply. The portfolio of step `g03-demo-portfolio-core` holds loans that are in order. A compliance specialist and an examiner need loans that are not.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-5.
- The record of step `g03-demo-portfolio-core` (the form of a portfolio file and the runner) and of step `e01-regime-status` (when each mark comes).
- The seed scenarios `s05-lending-limit-group`, `s06-flood-home`, `s10-hpml-purchase` in `data/seed/` and the acceptance tests in `tests/acceptance/` for the facts that give each outcome.

## Change

- Write the tests first: for each new application, the mark of the regime that the table names.
- Add these applications in `data/demo/portfolio/`:

| File | What it shows | Mark |
| --- | --- | --- |
| `11-late-loan-estimate` | A consumer home loan for which the Loan Estimate did not go out in three business days. The demonstration clock is past the deadline. | Truth in Lending and TRID: out of compliance |
| `12-late-action-notice` | A denied application with no notice of action after the legal deadline. | Equal credit opportunity: out of compliance |
| `13-flood-no-insurance` | A home in a special flood hazard area. The notice went out. No insurance policy is on file. The closing gate blocks. | Flood insurance: attention |
| `14-deadline-near` | A consumer home loan with a legal deadline that is due in two days. | Attention in the regime of that deadline |
| `15-missing-fact` | An agricultural loan with a missing fact, so that one rule is `indeterminate`. A task asks for the fact. | Attention in the regime of that rule |
| `16-hpml` | A higher-priced mortgage loan with the added appraisal duties. | Higher-priced mortgage loan: in compliance or attention, as the facts give |
| `17-over-lending-limit` | An agricultural loan of a group of related borrowers that is over the lending limit. The decision gate blocks. | Lending limit: attention |
| `18-override-waits` | A loan with an override of a rule outcome that waits for the second user. | Attention in the regime of that rule |

- Do not write a row into the database to make a mark. Make each state through the operations and the demonstration clock, as it comes about in real work: an act that a user did not do in time.
- If the product refuses to make one of these states through the operations, that can be a correct control. Write the refused call in the record, and build the nearest state that the product allows.
- A test proves that the dashboard operation gives one application or more for each of the four marks, and that an agricultural loan has "does not apply" for Truth in Lending.

## Do not change

- The ten applications of step `g03-demo-portfolio-core`, but their clock times when the new files need room. The operations. Files outside `touches`. The `gate` command.

## Done when

- The portfolio holds 18 applications, and the two runs of the determinism test are equal.
- The gate passes.

## Record

Date of the work: 2026-12-07.

Command: the `gate` command of this step. Result: passed (35 tests of `tests/demo`, 0 parity problems, lint and format clean, 2835 tests in about 18 minutes). After that run, the step added one test (the decision gate of file 17). Then `dev.py test tests/demo` (36 passed), `dev.py lint` and `check_context.py` passed.

What later steps need:

- The portfolio holds 18 applications: files 11 to 18 are new. `data/demo/README.md` has the table of their marks. The tests are in `tests/demo/test_compliance_marks.py`.
- File 11 runs `jobs.run_daily` on the demonstration date. The job sets the late deadlines to `missed`. It reads each application, also the seed applications.
- No file of the first ten changed. File `test_portfolio.py` now names the two files that are late on purpose.
- The missing fact of file 15 is `year_began_farming` (rule AR-14). The override of file 18 is on AR-11.
- The decision gate refuses the approval of file 17. A test makes the call.
- The step adds no operation and no table. Thus it has no file in `system_tables.d` or `operation_roles.d`.

States that the product did not give, and the nearest state that the step built:

- File 13 (flood, attention). A designated loan with no insurance gets the mark `in_compliance`: DL-28 has no due date. The notice N-06 went out and no receipt is recorded, but DL-27 also has no due date. No call was refused. The officer asks for an override of AR-16, which waits. This gives `attention`, and the closing gate still blocks.
- File 17 (lending limit, attention). The outcome `over_limit` gives the mark `in_compliance`, because D-5 has no rule for it. The officer asks for an override of AR-15, which waits. This gives `attention`, and the decision gate still blocks.

Defects found, outside the files of this step (for `k01-walk-findings`):

- DL-27 never gets a due date through the operations. `expected_closing_date` in `src/los/deadlines/conditions.py` reads the payload of an event. No operation puts the date in an event; the operations record it as a fact of the credit request. Thus the flood notice cannot be near or late.
- A loan over the lending limit, or a flood loan with no insurance, shows `in_compliance` before the gate milestone. A reader can find this wrong. A change needs a decision of the owner about D-5.

Note on file 14: without the appraisal copy, DL-14 was `missed` with the date of the valuation as its due date. The file sends the copy. The step did not check if that due date is correct.

## Resume notes

(none)

## Resume notes

(none)
