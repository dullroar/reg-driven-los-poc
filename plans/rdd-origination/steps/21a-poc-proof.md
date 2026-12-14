---
id: 21a-poc-proof
status: pending
depends_on: [20b-poc-prep]
touches:
  - test-cases/results/cycle-11-poc-summary.md
  - test-cases/results/cycle-11-poc-matrix.csv
lane: none
gate: python3 scripts/verify_rdd_join.py --live-local --scope poc --check-record
requirements: [R3, R5]
agent: operator
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Witness the scoped joined demonstration at pinned revisions

Use the tested clean Compliance 15a checkout, matching Foundation
lock and isolated interpreter. Execute actual HTTP operations for
both roles and replay the resulting decision commitment. Verify
the exact native outcomes exercised, restrictions and negative
scenarios. Retain all 18 domain slots and the separate auditor,
with explicit remaining evidence and unsupported cases. Keep the
standalone synthetic evaluator replay separate from joined results.

Record and check the stable PoC evidence under the explicit scope.
The complete tour, all mapped duty comparisons and full release
acceptance remain in [21-joined-proof](21-joined-proof.md).
