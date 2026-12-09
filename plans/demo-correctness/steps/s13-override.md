---
id: s13-override
status: pending
depends_on: [s12-fig-export]
touches:
  - src/los/db
  - src/los/services
  - src/los/operations
  - src/los/rules
  - src/los/reports
  - src/los/web
  - data/reference
  - tests/db
  - tests/services
  - tests/rules
  - tests/api
  - tests/web
lane: none
gate: python3 scripts/dev.py test tests/api tests/services tests/web tests/rules -k override
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Let a second reviewer refuse an override and retain the decision

## Change

Implement item 13 at the shared operation first. Only a different user with the approver or compliance role can refuse a pending request. Require a reason and record who decided and when. Preserve the original request and determination. Update the work list and history. Guard approval and refusal against concurrent or repeated transitions. Use the existing review page for the act.

## Done when

API and screen both enforce role and separation of duties. On refusal the effective outcome stays unchanged, the request leaves pending work and its full history remains. Retrying or racing approval against refusal cannot both win. An examiner can read the reason.

## Record

Record the gate, result and date. If work stops, record the remaining work below.

## Resume notes

(none)
