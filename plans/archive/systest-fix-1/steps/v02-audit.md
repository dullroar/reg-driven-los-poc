---
id: v02-audit
status: done
depends_on: [v01-system-retest]
touches:
  - plans/systest-fix-1/records/audit.md
lane: none
gate: test -s plans/systest-fix-1/records/audit.md && grep -q "^approved-on:.20" plans/systest-fix-1/records/audit.md
agent: operator
claimed_by: operator
claimed_at: "2026-12-07T17:07:14Z"
evidence: gate passed 2026-12-07 (operator step, driver-verified)
---
# Operator: read the cycle 2 record and the issue files, approve

## What the operator does

1. Read `test-cases/results/cycle-2-summary.md` and `cycle-2-run.md`.
2. Run `python3 test-cases/run.py` yourself once.
3. Read the issue files that the steps wrote (`docs/spec/issues/systest-*.md`). Decide each one later, or now; a decision that changes the specification needs a specification revision and `python3 scripts/spec_sync.py push`.
4. Write `plans/systest-fix-1/records/audit.md` with a line `approved-on: <date>` and any notes. Do not write a personal name.

## Done when

- The record exists and has the line `approved-on: `.

## Record

(none yet)

## Resume notes

(none)
