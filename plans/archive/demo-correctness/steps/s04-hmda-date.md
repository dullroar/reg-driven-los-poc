---
id: s04-hmda-date
status: done
depends_on: [s03-hmda]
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
gate: python3 scripts/dev.py test tests/deadlines/test_notice_clocks.py -k dl32 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T19:30:12Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Correct the annual HMDA submission clock

## Read first

- `plans/archive/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("HMDA submission weekend").
- `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, section 2.
- Specification section 7.2, DL-31 and DL-32.

## Change

Apply § 1003.5(a)(1)(iii) to the last day for annual submission. When March 1 falls on a weekend, submission on the following Monday is timely. Leave the quarterly recording clock DL-31 alone.

## Done when

For reporting years 2024, 2025 and 2026, the last timely days are March 3, 2025, March 2, 2026 and March 1, 2027. A timely Monday never generates a missed-legal-deadline mark.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
