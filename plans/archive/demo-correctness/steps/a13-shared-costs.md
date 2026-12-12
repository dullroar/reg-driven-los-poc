---
id: a13-shared-costs
status: done
depends_on: [a12-completion-events]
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
gate: python3 scripts/dev.py test tests/rules/test_ar09.py tests/calc tests/services -k 'closing_group or shared' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T04:21:34Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Share the costs of loans that close together for the effective interest rate

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-10. `plans/archive/demo-correctness/reference/fca-credit-structure.md`, the section on 12 CFR 617.7125.
- Specification section 5, AR-09, and the answer to OI-06, as step `a02-spec-followups` wrote them.
- `docs/spec/issues/f01-review-rules-consumer-eir-shared-costs.md`; `src/los/calc/eir.py`; `src/los/services/pricing.py`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Record a closing group: the credit requests that close together, each shared cost and the share of each loan. The default share is pro rata by principal. The shares must sum to the cost.
- The effective interest rate of each loan reads its share. A charge of one loan stays with that loan.
- Requests on one application that do not close together share nothing.
- Describe each new table and column in `data/reference/system_tables.d/a13-shared-costs.csv`. Add the roles of each new operation in `tests/api/operation_roles.d/a13-shared-costs.csv`.
- Update the issue file.

## Done when

- A test with two loans that close together and one that does not gives three effective interest rates that a hand calculation in the test confirms.
- Shares that do not sum to the cost are refused.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
