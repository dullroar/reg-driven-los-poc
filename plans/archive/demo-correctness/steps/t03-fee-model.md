---
id: t03-fee-model
status: done
depends_on: [t02-spec-atr]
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
gate: python3 scripts/dev.py test tests/workflow tests/services tests/api -k 'fee_section or tolerance_class or provider_list' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T18:49:29Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Give each fee its section and its tolerance class

## Read first

- `plans/archive/demo-correctness/reference/trid-loan-estimate.md`: the sections on the closing cost details and on the tolerances.
- Specification section 3.7, as step `t01-spec-trid` wrote it.
- `src/los/workflow/fees.py`; `src/los/operations/fees.py`; the attribute `fee.tolerance_bucket`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Add the facts of a fee that the specification names. The fee form asks for them.
- Derive the tolerance class of a fee from its facts. A user does not type it. Keep the old value of seeded fees only where the derived class equals it; correct the seed where it does not.
- Record the written list of providers and the date the consumer gets it. DL-03 reads it.
- Give the demonstration loans fees in several sections and in each tolerance class.

## Done when

- A test for each tolerance class gives the class from the facts, with the paragraph in the test name or its docstring.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `7079fab` and merged it at `da67531`. The gate passed 20 focused tests, 4,589 tests and 23 subtests in the full suite, all 56 HTTP system cases (2,604 API calls), and all static checks.
- Derive the disclosure section and tolerance class from documented fee facts. The provider list records a request, service, provider contact, consumer choice, and delivery or mailing. Receipt is separate. DL-03 reads that evidence and checks the lead time against consummation. The seeded demo shows each tolerance class.
- The first full run found four demo recipes using an obsolete note-only provider-list call. The retry changed those inputs to typed fictional evidence and kept the assertions unchanged. Calculating the tolerance excess, validating revisions, and determining the refund are still T04 work.

## Resume notes

(none)
