---
id: 07e-reader-deltas
status: pending
depends_on: [07b-year-end]
touches:
  - scripts/check_rdd_coverage.py
  - data/reference/rdd-reader-deltas.json
  - tests/test_rdd_reader_deltas.py
lane: none
gate: python3 scripts/dev.py test tests/test_suite_projection.py tests/test_rdd_reader_deltas.py && python3 scripts/check_rdd_coverage.py --inventory
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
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

None yet.
