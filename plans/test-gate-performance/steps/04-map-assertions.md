---
id: 04-map-assertions
status: pending
depends_on: [03-fixtures]
touches:
  - plans/test-gate-performance/records/assertion-map.md
lane: none
gate: test -s plans/test-gate-performance/records/assertion-map.md && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Map assertions

Start with reference and schema invariants, required route or identifier registration and duplicate parametrized cases. Verify equivalence at the assertion level. Use node IDs and case data, not text similarity. Record the prior and retained node IDs, inputs, assertion, layer, all spec markers and dependent commands or suites. Compare collection and trace before and after. Keep any direct tool negative tests and system journeys that catch different failures.

Record which full checks are already repeated before or after a driver merge, and where the checkout or inputs differ. Only one result for the same command, checkout and inputs is eligible for reuse. The accepted map defines the exact files step 05 may edit. Leave an empty replacement set and record the reason if the candidates exercise different contracts.

## Record

Record the gate command, result and date in `evidence`.
