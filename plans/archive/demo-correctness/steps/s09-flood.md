---
id: s09-flood
status: done
depends_on: [a03-denied-rows]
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
gate: python3 scripts/dev.py test tests/rules/test_ar16.py tests/workflow tests/acceptance tests/api -k flood && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T21:47:37Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Apply the flood-insurance minimum once across the loan

## Read first

- `plans/archive/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("One farm loan with several buildings").
- `plans/archive/demo-correctness/reference/fca-duties-flood-territory-rights.md`, section A (duties 2 to 5, and the detail in A.2 to A.5) and section B (the questions on the amount of coverage).
- Specification section 5, AR-16, and section 3.12.

## Change

Use the agency's Amount 6 example. Count each covered building once, including across collateral links. Apply each applicable NFIP and insurable-value limit, then the outstanding loan balance once to the combined amount. Retain evidence of coverage on every required building. A stricter institutional limit is a separate policy. For an unsupported allocation, show that review is needed. Keep the working single-building path.

## Added by the owner decisions of 2026-12-09

- Step `a04-flood-escrow` builds the escrow of flood insurance premiums next. Give each structure its own unit count and flood determination here, so that the escrow step can read them.

## Done when

The FCA example with three buildings worth $100,000 each and a $150,000 balance requires $150,000 in total whether represented by one link or several. A policy that omits a required building still fails. An exempt structure or a missing insurable value does not silently satisfy G-05/G-06.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
