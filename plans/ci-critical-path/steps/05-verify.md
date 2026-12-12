---
id: 05-verify
status: pending
depends_on: [04-merge-check]
touches:
  - plans/ci-critical-path/records/verification.md
lane: none
gate: python3 scripts/check_ci.py && python3 scripts/dev.py check && python3 scripts/check_context.py && test -s plans/ci-critical-path/records/verification.md
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Verify

Use an authorized scratch PR for hosted evidence. Run the monolithic and sharded configurations on the same product and test tree, with only the CI routing difference. Compare two and four runners. Record three paired runs of the selected setup and apply the speed thresholds in the goal. Record differences in skipped, xfailed and executed checks and timing variability across jobs. Confirm the default-branch push and manual-dispatch event wiring without a production release.

In the scratch workflow, show that a shard failure, missing artifact, cancelled shard and lint/control failure each prevent successful aggregation. Show that the aggregate and `context` remain visible and that the merge check rejects each bad result. Confirm the tag workflow is unchanged. Keep the original workflow if the measured improvement is too small. Record the tested commits, job URLs and evidence for the adoption decision.

## Record

Record the gate command, result and date in `evidence`.
