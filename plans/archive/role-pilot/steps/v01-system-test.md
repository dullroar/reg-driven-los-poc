---
id: v01-system-test
status: done
depends_on: [c07-appraiser-desk, c05-work-lists, d06-score-notices, e03-compliance-file, e05-hmda-lar-file, h02-feedback, k01-walk-findings]
touches:
  - test-cases/README.md
  - test-cases/run.py
  - test-cases/cases.py
  - test-cases/flows.py
  - test-cases/data.py
  - test-cases/harness.py
  - test-cases/results/cycle-3-run.md
  - test-cases/results/cycle-3-summary.md
  - data/reference/system_tables.d/v01-system-test.csv
  - tests/api/operation_roles.d/v01-system-test.csv
  - src/los/notices/render.py
  - src/los/notices/content.py
  - src/los/operations/credit_reports.py
  - tests/notices/test_n01_n03.py
  - tests/notices/test_render.py
  - tests/api/test_credit_reports.py
lane: none
gate: python3 test-cases/run.py && test -s test-cases/results/cycle-3-run.md && test -s test-cases/results/cycle-3-summary.md && grep -q "RC-07" test-cases/results/cycle-3-run.md && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T18:13:30Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Add system test cases for the roles, the credit bureau, the scored decision and the compliance marks, and run cycle 3

## Why

The system test drives the product from the outside, through the HTTP API. It is the final judge of each fix. The new parts of this plan have unit tests. This step proves them together, as a client sees them.

## Read first

- `test-cases/README.md`: the plan, the approach, the catalog of cases, the rule on expected results.
- `test-cases/results/cycle-2-summary.md` for the form of a summary.
- `plans/archive/role-pilot/reference/decisions.md` and `plans/archive/role-pilot/reference/role-matrix.md`: the oracle of the new cases, with the specification.
- The records of steps `b03-deadlines-final-status` (the finding on DL-03), `c02-operation-roles`, `d01-bureau`, `d04-scorecard`, `d06-score-notices`, `e01-regime-status`.

## Change

- Add these cases to the catalog of `test-cases/README.md` and to `test-cases/cases.py`. The expected result of each check comes from the specification, the institution decisions and the role matrix. It does not come from what the code does.

| Case | What it tests |
| --- | --- |
| RC-01 | The customer service representative enters an application; the product refuses that user for pricing and for "mark complete"; the loan officer does both. |
| RC-02 | The appraiser completes an appraisal for the evaluator of the order; a second user with no link to the evaluator is refused; the appraiser is refused on the credit request and on the decision. |
| RC-03 | The examiner: each `POST` operation of `GET /operations` is refused (but feedback); the reads pass; the values of the monitoring information are refused and the attempt is in the access log. |
| RC-04 | A scored approval: the credit report from the bureau, the recommendation `approve`, the scored decision, AR-18 and the credit score disclosure, DL-30 at the closing gate. |
| RC-05 | A scored denial: the reasons are specific; the notice of action holds the score, its range, the key factors and the bureau; AR-17 gives `content_required`. |
| RC-06 | The compliance marks: a missed Loan Estimate gives "out of compliance"; an `indeterminate` rule gives "attention" and then "in compliance" after the fact arrives; an agricultural loan gives "does not apply" for Truth in Lending. |
| RC-07 | The work lists: two loan officers see their own applications; an application number is unique and has the form of the decision. |

- If the record of step `b03-deadlines-final-status` says that the happy path does not give the written list of settlement providers, add that act to the flow, and name the change in the summary.
- Run all cases: `python3 test-cases/run.py --report test-cases/results/cycle-3-run.md`.
- Write `test-cases/results/cycle-3-summary.md` in the form of the cycle 2 summary: the result table, the new cases, each finding with its state, the limits that remain.
- A check that fails because the product is wrong is a correct result. Do not change the expected result. Write the finding in the summary with the state `open`. Then the gate fails, and the plan stops for the orchestrator.

## If the sandbox refuses a socket

Write the error under "Resume notes", set the status `blocked`, and write "operator: run `python3 test-cases/run.py --report test-cases/results/cycle-3-run.md`" there. Do not change the runner to go around the API.

## Do not change

- An expected result of a case that exists. The product. Files outside `touches`. The `gate` command.

## Done when

- All cases pass on a database that the repository makes.
- The gate passes.

## Record

2026-12-08. The parts of the gate passed:

| Command | Result |
| --- | --- |
| `python3 test-cases/run.py --report test-cases/results/cycle-3-run.md` | 30 of 30 cases passed, 1120 API calls |
| `python3 scripts/check_context.py` | passed |
| `python3 scripts/dev.py check` | lint passed, 3108 tests passed |

The files `cycle-3-run.md` and `cycle-3-summary.md` are not empty, and the run record holds RC-07.

Decisions that later steps need:

- SYS-D11 is fixed. The function `_fictional` moved from `notices/content.py` to `notices/render.py`. N-01, N-12 and N-13 use it. The stored `cra_name` does not change.
- SYS-D12 is fixed. `credit_reports.list` does not read the source of `used_in_decision` and `used_in_pricing`.
- One assertion in `tests/notices/test_n01_n03.py` now expects "(fictional)" after the bureau name (P-14).
- The full test run took almost 16 minutes. A time limit for the gate must be longer than that.

## Resume notes

Nothing remains. The notes below are the history of the step.

Orchestrator decision (2026-12-08): repair SYS-D11 and SYS-D12 in this step. Both checks follow decision D-3 and institution decision P-14, so the product is wrong and the checks stay. The product files and their tests are now in `touches`. For each finding, first write a unit test that fails because of it, then make the smallest repair: N-01 prints the bureau name with "(fictional)" as N-12 and N-13 do (do not store the word in `cra_name`); the credit report list gives `source` `third_party` after the pricing sets a use flag. Change no other behavior and no case or expected result. Then do "What remains after the repair" below.

2026-12-08. The work of this step is complete. The gate does not pass, because the product is wrong in two points. This is the stop for the orchestrator that "Change" describes.

**Failed check.** `python3 test-cases/run.py`: 28 of 30 cases pass. RC-04 and RC-05 fail with one check each.

| Finding | What is wrong | Probable place |
| --- | --- | --- |
| SYS-D11 | N-01 prints the name of the fictional credit bureau without "(fictional)" (decision D-3, P-14). | `src/los/notices/render.py`, the data of the AR-17 part. |
| SYS-D12 | The list of credit reports gives `source` null after the pricing names the report (decision D-3, P-14). | `src/los/operations/credit_reports.py`, `list_reports`. |

**Necessary decision (orchestrator).** Add a repair step for the two findings, or add the product files and their tests to `touches` of a step. This step does not change the product. Do not change the two checks.

**What remains after the repair.** Run `python3 test-cases/run.py --report test-cases/results/cycle-3-run.md`. Set the two findings in `test-cases/results/cycle-3-summary.md` to `fixed`, and bring the counts up to date. Run the gate. Write the "Record".

No file was necessary in `data/reference/system_tables.d/` or `tests/api/operation_roles.d/`.

**Second check (2026-12-08, a later attempt).** `python3 test-cases/run.py` on commit `e71bb0d`: the same result, 28 of 30 cases pass, with the same two failed checks. No repair arrived since the first attempt. A new attempt of this step can not pass until the product changes.
