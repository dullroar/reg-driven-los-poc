---
id: 01-baseline
status: done
depends_on: []
touches:
  - plans/archive/ci-critical-path/records/baseline.md
lane: none
gate: test -s plans/archive/ci-critical-path/records/baseline.md && python3 scripts/check_ci.py
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T21:37:00Z"
evidence: "test -s plans/ci-critical-path/records/baseline.md && python3 scripts/check_ci.py passed on 2026-12-12. Existing same-tree hosted PR and main jobs passed. Local collection found 4,961 unique IDs in 435 modules. See records/baseline.md."
---

# Baseline

Read the last completed PR and main Actions test jobs and record times for queue, dependency setup, lint, pytest and the remaining checks. Record the tested tree, lock hash, runner class, available CPUs, worker count, test inventory and existing skip or xfail outcomes. Stop using serial history for speed claims once the new same-code xdist baseline is available. Measure the complete workflow, not just pytest. Keep raw timing and collection data under the plan work directory.

Measure each test module and identify uneven or resource-heavy modules, including API and web database fixtures. Use the same inputs for the two- and four-shard comparisons. Record effective merge rules and the `test` and `context` check producers. Reuse the completed hosted jobs for pipeline timing and measure representative hosted worker counts in step 05.

## Record

Record the gate command, result and date in `evidence`.

## Measurement order

The [baseline record](../records/baseline.md) identifies both hosted jobs and the
landed collection. Use the local duration run to estimate the initial shard
weights. Step 05 measures the effects of hosted worker counts under the same
conditions as the adoption comparison.
