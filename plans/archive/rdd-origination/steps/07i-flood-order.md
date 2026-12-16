---
id: 07i-flood-order
status: done
depends_on: [07f-setting-binding]
touches:
  - src/los/operations/flood_completion.py
  - src/los/services/flood_completion.py
  - src/los/deadlines/flood_duties.py
  - tests/api/test_rdd_flood_order.py
  - tests/api/operation_roles.d/rdd-acts.csv
  - docs/api.md
  - docs/openapi.json
gate: python3 scripts/dev.py test tests/api/test_rdd_flood_order.py tests/api/test_a14_flood_completion.py tests/deadlines/test_a14_flood_sibling_recur.py tests/api/test_operation_roles.py && python3 scripts/check_api_parity.py --docs
lane: none
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T03:14:28Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Record actual fresh flood order and form evidence for one request and building

Extract the independent native D12 evidence act from 10-controls.
The collateral-reader checkpoint identified that a collateral form
and its date alone cannot prove a fresh order for an origination.
Reuse the current authorized flood completion and document proof.
Record actual observed order time and supporting reference, the
same request, building and duty occurrence, and the compatible form
and fact versions. Reject cross-case or stale form evidence, reuse
after a new occurrence, future or impossible date order, and
conflicting second submissions. Keep older recorded completions
readable with their actual evidence limits. The operation records
observed evidence only and does not place an external order.

Keep proved borrower notice and policy duties open when a separate
origination proof needs review. For independently supported current
building details, require exact identity and preserve other unknown
or mixed conditions. Add a focused test of the held-proof result
shape and real duty creation. Preserve past delivery, decline,
withdrawal and recurring-duty assertions.

Prove the authorized operation, two request or building scopes,
positive observed order and same-request form, unknown or stale
evidence, exact idempotence and unchanged prior completions.
Keep source applicability and the wider as-of controls in their
original family gates. Do not claim that a completed order proves
full coverage or legal applicability.

## Resume notes

The registered order-evidence act records staff-observed order and determination times, a source document and reference, and the exact current request, building scope, completion event, form and fact versions. It sends no order and makes no legal or coverage conclusion. The read operation rechecks the current occurrence and captured facts. Conflicting replay and stale evidence remain in review. The current reader has no historical instant argument; a later closing consumer must compare the order, determination, receipt and recording instants with the actual closing instant before reliance.

The sibling registry opens independently supported notice and insurance duties from the specific held-origination result only when its current building facts and applicable parameters match; missing or mixed conditions stay unresolved. The local sibling suite passed five tests. The lead reported two host diagnostics passing before the final scope snapshot was added; rerun the exact host gate at the final head. D12 rule integration, dated source applicability and any broader compliance finding remain with the later collateral reader.
