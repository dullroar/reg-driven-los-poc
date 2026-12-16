---
id: 21a-poc-proof
status: done
depends_on: [20b-poc-prep]
touches:
  - test-cases/results/cycle-11-poc-summary.md
  - test-cases/results/cycle-11-poc-matrix.csv
lane: none
gate: python3 scripts/verify_rdd_join.py --live-local --scope poc --check-record
requirements: [R3, R5]
agent: operator
claimed_by: operator
claimed_at: "2026-12-14T15:07:25Z"
evidence: "Real loopback HTTP record and exact replay passed 2026-12-14 at Compliance 83bb3b7."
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

The two actual HTTP role projections shared request and decision
commitments. The separate producer witness verified
`HPML-SPREAD=applies` and
`YBS-PERSON-BEGINNING-EXPERIENCE=eligible`. It also checked the
unavailable-reviewer path, unauthorized access, unknown request,
caller role override and zero database changes during review.
The independent Foundation checker at `4794ac5` verified both
actual scope assemblies against the same HTTP decision commitment.
See the [scoped record](../../../../test-cases/results/cycle-11-poc-summary.md)
and [matrix](../../../../test-cases/results/cycle-11-poc-matrix.csv).
