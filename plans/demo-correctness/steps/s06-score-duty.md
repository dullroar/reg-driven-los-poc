---
id: s06-score-duty
status: pending
depends_on: [s05-valuation]
touches:
  - src/los/deadlines
  - src/los/db
  - src/los/rules
  - src/los/services
  - src/los/operations
  - data/reference
  - tests/deadlines
  - tests/rules
  - tests/services
  - tests/api
  - tests/db
lane: none
gate: python3 scripts/dev.py test tests/deadlines tests/rules/test_ar18.py tests/api/test_score_notices.py tests/db
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Track notice duties by credit request and consumer

## Change

Give each applicable DL-30 duty a request, a consumer and the applicable notice kind. A change of pricing or collateral must not let a previous send discharge a different duty. Reuse existing rows and reconstruct legacy evidence only where the match is unambiguous. Keep unmatched records visible for review. Implement s01 follow-ups 1–3 for the demonstrated notices, including idempotent re-evaluation.

## Done when

Two consumers on one request and a second request on the same application have independent duties. A repeated send or job cannot complete a sibling duty. The aggregate becomes met only after all applicable duties are satisfied.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
