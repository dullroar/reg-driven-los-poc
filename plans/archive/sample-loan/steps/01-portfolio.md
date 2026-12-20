---
id: 01-portfolio
status: done
depends_on: []
touches:
  - data/demo/portfolio/20-sample-loan.json
  - data/demo/README.md
  - data/demo/generate_loan_estimate_schedules.py
  - tests/demo
  - tests/controls/test_ic_1_seed_demo.py
  - tests/test_demo_command.py
  - plans/sample-loan
lane: none
gate: python3 scripts/dev.py test tests/demo tests/controls/test_ic_1_seed_demo.py tests/test_demo_command.py && python3 scripts/dev.py lint
test_level: full
claimed_by: ""
claimed_at: ""
evidence: "2026-12-19: the gate command on Windows: all tests of tests/demo and tests/controls/test_ic_1_seed_demo.py pass, lint passes. Three tests of tests/test_demo_command.py fail on Windows only (file mode bits, path separator); see the Record."
---

# Add the sample loan to the demonstration portfolio

## Read first

- `plans/sample-loan/reference/design.md`: the facts and the decisions.
- `data/demo/README.md`: the form of a portfolio file and its limits.
- `data/demo/portfolio/13-flood-no-insurance.json`: a consumer home loan in a flood hazard area, approved, with the closing gate blocked. It is the nearest example.
- `data/demo/portfolio/03-valuation-ordered.json` and `09-booked-farm.json`: farm facts and farm real estate.
- `data/demo/portfolio/02-incomplete-notice.json`: the notice of incompleteness.

## Change

- `data/demo/portfolio/20-sample-loan.json`: the steps of the sample loan, from the receipt on 2026-12-30 to the accepted commitment on 2027-03-02. Follow the story of decision D-2 and the state of decision D-3.
- `tests/demo/test_sample_loan.py`: a new test. It makes a demonstration database one time and proves these results:
  - the application `A-2026-0002` exists, and its two applicants are `John Smith` and `Mary Smith`;
  - the requested amount is 425000.00, the note rate is 7.850 and the term is 360 months;
  - the collateral has 240 acres, a home, and a completed valuation of 590000.00;
  - the flood determination gives zone AE in a special flood hazard area;
  - the young, beginning and small farmer rule (AR-14) gives `ybs`;
  - the decision is `approve` and the commitment is accepted;
  - the closing check does not pass, and the flood insurance condition is open;
  - no deadline of the application has the status `missed`;
  - the highest application number of 2027 is the same as with the portfolio files 01 to 19 only.
- `data/demo/README.md`: add the file to the tables. Say that it is the sample loan and that its number is `A-2026-0002`.
- `data/demo/generate_loan_estimate_schedules.py`: add the file to its list, if the Loan Estimate of the sample loan uses a generated schedule.
- An existing test in `touches` that counts the applications of the portfolio: change the count only. Do not remove a check.

## How to work

Build the file in small parts. After each part, make a database and read the result:

```bash
python3 scripts/dev.py los demo --db var/sample.sqlite3 --reset --prepare-only
python3 scripts/dev.py los api call applications.list --db var/sample.sqlite3 --user u-officer
```

An answer that a step does not expect stops the run and names the step. Read the error. It names the missing fact or the role that the act needs.

## Do not change

- Files outside `touches`. The `gate` command. A rule, an operation or a screen.
- The portfolio files 01 to 19.

## Done when

- The gate passes.
- `python3 scripts/dev.py los demo --db var/sample.sqlite3 --reset --prepare-only` ends with no error.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date. Write below this line the state that the file reaches, each difference from `reference/design.md`, and the saved names that the walk needs (the application number, the names of the open conditions).

## Result

- State: the application `A-2026-0002` is in `closing_prep` on the demonstration date. The decision is `approve` by `u-appr1`. The commitment is accepted. The closing check does not pass. The flood insurance duty (DL-28) is open.
- Differences from the first design, now in `reference/design.md` as D-1, D-8 and D-9: the number is `A-2026-0002`, the property has two collateral records, and AR-08 stays `indeterminate`.
- The test proves the sum of the two relied-on appraisals (590000.00), not one valuation of 590000.00.
- Names for the walk: application `A-2026-0002`, applicants `John Smith` and `Mary Smith`, loan officer `u-officer`, customer service representative `u-csr`, appraiser `u-appraiser`, underwriter `u-uw1`, approver `u-appr1`. Saved names in the file: `app`, `john`, `mary`, `request`, `collateral` (home site), `land`, `structure`.
- Windows: the tests `test_only_the_owner_reads_the_key`, `test_an_empty_key_file_gets_a_new_key` and `test_the_default_database_is_in_var` of `tests/test_demo_command.py` fail on Windows with and without this plan. They compare file mode bits and a path with `/`. Run the gate on Linux for a full pass.
- The main function of `data/demo/generate_loan_estimate_schedules.py` fails on `main` before this plan: files 07 and 08 have two pricing steps. Its function `refresh` for one file made the schedule of file 20. The owner then asked for the repair: see `records/repairs.md`.
