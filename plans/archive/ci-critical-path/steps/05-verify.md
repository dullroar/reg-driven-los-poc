---
id: 05-verify
status: done
depends_on: [04-merge-check]
touches:
  - plans/archive/ci-critical-path/records/verification.md
lane: none
gate: python3 scripts/check_ci.py && python3 scripts/dev.py check && python3 scripts/check_context.py && test -s plans/archive/ci-critical-path/records/verification.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T22:08:00Z"
evidence: "python3 scripts/check_ci.py && python3 scripts/dev.py check && python3 scripts/check_context.py && test -s plans/ci-critical-path/records/verification.md passed on 2026-12-12. The three four-shard pairs missed both thresholds. The retained workflow, the exact-head merge guard and all four experimental failure probes were verified on GitHub. See records/verification.md."
---

# Verify

Use an authorized scratch PR for hosted evidence. Run the monolithic and sharded configurations on the same product and test tree, with only the CI routing difference. Compare two and four runners. Record three paired runs of the selected setup and apply the speed thresholds in the goal. Record differences in skipped, xfailed and executed checks and timing variability across jobs. Confirm the default-branch push and manual-dispatch event wiring without a production release.

Within the same scratch comparison, measure the full suite on one hosted
runner with representative worker counts. Record the actual workers and CPUs
for each run. The existing hosted runs in the baseline record supply the
landed pipeline times. Keep the module timings and job times from the scratch
comparison with the other run evidence.

In the scratch workflow, show that a shard failure, missing artifact, cancelled shard and lint/control failure each prevent successful aggregation. Show that the aggregate and `context` remain visible and that the merge check rejects each bad result. Confirm the tag workflow is unchanged. Keep the original workflow if the measured improvement is too small. Record the tested commits, job URLs and evidence for the adoption decision.

## Record

Record the gate command, result and date in `evidence`.

## Outcome

The [verification record](../records/verification.md) contains all three
pairs, the two-shard pilot, worker calibration and four fault probes. Commit
`1adff05` restores the landed workflow and keeps the merge guard. The full
local step gate and the hosted checks passed on the retained code.
