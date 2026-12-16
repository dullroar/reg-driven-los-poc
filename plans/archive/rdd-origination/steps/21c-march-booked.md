---
id: 21c-march-booked
status: done
depends_on: [21a-poc-proof, 21b-poc-browser]
touches:
  - docs/rdd-demo-assumptions.md
  - scripts/verify_rdd_march.py
  - test-cases/results/cycle-11-march-booked.md
  - test-cases/results/cycle-11-march-booked.csv
lane: none
gate: python3 scripts/dev.py run -- python scripts/verify_rdd_march.py --check-record
requirements: [R3, R5]
agent: operator
claimed_by: operator
claimed_at: "2026-12-14T16:50:00Z"
evidence: "Exact record and replay passed 141 booked HTTP assertions, both projections, five browser role checks and the native missing-agent auditor check."
---

# Verify the synthetic March case through normal booking

Run the existing fictional home purchase through application,
document and valuation evidence, decision, closing and booking.
The disposable loan uses the existing LOS demo assumptions. For
independent review, derive the March APOR from the verified December
observation for this request only. Read the sealed March projection
under the shared lock. Check both authenticated review views, the
other workflow roles and read-only behavior. Record outcomes and
any missing domain or auditor evidence.

The [March witness](../../../../test-cases/results/cycle-11-march-booked.md)
records the shared synthetic rate and matching LOS and Compliance
findings. Both role commitments verified against the frozen reviewer.
The independent Foundation producer validator checked the actual
HPML and auditor decision commitments for both roles.

The [complete joined proof](21-joined-proof.md) still owns the
full domain and lender decision comparisons.
