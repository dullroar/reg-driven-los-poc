---
id: 03a-repin-foundation
status: done
depends_on: [03-project]
touches:
  - suite.lock.json
  - suite_data/**
  - docs/rdd-mapping.csv
lane: none
gate: python3 scripts/import_rdd.py --check && python3 scripts/project_rdd.py --check && python3 scripts/check_rdd_coverage.py --inventory && python3 -c 'import hashlib,json,os,pathlib; raw=pathlib.Path("suite.lock.json").read_bytes(); raise SystemExit(not (hashlib.sha256(raw).hexdigest() == os.environ["RDD_BUNDLE_LOCK_SHA256"] and json.loads(raw)["foundation_revision"] == os.environ["RDD_BUNDLE_REVISION"]))'
requirements: [R1]
agent: operator
claimed_by: operator
claimed_at: "2026-12-14T13:12:30Z"
evidence: gate passed 2026-12-14 (operator step, driver-verified)
---

# Bind the plan to the verified settings and source release

Use the independently recorded exact Foundation revision and lock
digest. Install with the local importer. Verify projections and native
compatibility on an isolated clean checkout. Review both consumers'
installed hashes before advancing either plan. Record the new and
earlier release identity, and retain both exports for historical
replay. The earlier pin records the original import evidence.
Regenerate the checked mapping for newly admitted keys. Keep the
additional entries held until their native readers are verified.

Reopen only the steps that can verify new evidence with this release.
Preserve existing scoped holds and original acceptance criteria.

## Release record

The settings and source release revision is
`dc0675796adb51eb6553490a52d80003c4fe3c6a`. The independently recorded lock
SHA-256 is `355b76bd1a310f85340373871b19cd000426842ed8c856dd5ca1dc2c7de24b42`.
The previous release revision is `63897715b1d2864ea30fb3202e0ec5133555334a`.
