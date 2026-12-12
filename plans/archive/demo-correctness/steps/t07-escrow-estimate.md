---
id: t07-escrow-estimate
status: done
depends_on: [t06-loan-calculations]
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
gate: python3 scripts/dev.py test tests/calc tests/deadlines tests/api -k escrow && python3 scripts/trace.py require 132 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T22:10:39Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Estimate the escrow account and apply the escrow limits

## Read first

- `plans/archive/demo-correctness/reference/apr-finance-charge-escrow.md`: the section on the escrow estimate. `plans/archive/demo-correctness/reference/respa-regulation-x.md`: section 2.5 (escrow accounts).
- The escrow text of the specification from steps `c01-spec-respa` and `t01-spec-trid`. DL-17.
- The record of step `c03-respa-duties`: the RESPA escrow IDs that wait for this step.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Record the estimated property taxes, insurance premiums and assessments of the property, with their source and their due months.
- Compute the monthly escrow payment, the initial deposit and the cushion. The cushion never exceeds the limit of the regulation.
- Build the initial escrow account statement as a notice, and its deadline.
- DL-17 is met only when an escrow account with an estimate exists before consummation.
- Remove from `docs/spec/deferred.csv` the row 132 and each row that step `c07-checkpoint` added for this step.

## Done when

- A test with annual taxes of 2,400 USD and insurance of 1,200 USD gives the monthly payment, the deposit and a cushion inside the limit.
- An HPML with no escrow estimate cannot close, unless the exemption of OI-02 applies.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `4e619c8` and merged it at `0dc7e96`. The gate passed 37 focused escrow tests, trace 132, 4,736 tests and 23 subtests in the full suite, all 56 HTTP system cases (2,611 API calls), and the static checks. Independent host checks passed 137 role, closing and deadline tests and prepare-only demo setup.
- The first full run found a missing official source mapping for § 1024.17(g). The verified section was added and all 17 unchanged citation tests passed before the retry. No escrow logic or gate changed for the retry.
- The two verified escrow estimates include the Appendix E $130 monthly payment and $1,040 initial deposit, and the $2,400 tax plus $1,200 insurance case at $300 monthly. DL-17 uses actual request-specific establishment before consummation. The old test setups use sourced account evidence and keep their assertions. The OI-02 integration retains the no-escrow exemption.
- N-19 stores the exact statement and links it to separate delivery evidence. DL-40 reads actual settlement or the later optional establishment as appropriate. The [escrow issue](../../../../docs/spec/issues/t07-escrow-payment-evidence.md) records unresolved cents allocation and payment-basis evidence.

## Resume notes

- DL-17 is pre-consummation account establishment supported by an estimate. DL-40 governs when an initial statement is sent. Do not let a notice, a draft estimate or a note-only event meet DL-17. Use actual settlement for an account required as a loan condition, and establishment for an account first opened after settlement that was not a condition. Keep the two clocks separate. See the [escrow source check](../records/t-source-audit.md).
