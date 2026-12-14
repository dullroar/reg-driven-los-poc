---
id: 07l-review-wire-v11
status: done
depends_on: [03a-repin-foundation, 07h-review-response]
touches:
  - src/los/suite_data.py
  - src/los/review/contract.py
  - tests/test_suite_import.py
  - tests/test_rdd_setting_reader.py
  - tests/review/test_contract.py
lane: none
gate: test -n "$RDD_REVIEW_V11_BUNDLE" && python3 scripts/dev.py test tests/test_suite_import.py tests/test_rdd_setting_reader.py tests/review/test_contract.py
requirements: [R3]
claimed_by: codex cli-default
claimed_at: "2026-12-14T13:21:44Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Verify both review contract versions against the installed release

Admit the explicitly reviewed Foundation 1.1 release through the
native importer and database-bound setting reader. Keep the 1.0
historical path and all existing release integrity checks. Use the
verified version to select reviewed exact wire schema hashes.

Validate a YBS-only typed supplement through the actual request and
response verification path. Check shapes, exact amounts and bounds,
subject, source and dates, unique namespaced field provenance,
chronology, request digest and both role projections. Exclude age,
birth dates, protected values and raw source records. Preserve every
existing response and comparison restriction.

In the exact gate use the lead's trusted local 1.1 artifact and its
revision and lock digest. Exercise real 1.1 and historical 1.0
vectors, altered schemas, mismatched versions and missing proof.
Leave the normal request producer and real local reviewer exchange
with their existing steps.
