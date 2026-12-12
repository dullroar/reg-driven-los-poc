---
id: 04-map-assertions
status: done
depends_on: [03-fixtures]
touches:
  - plans/archive/test-gate-performance/records/assertion-map.md
lane: none
gate: test -s plans/archive/test-gate-performance/records/assertion-map.md && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T18:09:00Z"
evidence: Gate passed on 2026-12-12. Strict coverage 218 done, requirements 213 done and 27 deferred. All 4,947 baseline IDs retained; the 4,954 current IDs split into 26 and 4,928 without overlap. See records/assertion-map.md.
---

# Map assertions

Start with reference and schema invariants, required route or identifier registration and duplicate parametrized cases. Verify equivalence at the assertion level. Use node IDs and case data, not text similarity. Record the prior and retained node IDs, inputs, assertion, layer, all spec markers and dependent commands or suites. Compare collection and trace before and after. Keep any direct tool negative tests and system journeys that catch different failures.

Record which full checks are already repeated before or after a driver merge, and where the checkout or inputs differ. Only one result for the same command, checkout and inputs is eligible for reuse. The accepted map defines the exact files step 05 may edit. Leave an empty replacement set and record the reason if the candidates exercise different contracts.

## Record

Record the gate command, result and date in `evidence`.
