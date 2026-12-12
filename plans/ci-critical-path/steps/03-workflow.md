---
id: 03-workflow
status: pending
depends_on: [02-partition]
touches:
  - .github/workflows/test.yml
  - scripts/check_ci.py
  - tests/tools/test_check_docs.py
  - plans/ci-critical-path/records/workflow.md
lane: none
gate: python3 scripts/check_ci.py && python3 scripts/dev.py test tests/tools/test_check_docs.py && test -s plans/ci-critical-path/records/workflow.md
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Workflow

Keep the existing events. Collect once from the actual candidate checkout. Run lint and each existing non-pytest command on that checkout, including the two smoke commands in order on their own database. Run two and four pytest shards in parallel using isolated runner state, frozen dependencies and tested worker counts. Integrate any common prerequisite from the test performance plan before its dependent shards and count its tests in the full inventory. Preserve test outcomes, subtests and current skip rules. Do not cache verdicts or select by changed paths.

Keep the stable aggregate check name `test`. Run it after all dependencies reach a terminal state, including failures. It requires explicit dependency success and successful verification of every expected shard artifact for this run and checkout. Keep diagnosing other shards when one fails. Preserve read-only PR permissions and pinned actions. Update `check_ci.py` and its tests to require the same gate functions in the real runnable job graph and the aggregate checks. Prevent the old literal command check from becoming a comment or an unused step.

## Record

Record the gate command, result and date in `evidence`.
