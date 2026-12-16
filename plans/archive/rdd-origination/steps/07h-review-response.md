---
id: 07h-review-response
status: done
depends_on: [07g-local-transport]
touches:
  - src/los/review/contract.py
  - tests/review/test_contract.py
gate: python3 scripts/dev.py test tests/review/test_contract.py tests/review/test_transport.py
lane: none
requirements: [R3]
claimed_by: codex cli-default
claimed_at: "2026-12-14T03:10:31Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Verify response identity and role at the LOS boundary

Extract the response-verification part of 17-client. Keep its
original gate, mappings and current state checks. This step does
not route a request to Compliance or display a view.

Use the checked release contract and golden exchanges. Implement
strict bounded response decoding with existing dependencies and
canonical digest semantics. Verify reviewed response version and
shape, input identity and digest, role, complete ordered directory,
auditor, valid links, and recorded evidence references against an
expected scoped request and catalog. Keep role-specific body and
review statuses intact. Reject malformed, stale, extra, out-of-
scope, wrong-role or tampered results without disclosing loan
data or retaining output. This is response validation, not a
second evaluator or an approval of a claimed native decision.

Prove real released officer and examiner cases, digest parity,
wrong role/scope/release, malformed and oversized output, order,
unknown links or evidence, and visible partial or unavailable
states. Leave runtime snapshot freshness and role enforcement
with 17 and 18. Use only local synthetic evidence.

## Resume notes

The receiver checks the installed release, reviewed v1 wire hashes, response shape, request identity and scoped evidence. The officer view can commit hidden comparison proofs. A paired examiner check must verify that commitment; the officer view alone cannot. The receiver does not verify native decisions. Step 17 owns native request validation and current snapshot freshness.

The exact local gate passed 39 tests. The lead must run the exact host gate and compatibility review on the committed head.
