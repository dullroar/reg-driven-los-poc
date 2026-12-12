---
id: 02-partition
status: done
depends_on: [01-baseline]
touches:
  - scripts/ci_test_shards.py
  - scripts/AGENTS.md
  - tests/tools/test_ci_test_shards.py
  - plans/archive/ci-critical-path/records/partition.md
lane: none
gate: python3 scripts/dev.py test tests/tools/test_ci_test_shards.py && test -s plans/archive/ci-critical-path/records/partition.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T21:52:00Z"
evidence: "python3 scripts/dev.py test tests/tools/test_ci_test_shards.py && test -s plans/ci-critical-path/records/partition.md passed on 2026-12-12. Five tests passed. Both prepared layouts matched 4,966 unique IDs from ordinary collection. See records/partition.md."
---

# Partition

Build a standard-library partition command that reads the actual collection from the existing pytest configuration. Use historical module timings to balance groups, with a deterministic tie-break and a documented weight for a new module. Assign every collected test to exactly one group by default. Keep tests with shared module setup together where runtime evidence permits. Pass filenames or exact node IDs as structured arguments. Timing data can affect order or weight only.

Make the verification command compare the full inventory against the disjoint union of the shard inventories on the same checkout. Include shard index, checkout SHA and run identity in the evidence. Fail on duplicates, missing or empty shards, unexpected nodes, mismatched checkout or failed collection. Test additions, deletions, parameters, a missing module and deterministic fallback. Record totals and likely stragglers.

## Record

Record the gate command, result and date in `evidence`.
