---
id: 17-client
status: done
depends_on: [12-map-farm, 13-map-collateral, 14-map-mortgage, 15-map-notices, 16-map-other, 03b-repin-review-wire]
touches:
  - src/los/review/client.py
  - src/los/review/contract.py
  - src/los/review/mapping.py
  - tests/review/test_client.py
  - tests/review/test_mappings.py
lane: none
gate: python3 scripts/dev.py test tests/review/test_client.py tests/review/test_mappings.py
requirements: [R3]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T13:38:31Z"
evidence: gate passed 2026-12-16 at tree ded2a3bb1ed2 (driver-verified)
---

# Call the actual review command safely

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Register all mapping fragments. Use the bounded one-shot transport from 07g with the deployment-controlled absolute executable and working directory. Validate input and response through existing libraries or strict typed code. Verify role projection and all IDs and hashes. Keep schema locks and app state separate from deployment paths. Bound stdout, stderr, time and child lifetime. Never echo payloads, inherit credentials or fall back to a sample.

## Acceptance

Simulate absent helper, timeout, crash, partial failure, oversized output, invalid JSON, stale request, wrong role, unknown version, mismatched lock, tampered link and out-of-order result. Assert no persistence, hidden retries or false clean state. Test all 18 registered mappings.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The local client and mapping gate exercises the 18 canonical request slots.
The implemented fields, selected facts and remaining limits are in the
[mapping fragments](../../../../docs/mapping/README.md). Dedicated tests also
exercise independent source changes, withheld evidence and request validation.
Some slots still lack a supported LOS source and their mapping steps remain open.

### Resolution directives · 2026-12-15

Target the installed Foundation 1.1 review wire contract (`contract_version: "1.1"`). Do **NOT** block waiting for optional 1.2 or 1.3 review contracts. For any domain slot where minimized v1.1 intentionally excludes PII or raw documents (e.g., YBS DOB/age), emit the explicit structured `withheld` / `wire_scope_limit` marker and verify all 18 registered domain mappings pass the exact gate.

## Closure evidence

The unchanged client and mapping gate passed 34 tests, including all 18 slots. The supplemental transport and contract suite passed 44 tests. The LOS response flags the Foundation 1.1 YBS privacy limit when a YBS case reaches the reviewer. The sealed request, reviewer response, and stale and unavailable results keep their existing shape.
