---
id: 02-root-cause
status: done
depends_on: [01-profile]
touches:
  - src/los/catalog.py
  - src/los/db/loader.py
  - src/los/db/schema.py
  - src/los/operations/registry.py
  - src/los/operations/spec.py
  - src/los/params.py
  - src/los/runtime.py
  - tests/test_catalog.py
  - tests/test_params.py
  - tests/test_runtime.py
  - tests/db/**
  - tests/api/test_spec_ops.py
  - tests/operations/test_registry.py
  - plans/archive/test-gate-performance/records/root-cause.md
lane: none
gate: python3 scripts/dev.py test tests/test_catalog.py tests/test_params.py tests/test_runtime.py tests/db && test -s plans/archive/test-gate-performance/records/root-cause.md && python3 scripts/dev.py test tests/api/test_spec_ops.py tests/operations/test_registry.py tests/web/test_spec_pages.py tests/web/test_healthz.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T17:39:00Z"
evidence: Amended gate passed on 2026-12-12 on the step candidate. 93 + 43 tests passed. Strict coverage 218 done, requirements 213 done and 27 deferred. See records/root-cause.md for commands and profiles.
---

# Root cause

Fix the largest repeat cost shown by step 01 in the listed initialization paths. First try reuse of a catalog that the caller already loaded. If parsing or validation still dominates across independent opens, reuse a validated, immutable representation keyed by relevant input bytes or a verified file identity that detects replacement and removal. Include extension files and order-sensitive inputs. Bound retained state. Preserve errors and database writes. Do not share a mutable catalog or live connection across callers or processes.

Add a structural regression test for the repeat call count. If there is state reuse, test the changed input, missing input and caller isolation. Run the original hotspot profile again and record the before and after call counts and elapsed time. If the measured bottleneck is outside these paths, record its location and update the plan scope before changing it. Land the measured improvement at a driver step boundary while the driver is paused.

## Scope update after profiling

On 2026-12-12 the orchestrator added the trace operations and the operation registry to this step. The [baseline](../records/baseline.md) counted 207 trace builds and 362,331 module discovery calls in one booked-loan web test. They took more time than catalog loading. Reuse trace data across requests only while all its inputs still match. Preserve the trace output, missing-input behavior, and direct strict checks. Remove repeat discovery from calls to registered operations. Keep the registry available to new registrations and keep the behavior of unknown operations.

The gate keeps its original commands and adds the existing API, registry, trace-page and health tests and both strict trace commands. Run all of them on the step candidate. Repeat the same booked-loan test with the baseline probe. Use a structural test for each fixed call count and verify that an input change forces a new trace read.

## Record

Record the gate command, result and date in `evidence`.
