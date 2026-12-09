---
id: s04-hmda-date
status: pending
depends_on: [s03-hmda]
touches:
  - src/los/deadlines/notice_clocks.py
  - tests/deadlines/test_notice_clocks.py
lane: none
gate: python3 scripts/dev.py test tests/deadlines/test_notice_clocks.py -k dl32
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Correct the annual HMDA submission clock

## Change

Apply § 1003.5(a)(1)(iii) to the last day for annual submission. When March 1 falls on a weekend, submission on the following Monday is timely. Leave the quarterly recording clock DL-31 alone.

## Done when

For reporting years 2024, 2025 and 2026, the last timely days are March 3, 2025, March 2, 2026 and March 1, 2027. A timely Monday never generates a missed-legal-deadline mark.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
