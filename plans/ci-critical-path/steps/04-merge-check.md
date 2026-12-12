---
id: 04-merge-check
status: pending
depends_on: [03-workflow]
touches:
  - scripts/prit-04-merge.sh
  - scripts/prit-lib.sh
  - tests/tools/test_prit_ci.py
  - plans/ci-critical-path/records/merge-check.md
lane: none
gate: bash -n scripts/prit-04-merge.sh && bash -n scripts/prit-lib.sh && python3 scripts/dev.py test tests/tools/test_prit_ci.py && test -s plans/ci-critical-path/records/merge-check.md
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Merge check

Require the current PR run to finish `test` and `context` with conclusion `success`. Bind them to the current PR head and the candidate GitHub actually tested. Preserve the expected-head SHA on the merge call. Treat an unavailable result, no checks, skipped check, neutral result, obsolete run, cancelled run or failed query as a blocked merge. Preserve checks from other applicable producers and reject a pending or failed current gate. Narrow check selection to the two trusted workflow identities and their declared producers, using the workflow run and job identities to distinguish retries and unrelated checks with the same name.

Use mocked `gh` results to test wrong heads, stale base or candidate, a missing `context`, an aggregate with a failed shard, reruns, the all-green case and API errors. Record the actual enforcement path and any operator decision on branch rules. Do not modify GitHub branch settings in this step.

## Record

Record the gate command, result and date in `evidence`.
