---
id: 06-verify
status: done
depends_on: [05-common-gate]
touches:
  - plans/archive/test-gate-performance/records/verification.md
  - tests/operations/test_registry.py
lane: none
gate: python3 scripts/dev.py check && LOS_TEST_PROCESSES=1 python3 scripts/dev.py check && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/check_api_parity.py --docs && python3 test-cases/run.py && python3 scripts/check_context.py && test -s plans/archive/test-gate-performance/records/verification.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T18:48:00Z"
evidence: Exact gate clauses exited 0 on corrected candidate 0809096 on 2026-12-12. Three-run median 255.19 s vs 1465.70 s. 4,961 tests and 23 subtests passed in both modes. System 68 of 68 passed. All 14 added cases passed in isolation. See records/verification.md.
---

# Verify

Repeat the baseline measurement and compare collection, strict trace and the assertion map. Record retained markers for each removal and the commands that prove independent layer coverage. In a disposable checkout, introduce a bad shared reference value and show that the common gate fails before its dependents, then change the input and show that it is checked again. Show comparable median full-gate time and report where time remains.

Keep the established system-test result destinations out of the step commit. If timing did not improve, identify and fix the cause or record the blocker. A smaller test count alone is insufficient.

## Scope update after isolated testing

On 2026-12-12 the added tests ran on their own. The registry case counted two package scans and failed, although the full parallel and serial gates passed. This step now includes the registry test file to correct the scan measurement. Keep the registry behavior and its one-scan assertion. Run the isolated group and the unchanged full gate against the corrected tests.

## Record

Record the gate command, result and date in `evidence`.
