---
id: 02-root-cause
status: pending
depends_on: [01-profile]
touches:
  - src/los/catalog.py
  - src/los/db/loader.py
  - src/los/db/schema.py
  - src/los/params.py
  - src/los/runtime.py
  - tests/test_catalog.py
  - tests/test_params.py
  - tests/test_runtime.py
  - tests/db/**
  - plans/test-gate-performance/records/root-cause.md
lane: none
gate: python3 scripts/dev.py test tests/test_catalog.py tests/test_params.py tests/test_runtime.py tests/db && test -s plans/test-gate-performance/records/root-cause.md
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Root cause

Fix the largest repeat cost shown by step 01 in the listed initialization paths. First try reuse of a catalog that the caller already loaded. If parsing or validation still dominates across independent opens, reuse a validated, immutable representation keyed by relevant input bytes or a verified file identity that detects replacement and removal. Include extension files and order-sensitive inputs. Bound retained state. Preserve errors and database writes. Do not share a mutable catalog or live connection across callers or processes.

Add a structural regression test for the repeat call count. If there is state reuse, test the changed input, missing input and caller isolation. Run the original hotspot profile again and record the before and after call counts and elapsed time. If the measured bottleneck is outside these paths, record its location and update the plan scope before changing it. Land the measured improvement at a driver step boundary while the driver is paused.

## Record

Record the gate command, result and date in `evidence`.
