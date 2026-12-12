---
id: 01-baseline
status: pending
depends_on: []
touches:
  - plans/ci-critical-path/records/baseline.md
lane: none
gate: test -s plans/ci-critical-path/records/baseline.md && python3 scripts/check_ci.py
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Baseline

Read the last completed PR and main Actions test jobs and record times for queue, dependency setup, lint, pytest and the remaining checks. Record the tested tree, lock hash, runner class, available CPUs, worker count, test inventory and existing skip or xfail outcomes. Stop using serial history for speed claims once the new same-code xdist baseline is available. Measure the complete workflow, not just pytest. Keep raw timing and collection data under the plan work directory.

Measure one hosted runner with representative worker counts for the landed suite. Measure each test module and identify uneven or resource-heavy modules, including API and web database fixtures. Use the same inputs for the eventual two- and four-shard comparisons. Record effective merge rules and the `test` and `context` check producers.

## Record

Record the gate command, result and date in `evidence`.
