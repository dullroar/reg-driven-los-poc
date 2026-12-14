---
id: 07e-reader-deltas
status: done
depends_on: [07b-year-end]
touches:
  - scripts/check_rdd_coverage.py
  - src/los/rdd_reader_deltas.json
  - tests/test_rdd_reader_deltas.py
lane: none
gate: python3 scripts/dev.py test tests/test_suite_projection.py tests/test_rdd_reader_deltas.py && python3 scripts/check_rdd_coverage.py --inventory
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T02:34:37Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Preserve explicit review holds for identified local reader changes

The 07d tests found that previous verified steps added new rule
sites after the frozen Foundation inventory. The inventory refuses
them before it can report what remains to be converted. Keep the
released site IDs and dispositions and the protected assertion.

Record the exact extra AST sites and multiplicities for the
verified current source, with a concise reason, affected path,
responsible step, and hold for each documented group. Use a
deterministic digest of the complete sorted tuple and occurrence
counts for each group, or comparably precise individual records.
Record why the new local code is under review and which focused
gate proves its existing behavior. No receipt is authority to treat
a site as converted. Use the local receipt in addition to the
released evidence. Refuse uncovered additions, forged paths,
duplicate or stale coverage, and changed occurrences until reviewed.
Do not generate fresh receipts during an ordinary scanner run.

The inventory and its protected smoke test must distinguish known
held changes from genuinely unclassified sites. Strict verification
must continue to fail for any held current change, as well as held
released readers. Prove a new addition and a modified or stale
receipt are refused and the unchanged strict assertion remains
effective. Step 10 owns later reviewed disposition and migration.

## Resume notes

The pinned local receipt groups 387 added AST tuples and 644 occurrences by source path. Each group records a digest of its exact sorted kind, hash and count multiset, its source steps, a focused test and a review hold. The scanner checks this receipt against the sealed candidate inventory and the current AST. It does not update the receipt during validation or mark any site converted. Missing, stale, changed, forged or duplicate groups fail the scan. Strict mode still fails while a local group is held, even when no other mapping is pending.

The receipt lives at `src/los/rdd_reader_deltas.json`, which the existing fixture copies. No reference-tree exception or Foundation data change is needed. The final local exact gate passed 16 tests and reported 614 mapping rows, 415 unconverted and five local groups held. A separate strict check failed as intended for those holds. The lead must run the unchanged gate on the host before promotion. Step 10 owns the remaining review and disposition.
