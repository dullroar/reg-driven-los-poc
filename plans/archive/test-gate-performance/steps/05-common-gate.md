---
id: 05-common-gate
status: done
depends_on: [04-map-assertions]
touches:
  - scripts/dev.py
  - tests/common/**
  - tests/test_catalog.py
  - tests/test_params.py
  - tests/test_spec.py
  - tests/test_smoke.py
  - tests/api/test_openapi.py
  - tests/api/test_catalog.py
  - tests/tools/test_dev.py
  - plans/archive/test-gate-performance/records/assertion-map.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T18:12:00Z"
evidence: Exact gate exited 0 on 2026-12-12. Catalog 26 passed, remainder 4,935 passed and 23 subtests; strict coverage 218 done, requirements 213 done and 27 deferred. See records/assertion-map.md for collection, timings, and failure.
---

# Common gate

Use the map from step 04. Move only equivalent assertions and all their trace markers to a small, explicit common test group. Link each dependent suite to its common tests in the map. Have `scripts/dev.py check` run that group first, stop on failure or empty collection, then run each remaining test once. Keep the direct `dev.py test` path usable for targeted runs. The CI workflow already calls the full entry point. Preserve the serial override and the standard parallel configuration for the remaining tests.

Add a runner test that proves ordering, failure propagation and one execution per group. If a dependent gate would lose coverage when run alone, keep its assertions until that gate calls the common prerequisite on its own inputs. Keep protected checks intact. Use only files in the front matter and map. A file outside both sets needs a plan change first.

Compare the disjoint union of the common and remaining test IDs with ordinary full collection. A new test outside the common group must still run by default. Measure the cost of a second pytest startup. Keep the early group only if it eliminates enough repeated work to pay for that cost or gives a faster failure signal without slowing the full gate overall.

## Record

Record the gate command, result and date in `evidence`.
