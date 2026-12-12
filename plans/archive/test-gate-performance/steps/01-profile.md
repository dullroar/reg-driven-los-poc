---
id: 01-profile
status: done
depends_on: []
touches:
  - plans/archive/test-gate-performance/records/baseline.md
lane: none
gate: test -s plans/archive/test-gate-performance/records/baseline.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T15:50:00Z"
evidence: "test -s plans/test-gate-performance/records/baseline.md passed on 2026-12-12. Median 24:25.70 across three full runs. See records/baseline.md."
---

# Profile

Use the landed checkout. Time three `python3 scripts/dev.py check` runs on the same host with a fixed `LOS_TEST_PROCESSES`. Save the worker count, lock hash, commit, host class, cache state, test count, elapsed and CPU time. Record CI job steps and time if available. Count full-gate calls in the current driver and active plans. Include time spent in direct controls, in pytest, in environment setup and at merge. Set `WORK` to the plan work directory and keep raw outputs there.

Collect node IDs with `python3 scripts/dev.py test --collect-only -q`. Get setup, call and teardown times with `python3 scripts/dev.py test --durations=0 --durations-min=0.001` on representative modules. Run module measurements in independent processes with a bounded worker count. Profile the slowest setup-heavy and call-heavy modules serially with `python3 scripts/dev.py run -- python -m cProfile -o "$WORK/hot.prof" -m pytest <module>`. Compare cold and warm runs and use call counts and cumulative time to identify the repeated operation. Write the ranked causes, two reproducible commands and test IDs in `baseline.md`.

## Record

Record the gate command, result and date in `evidence`.
