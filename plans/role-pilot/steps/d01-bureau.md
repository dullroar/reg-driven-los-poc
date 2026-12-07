---
id: d01-bureau
status: pending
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
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Add the simulated credit bureau and the operation that gets a credit report

## The finding (F-17, medium)

Read `plans/role-pilot/reference/findings.md`, row F-17. No loan of the demonstration has a credit report or a score. A user types a credit report by hand. Thus the rules AR-17 and AR-18 never apply in a demonstration.

## Read first

- `plans/role-pilot/reference/decisions.md`, D-3. It gives the name, the score range, the rule for the score and the limits. Follow it.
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

(none yet)

## Resume notes

(none)
