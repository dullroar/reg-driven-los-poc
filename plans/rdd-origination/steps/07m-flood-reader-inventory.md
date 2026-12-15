---
id: 07m-flood-reader-inventory
status: done
depends_on: [07i-flood-order]
touches:
  - scripts/check_rdd_coverage.py
  - src/los/rdd_reader_deltas.json
  - tests/test_rdd_reader_deltas.py
lane: none
gate: python3 scripts/check_rdd_coverage.py --inventory && python3 scripts/dev.py test tests/test_rdd_reader_deltas.py tests/test_suite_projection.py
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T13:10:08Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Record the exact flood-duty reader changes under review

The inventory gate rejects one group introduced by 07i. Verify the
actual changed reader and the focused flood HTTP evidence. Record
its exact tuple counts, digest and reason for review. Update the
receipt checksum and assert that strict mode still holds this group.
Keep every original hold and mutation check. Reject further changes
and forged or missing receipts. The controls step owns conversion.
