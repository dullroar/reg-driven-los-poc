---
id: 03b-repin-review-wire
status: done
depends_on: [07o-repin-existing-binding]
touches:
  - suite.lock.json
  - suite_data/**
lane: none
gate: python3 scripts/import_rdd.py --check && python3 scripts/project_rdd.py --check && python3 scripts/check_rdd_coverage.py --inventory && python3 -c 'import hashlib,json,os,pathlib; raw=pathlib.Path("suite.lock.json").read_bytes(); lock=json.loads(raw); raise SystemExit(not (hashlib.sha256(raw).hexdigest() == os.environ["RDD_BUNDLE_LOCK_SHA256"] and lock["foundation_revision"] == os.environ["RDD_BUNDLE_REVISION"] and lock["contract_version"] == "1.1"))'
requirements: [R1, R3]
agent: operator
claimed_by: operator
claimed_at: "2026-12-14T13:31:01Z"
evidence: gate passed 2026-12-14 (operator step, driver-verified)
---

# Bind the plan to the verified 1.1 review release

Use the independent record with the exact Foundation revision and
lock digest. Verify both consumers against the same bytes before
promoting the local pins. Replay the older contract through the
version-aware validators. Retain the prior local export and report
the confirmed new release identity. The joint proof and native
evidence gates remain separate.

## Release record

Foundation revision `d877301c286daf5028464b452a5c6291d9714274` uses
lock SHA-256 `50a49400029b69942886594594f31d0b2e93901fc59d180b25b4fe70168e52f0`.
It follows settings and source release `dc0675796adb51eb6553490a52d80003c4fe3c6a`.
