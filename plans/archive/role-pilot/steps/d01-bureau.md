---
id: d01-bureau
status: done
depends_on: [c02-operation-roles]
touches:
  - src/los/services/credit_bureau.py
  - src/los/operations/credit_reports.py
  - data/reference/parameters/d01-bureau.csv
  - data/reference/credit_bureau_factors.csv
  - tests/services/test_credit_bureau.py
  - tests/api/test_credit_reports.py
  - docs/spec/issues/d01-bureau.md
  - data/reference/system_tables.d/d01-bureau.csv
  - tests/api/operation_roles.d/d01-bureau.csv
lane: none
gate: python3 scripts/dev.py test tests/services tests/api && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T21:19:10Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Add the simulated credit bureau and the operation that gets a credit report

## The finding (F-17, medium)

Read `plans/archive/role-pilot/reference/findings.md`, row F-17. No loan of the demonstration has a credit report or a score. A user types a credit report by hand. Thus the rules AR-17 and AR-18 never apply in a demonstration.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-3. It gives the name, the score range, the rule for the score and the limits. Follow it.
- Specification section 3.6 (`CREDIT_REPORT` and its scores), requirements 020, 171 and 172.
- `data/reference/attributes.csv`: the rows of `credit_report` and `credit_score`.
- `src/los/services/facts.py` (how a service records facts with a source) and `src/los/services/valuation.py` as an example of a service that makes a child row.
- `data/reference/parameters/base.csv` for the form of a parameter file, and `scripts/check_parameters.py`.

## Change

- Write the tests first.
- Add the parameters of the bureau in `data/reference/parameters/d01-bureau.csv`: `credit_bureau_name`, `credit_bureau_address`, `credit_bureau_phone`, `credit_bureau_score_name`, `credit_bureau_score_version`, `credit_bureau_score_min`, `credit_bureau_score_max`, with the values of D-3 and the source "invented for the demonstration".
- Add `data/reference/credit_bureau_factors.csv`: the key factors by score band, with a code and a text for each factor. Write eight factors or more in plain words (for example "The balances on revolving accounts are high in relation to the limits"). Each band of a score below 740 gives four factors. A band of 740 or more gives two.
- Write `src/los/services/credit_bureau.py`: a pure function gives the score and the factors from a tax ID, as D-3 says. A second function records one `credit_report` and one `credit_score` for a party, with the source `third_party`, the date of the clock, the permissible purpose, the range, the model name and version, and the factors. The flags `used_in_decision` and `used_in_pricing` are `Unknown` at this time.
- Add the operation `credit_reports.pull` (`POST /parties/{party_id}/credit-reports/pull`, roles `loan_officer` and `customer_service_rep`, body `permissible_purpose: Code`, `application_id: Id`). It refuses a party that is not an individual, a party with no tax ID, and a party that is not on the application. It records an event if an event type for it exists; do not add an event type.
- Add the operation `credit_reports.list` (`GET /parties/{party_id}/credit-reports`): the reports of a party, each with its scores and factors. The appraiser cannot call it.
- No call leaves the computer. The module uses no network.
- Write the issue file: the specification names no interface to a consumer reporting agency. Say what the simulator does and what a real interface must add (consent, the permissible purpose check, the address discrepancy notice, the alerts).

## Do not change

- The rules AR-17 and AR-18 (step `d03-report-use`). The screens (step `d02-credit-report-screens`). Files outside `touches`. The `gate` command.

## Done when

- A party with a tax ID that ends in `720` gets the score 720, two times the same.
- The gate passes.

## Record

2026-12-07. The gate passes.

- Command: the `gate` command of this file, after `python3 scripts/dev.py fmt`.
- Result: 394 tests of `tests/services` and `tests/api` pass. All the check scripts pass. `python3 scripts/dev.py check` passes with 2107 tests.
- The roles of `credit_reports.pull` are in `tests/api/operation_roles.d/d01-bureau.csv`. This closes the failed check of attempt 1 (see "Resume notes").
- The decisions that later steps need are under "Facts that later steps need" in "Resume notes".

## Resume notes

2026-12-07. The work of the step is complete and committed. The gate does not pass, because one file that must change is not in `touches`.

**Failed check.** `tests/api/test_operation_roles.py::test_the_roles_are_those_of_the_matrix`. The test holds a table of each `POST` operation and its roles. The new operation `credit_reports.pull` is not in the table. The record of step `c02-operation-roles` says that a new operation also goes into this table.

**Necessary decision (orchestrator).** Add `tests/api/test_operation_roles.py` to `touches` of this step. Among the later steps, only `h02-feedback` names this file in `touches`.

**What remains after that.** Add this entry to `POST_ROLES` in the test, then run the gate:

```python
    "credit_reports.pull": (LO, CSR),
```

If the driver starts the step again from the plan head, keep the commit of this branch, or do the work again.

**Results on 2026-12-07.**

- `python3 scripts/dev.py check`: lint passes; 2067 tests pass, 1 test fails (the test above).
- `check_catalog`, `check_parameters`, `check_issues`, `check_api_parity`, `trace.py coverage --strict`, `trace.py reqs --strict`, `check_context`: pass.

**Facts that later steps need.**

- `credit_reports.pull` records no event: no event type for a credit report exists.
- The fact `credit_score.key_factors` is a list of texts, because the notice prints each item as stored. `credit_reports.list` gives each factor as `{"code", "text"}`. The codes are in `data/reference/credit_bureau_factors.csv` (for `d04-scorecard`).
- The stored `cra_name` does not hold the word "(fictional)". A screen or a notice adds it (decision D-3). The notice code in `src/los/notices/` does not add it yet (for `d06-score-notices`).
- `used_in_decision` and `used_in_pricing` are `Unknown` after a pull. Thus a rule that reads them can be `indeterminate` until step `d03-report-use`.
- The step added no table and no column, so there is no file in `data/reference/system_tables.d/`.

### Orchestrator decision, 2026-12-07 (after attempt 1)

Do not add `tests/api/test_operation_roles.py` to this step. The test now also reads `tests/api/operation_roles.d/*.csv`, so that steps in parallel do not change one shared file (see the `README.md` there). This step has its own file in `touches`: create `tests/api/operation_roles.d/d01-bureau.csv` with the header `method,operation,roles` and this row: `POST,credit_reports.pull,loan_officer customer_service_rep`. Then run the gate. The rest of the work of attempt 1 stays.
