---
id: a08-joint-intent
status: done
depends_on: [a07-hpml-status]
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
gate: python3 scripts/dev.py test tests/workflow tests/api -k joint && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T01:41:26Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Check the evidence of joint intent at the credit decision

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-3 and its working reading. `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, section 4.
- Specification section 7.3, G-03 and G-05; requirement 055.
- `docs/spec/issues/systest-o2-joint-intent-timing.md`; system test case HP-01.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- G-03 blocks a credit decision for two applicants or more when no evidence of joint intent is on file.
- Evidence with a date after the application date does not meet the condition. The blocker says so in plain words. The existing override control is the only way past.
- G-05 keeps its check.
- Give the seed and demonstration data the evidence that they need. Change case HP-01. Update the issue file.

## Done when

- A decision for two applicants with no evidence is refused with 409 and a blocker that names the fact.
- A decision for one applicant is not affected.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- The test-only baseline produced seven intended failures. An actual HTTP offer to two applicants without joint evidence returned 200. Denial and notice remained available. At closing, any nonempty joint-intent record had passed, including an unrelated applicant or a note signature.
- The factual test uses the application-day evidence and the current applicant roles. Collection after that date does not turn genuine original evidence into a late statement. The demo records a calendar date in the institution's time zone, not minute-by-minute signature timing.
- The existing two-person override handles only a supported late-evidence finding. G-03 checks the latest evidence, date and applicant roster before honoring it. G-05 checks the actual evidence independently. See [official comment 7(d)(1)-3](https://www.consumerfinance.gov/rules-policy/regulations/1002/7/#7-d-1-Interp-3).
- The first full gate found service fixtures that omitted the roles and joint proof of their two primary applicants and an unmapped citation to § 1002.7(d)(1). The retry supplies the missing fixture facts and maps the citation to the verified CFPB paragraph. The protected assertions still check the same controls.

## Resume notes

(none)
