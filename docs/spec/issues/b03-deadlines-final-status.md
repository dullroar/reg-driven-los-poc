---
id: b03-deadlines-final-status
spec_ids: [DL-02, DL-03, DL-07a, DL-07b, DL-11, DL-14a, DL-30, DL-31, DL-32, DL-33, DL-34, G-05]
kind: gap
status: applied
---
## What the specification says

Section 7.2 gives "not before" dates (DL-02, DL-04, DL-05, DL-06, DL-14, DL-16) and duties that must be done before closing. It does not say which status such a row has after consummation. Section 7.3 gives the list of G-05. The list does not hold DL-03, DL-33 or DL-34.

## The problem

1. A "not before" row stayed `open` for ever after consummation.
2. A duty that has no value after consummation stayed `open`.
3. The list of conditions of an application shows DL-03, DL-33 and DL-34. G-05 does not read them. Thus a condition can be `open` while the closing passes.
4. Some clocks have no event that proves the act.

## What this step did (the working assumption, the more restrictive reading)

- Consummation (EV-16) on or after the date of a "not before" row sets the row to `met`.
- Consummation before that date sets the row to `missed`. G-05 refuses this act, so such a row shows an act that did not pass the gate.
- A DL-30 row that is `open` at consummation becomes `missed`.
- A DL-03 row that is `open` at consummation becomes `missed` when its due date is before the consummation day.
- A DL-14a row becomes `met` at consummation when the copy of each completed valuation went out by that day. Otherwise it becomes `missed`.
- DL-14b and the HPML row "DL-16 not closed" end when the copy of each completed valuation went out. A late set of copies is `missed`. With no completed valuation on file, the row stays `open`.
- G-05 blocks when the state of a condition of its list is `open`, also when an old row says that it passes.
- No change for these clocks, because the product records no event that proves the act:
  - DL-07a: no event proves the refund.
  - DL-07b: no operation records the delivery of the corrected disclosure that follows the information.
  - DL-11: no event proves that the statement of reasons went out for a request.
  - DL-31: the register and its lock record no event for the application.
  - DL-32: no event proves the submission.
- DL-03 is not in G-05. The list of G-05 in section 7.3 does not hold it. It is a dated duty at the time of the Loan Estimate, and a block at closing cannot make it timely.
- The conditions panel excludes DL-03. Its legal deadline row stays, with its final status. A missed duty stays visible.
- G-05 checks DL-33 and DL-34. Section 7.4 names DL-34 as a condition of G-05. DL-33 is due before credit is extended.

## Proposed change to the specification

- State the status of a "not before" row and of a duty "before consummation" after EV-16.
- Add DL-33 and DL-34 to the list of G-05. Each must be done before an act that comes before consummation.
- State that DL-03 is a dated duty and not a condition before closing. Then the list of conditions must not show it as one.

## Resolution

Applied in revision 3. Section 7.2: readings "Rows at consummation" and "DL-03 is a dated duty", and the list of clocks with no stop evidence. Section 7.3: G-05 lists DL-30, DL-33 and DL-34. DL-07a, DL-07b, DL-11, DL-31 and DL-32 still have no stop evidence (follow-up of revision 2).
