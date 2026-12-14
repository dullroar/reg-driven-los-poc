---
id: 07o-repin-existing-binding
status: done
depends_on: [07l-review-wire-v11]
touches:
  - tests/test_rdd_setting_reader.py
lane: none
gate: test -n "$RDD_REVIEW_V11_BUNDLE" && python3 scripts/dev.py test tests/test_rdd_setting_reader.py tests/test_suite_import.py
requirements: [R3]
claimed_by: codex cli-default
claimed_at: "2026-12-14T13:26:36Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Replay the checked reader with an existing 1.1 binding

The disposable 1.1 install failed one setting-reader test at
`INSERT OR IGNORE` of an already recorded immutable release. Correct
the new test setup to reuse the authenticated row when present. Keep
the real immutability guard, version and matched-row assertions.
Exercise both the seeded older release and the already bound 1.1
runtime with the lead's trusted local artifact.
