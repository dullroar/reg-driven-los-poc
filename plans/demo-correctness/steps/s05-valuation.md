---
id: s05-valuation
status: pending
depends_on: [s04-hmda-date]
touches:
  - src/los/deadlines
  - src/los/workflow
  - src/los/services
  - src/los/operations
  - src/los/web
  - data/reference
  - tests/deadlines
  - tests/workflow
  - tests/services
  - tests/api
  - tests/web
lane: none
gate: python3 scripts/dev.py test tests/deadlines tests/workflow tests/api tests/web -k 'waiver or appraisal or valuation'
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Make waiver timing and copy evidence decide the closing gate

## Change

Enforce § 1002.14(a)(1) at G-05 using the waiver date, proposed closing date and the applicable business-day calendar. For a late clerical-only revision require evidence of the earlier timely copy, the nature of the revision and delivery by closing. A material revision cannot use that exception. Refuse unsupported waivers with an actionable reason. Preserve the separate HPML rule and the no-closing copy duty. Show prompt-delivery policy and legal timing separately. Preserve an actual late delivery as evidence.

For revision 3 item 14 add `valuation_copy_prompt_days` with default 0. Use the valuation completion date and the effective parameter version. Compare the actual delivery with that due date. Keep the missed status and show the due date and reason even after delivery. Test the default and a nonzero value.

## Done when

A waiver the day before closing does not clear an ordinary valuation. A timely waiver plus receipt by closing works. The documented clerical case works. A waiver for Reg B does not clear a covered HPML duty. A late policy target alone cannot make the dashboard declare a legal breach.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
