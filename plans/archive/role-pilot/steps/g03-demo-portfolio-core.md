---
id: g03-demo-portfolio-core
status: done
depends_on: [c06-home-work-lists, c07-appraiser-desk, d05-decision-screen-scored, d06-score-notices, e01-regime-status]
touches:
  - src/los/demo
  - src/los/commands/demo_data.py
  - data/demo
  - tests/demo
  - data/reference/system_tables.d/g03-demo-portfolio-core.csv
  - tests/api/operation_roles.d/g03-demo-portfolio-core.csv
lane: none
gate: python3 scripts/dev.py test tests/demo tests/test_cli.py && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T04:27:06Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Add the demonstration portfolio: one application in each stage of the work

## The finding (F-02, high)

Read `plans/archive/role-pilot/reference/findings.md`, row F-02. After `los load`, nine of ten applications are in the state `inquiry` with no determination. A tester of a role sees no work: no application waits for an analysis, a valuation, a closing or a booking.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-1, D-3, D-4 and D-6.
- `test-cases/flows.py` and `test-cases/data.py`: the order of the calls that take a loan file from the first contact to a booked loan, and the form of the synthetic people. Use them as a model. The product must not import `test-cases/`.
- `src/los/operations/__init__.py` (`open_session`, `call_operation`): how a client calls an operation in the same process. `src/los/commands/api.py` is an example.
- `src/los/commands/load.py` for the form of a command module.
- `scripts/check_api_parity.py`: the import rule for a client of the operations.

## Change

- Write the tests first, in a new folder `tests/demo/`.
- Make a package `src/los/demo/`. It is a client of the operations, as the screens are: it calls `call_operation` and imports nothing else from the product.
- A portfolio is a set of files in `data/demo/portfolio/`, one JSON file for each application. A file is a list of steps. Each step has the time of the demonstration clock, the acting user, the name of the operation, its path values and its body. A step can save a value of the answer under a name, and a later step can use the name. Write the form of the file in `data/demo/README.md`.
- The runner sets the clock for each step, calls the operation as the user of the step and stops with a clear error when an answer is not the one that the step expects. The acting user of each step has a role that may do the act: the portfolio goes through the same gates and controls as a person.
- At the end, the runner sets the clock to the demonstration date of D-6.
- Add the command `los demo-data` (`--db`): it runs the portfolio on a database that `los load` made. It refuses a database that holds a portfolio already.
- Write these applications. Each person and each business is invented. Give each application to one of the two loan officers and to the customer service representative, so that "my applications" differs between the two officers.

| File | What it shows |
| --- | --- |
| `01-new-home-loan` | A consumer home loan that the customer service representative took yesterday. Data is missing. |
| `02-incomplete-notice` | An application that is incomplete, with the notice of incompleteness sent and the days that count. |
| `03-valuation-ordered` | A farm real estate loan in underwriting. The valuation is ordered from the evaluator of the appraiser user and is not complete. |
| `04-scored-approve` | A small consumer loan with a credit report and a score of 760. The scorecard recommends `approve`. No decision yet. |
| `05-judgmental` | An agricultural operating loan over the scorecard limit. It waits for the analysis and the credit narrative. |
| `06-approved-commitment` | An approved loan. The notice of action went out. It waits for the answer of the applicant. |
| `07-closing` | A consumer home loan in the closing stage. One condition before closing is open. |
| `08-booked-home` | A booked consumer home loan with each duty met: Loan Estimate, Closing Disclosure, appraisal copy, HMDA row. |
| `09-booked-farm` | A booked agricultural loan of a limited liability company with two owners. One owner is a young farmer. |
| `10-denied-scored` | A scored denial with a score of 610: the notice of action with the score, the key factors and the bureau. |

- A test runs the whole portfolio on a new database and proves the status of each application. A second test proves that two runs on two new databases give the same application numbers, statuses and determinations.

## Do not change

- The seed scenarios in `data/seed/`. The operations. Files outside `touches`. The `gate` command.

## Done when

- `python3 scripts/dev.py los demo-data` gives ten applications in the stages of the table, with no error.
- The gate passes.

## Record

Date of the work: 2026-12-07.

Command: the `gate` command of this step. Result: passed (21 tests of the step and the command line, 0 parity problems, lint and format clean, 2806 tests).

What later steps need:

- The command is `los demo-data` (`--db`). The package is `src/los/demo/`. The form of a file is in `data/demo/README.md`.
- `run_portfolio(db_path, folder)` returns the saved names of each file. `app` is the application ID.
- The runner puts the steps of all files in the order of their times. Thus the application numbers follow the times, not the file names. The seed applications keep the numbers before them.
- The command refuses a database that holds a party with a name of the portfolio. A failed run leaves a part of the portfolio: load again.
- The rate of a consumer home loan is set on 2027-02-22 or later, because the table of average prime offer rates starts there.
- Step 04 and step 10 have no valuation and thus no Loan Estimate deadline.
- On the demonstration date no application of the portfolio has the mark `out_of_compliance`. No legal deadline is late or missed. The waiting periods (DL-02, DL-05, `DL-14 waiting`) are not duties that can be late.
- The step adds no operation and no table. Thus it has no file in `system_tables.d` or `operation_roles.d`.

Defect found, outside the files of this step (for `k01-walk-findings`):

- The notice of action (N-01) of a scored denial prints the name of the credit bureau without "(fictional)". Decision D-3 wants the word on each notice that prints the name. N-12 and N-13 add it (`src/los/notices/content.py`, `_fictional`).

## Resume notes

(none)
