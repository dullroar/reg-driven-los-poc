---
id: 22-integrate
status: pending
depends_on: [21-auditor]
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/issues/**
  - docs/spec/deferred.csv
  - docs/spec/gist-sync.json
  - test-cases/cases/**
  - test-cases/data/**
  - plans/compliance-audit-transfer/records/verification.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/check_api_parity.py --docs && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/check_context.py && python3 scripts/spec_sync.py check && test -s plans/compliance-audit-transfer/records/verification.md
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Integrate

Update the LOS specification from the verified dispositions and issue records. Keep supported historic cases, report lineage and policy labels. Add system coverage for a synthetic loan whose regime projections share several facts and for a file with missing or conflicting facts. Run the full suite and strict trace checks on the joined tree. Use the operator workflow to synchronize the public gist if the specification changes. Record the precise remaining issues and any operator evidence in `records/verification.md`.

## Record

Record the gate command, result and date in `evidence`.
