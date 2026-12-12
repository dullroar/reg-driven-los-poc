---
id: c06-mla-terms
status: done
depends_on: [c05-mla-coverage]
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
gate: python3 scripts/dev.py test tests/calc tests/workflow tests/notices tests/api -k 'mapr or mla' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T22:29:32Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Compute the MAPR, block prohibited terms and give the Military Lending Act disclosures

## Read first

- `plans/archive/demo-correctness/reference/military-lending-act.md`: the sections on the MAPR, the disclosures and the limitations, and the test cases.
- Specification sections 7.3 and 8 and the MAPR text, as step `c04-spec-mla` wrote them.
- `plans/archive/demo-correctness/records/new-ids.md`. `src/los/calc/apr.py`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Compute the MAPR from the charges that the specification lists. Use `Decimal`. Reuse the APR function. Test the example of the note where a fee moves the MAPR above 36 percent.
- G-03 and G-05 block a covered loan with a MAPR above the limit, and each term that the specification prohibits. Each blocker names the term and the citation.
- Add the notice and its template, and the operation that records the oral disclosure. The deadline row reads both.
- The pricing screen shows the MAPR next to the APR for a covered loan.

## Done when

- A covered loan with a MAPR of 36.01 percent cannot be approved. At 36.00 percent it can.
- A covered loan with a prepayment penalty cannot close.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
