---
id: a11-ybs-delegation
status: done
depends_on: [a10-purpose-analysis]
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
gate: python3 scripts/dev.py test tests/rules/test_ar14.py tests/controls tests/seed && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T03:13:25Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Classify YBS on evidence of eligibility, and give the seeded decision a delegation

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-9. `plans/archive/demo-correctness/reference/fca-duties-flood-territory-rights.md`, section E.
- Specification section 5 (AR-14) and section 10 (IC-1), as step `a02-spec-followups` wrote them.
- `docs/spec/issues/e01-seed-consumer-ar14-consumer-loan.md` and `docs/spec/issues/e07-controls-seed-decision-has-no-delegation.md`.

## Change

- Write the tests first.
- Follow the AR-14 eligibility tests in the specification. The documented non-farm consumer case has no YBS class. Consumer purpose alone does not exclude a loan to an eligible farmer. Missing decisive facts stay unresolved. Update the affected `expected.csv` files from the specified results, not from the observed output.
- Let the seed loader load the event EV-10. Give the decision `s07-dec-1` a decider and a delegation that is valid for it.
- The control query of IC-1 returns no row on the seed data and on the demonstration data.
- Update the two issue files.

## Done when

- The IC-1 control test has no exception for a seeded decision.
- The YBS report does not count the documented non-farm consumer case. It does not discard a separately eligible loan just because its purpose is consumer. An unresolved case is not counted as a verified YBS result.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- The test-first rule, delegated decision and booking/report slices exposed the purpose shortcut, the missing seeded authority evidence and false counting from stale flags. The actual HTTP booking flow now exercises both consumer-purpose borrowers and reads back the booked snapshot and the report.
- Verify authoritative exposure separately from approved credit. The synthetic April denial uses the recorded $400,000 request and no approved requests. Its exact date and scope are preserved. It does not end March deadlines merely because it is already stored in the seed.
- The demo `ybs_reporting_basis` identifies the supported lending title, loan and record type, treatment and filing-year evidence, not a certified annual filing catalog. Unknown combinations remain unresolved. AR-14 still uses the planned transaction date or the evaluation date, and the snapshot freezes the result. Actual origination-date redesign is outside this step.

## Resume notes

- Follow the scope that a02 writes after its [primary source check](../records/a02-source-audit.md). A consumer-purpose flag alone does not establish YBS reporting eligibility. Preserve the non-farm consumer demo result and test the distinction.
