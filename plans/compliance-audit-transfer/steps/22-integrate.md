---
id: 22-integrate
status: done
depends_on: [21-auditor]
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/issues/**
  - docs/spec/deferred.csv
  - docs/spec/gist-sync.json
  # The system runner and case modules live directly under test-cases.
  - test-cases/run.py
  - test-cases/cycle10_audit_transfer.py
  - test-cases/README.md
  - test-cases/results/cycle-10-summary.md
  # Reconcile public counts, reporting behavior, trace links and durable project memory.
  - README.md
  - docs/README.md
  - docs/what-this-proves.md
  - docs/regulatory-reporting.md
  - docs/spec/CHANGELOG.md
  - docs/traceability.md
  # Keep the reader walkthrough excerpts and explanations aligned with the changed source.
  - docs/walkthrough/02-one-rule-ar03.md
  - docs/walkthrough/04-a-gate-g05.md
  - docs/walkthrough/05-a-notice-n01.md
  - memory/audit-transfer-proof.md
  - memory/AGENTS.md
  - plans/compliance-audit-transfer/records/verification.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/check_api_parity.py --docs && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/check_context.py && python3 scripts/spec_sync.py check && test -s plans/compliance-audit-transfer/records/verification.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T02:50:13Z"
evidence: "python3 scripts/dev.py check && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/check_api_parity.py --docs && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/check_context.py && python3 scripts/spec_sync.py check && test -s plans/compliance-audit-transfer/records/verification.md passed On 2026-12-12 America/Denver the unchanged postpublication gate exited 0. Lint and format, 26 catalog tests, 5,207 other tests and 23 subtests passed. Strict traces cleared 218 IDs and accounted for 240 requirements. All 214 operations had API test coverage and all 151 issue files passed. All 70 synthetic HTTP cases passed across 3,483 API calls. Context, gist digest and record checks passed. Operator-authorized gist version c9c16411b627 was verified online against the frozen digest. See records/verification.md."
---

# Integrate

Update the LOS specification from the verified dispositions and issue records. Keep supported historic cases, report lineage and policy labels. Add system coverage for a synthetic loan whose regime projections share several facts and for a file with missing or conflicting facts. Run the full suite and strict trace checks on the joined tree. Use the operator workflow to synchronize the public gist if the specification changes. Record the precise remaining issues and any operator evidence in `records/verification.md`. Reconcile the README, reporting guide, proof counts, trace matrix and project memory with the verified tree. Distinguish sibling audit inputs from the live LOS regime catalog.

## Record

Record the gate command, result and date in `evidence`.
