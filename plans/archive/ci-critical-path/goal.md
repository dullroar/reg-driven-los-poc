# Reduce time from a PR update to a complete CI result

## Ralph loop prompt

> Read `AGENTS.md`, this goal and `plans/archive/ci-critical-path/plan.md`.
> Use the assigned step worktree and stay within `touches`. Record the gate
> command, date and result in `evidence`. Keep raw run outputs outside Git.
> Preserve each command, check and release safeguard that the plan names.

## Done when

- The union of shard node IDs equals ordinary full collection on the same checkout. Each node runs once, including new modules, parameter cases and any common tests. Compare skip and xfail reasons, setup semantics and representative fixture behavior. Preserve the existing serial local full gate and the normal focused test entry point.
- The PR and `main` push still run the full gate, including lint, catalog and parameter checks, rule reads, issue and gist checks, both strict trace checks, parity, documentation, job-aid checks and demo smoke. The independent `context` workflow and the image smoke-before-publish sequence remain in force. Manual dispatch still runs the full test workflow.
- The `test` result requires a passing lint/control job, each successful shard and the exact inventory check on the same commit. The merge path requires `test` and `context` success for the candidate PR. A failed, missing, skipped, cancelled or stale result cannot satisfy the gate.
- In three paired hosted comparisons, the proposed workflow reduces median time from trigger to successful aggregate check by at least half and at least five minutes. Compare identical code, tests and lock on the same runner class. Record queue time, slowest shard, aggregate wall time and total runner minutes. If no tested setup reaches both thresholds, record the results and keep the current full workflow.
