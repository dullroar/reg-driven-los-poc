---
id: s07-score-notice
status: pending
depends_on: [s06-score-duty]
touches:
  - src/los/notices
  - src/los/services
  - src/los/operations
  - src/los/rules
  - src/los/web
  - src/los/deadlines
  - data/reference
  - tests/notices
  - tests/services
  - tests/rules
  - tests/api
  - tests/web
lane: none
gate: python3 scripts/dev.py test tests/notices tests/api/test_score_notices.py tests/rules/test_ar17.py tests/rules/test_ar18.py tests/deadlines
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Send the right notice to each consumer

## Change

Implement s01 items 3–5, 10 and 17 against §§ 1022.73–.75 and 15 USC 1681m(a). Separate score-bearing pricing notices by recipient. A joint score-free pricing notice requires a shared address and both names. Give each consumer a separate exception disclosure. Test the § 1022.74(f) prerequisites, including whether a score came from another agency. Use the correct § 609(g) timing for (d) and the distinct (f) timing. Reconcile reports named by the decision with legacy flags without disclosing another consumer's scores. If provenance is ambiguous, flag review before producing a misleading notice.

## Done when

Use two consumers, two different scores and one score-unavailable case. Compare each stored communication and receipt with the person, request and time. Exercise an adverse decision using a report plus a second flagged report. Test send, retry and preview. The ordinary single-borrower walk still works.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
