---
id: s08-rights
status: pending
depends_on: [s07-score-notice]
touches:
  - src/los/reports
  - src/los/deadlines
  - src/los/services
  - src/los/operations
  - data/reference
  - tests/reports
  - tests/deadlines
  - tests/api
  - tests/web
lane: none
gate: python3 scripts/dev.py test tests/api/test_regimes.py tests/reports tests/deadlines tests/web/test_dashboard.py
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Keep borrower-rights marks tied to the duties that survive

## Change

Implement s01 items 15, 18 and 19. AR-09 decides the EIR disclosure. It does not decide all of Part 617. Evaluate coverage of each right under §§ 617.7000 and 617.7300 and the applicable subpart. Close closing-only rows when their trigger ceases to apply. Preserve written decision notice, actual receipt and the review window. Do not use a denial, a withdrawal and an FCRA notice as interchangeable events. Reopen applicable duties when a denial is reversed. Keep the evidence of the earlier state.

For items 15, 18 and 19 assert the individual rows and open tasks. DL-24 and DL-25 become `not_applicable` after denial or withdrawal. For an adverse action, DL-30 closes under § 1022.74(b) once the qualifying FCRA notice goes out. Stop the obsolete AR-18 task. Check a reversed denial, the remaining FCA notice and review duties, and the visible mark.

## Done when

On a covered consumer file with no EIR duty, a missed FCA written decision notice still shows a problem. A withdrawal before a grant must not manufacture an adverse notice. A denied loan sheds closing work but keeps live notice work. A reversal restores only the duties that apply.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
