---
id: b02-deadline-rows-once
spec_ids: [DL-17, DL-24, DL-25, DL-26, DL-27, DL-28, DL-29, DL-30, DL-33]
kind: unclear
status: applied
---
## What the specification says

Section 3.10 gives each `DEADLINE` row a `deadline_rule_id`, a `trigger_event_id` and a `status`. Section 7.2 gives some rules a state as the trigger, for example "AR-05 escrow required" or "Structure taken as collateral". The reading "Condition state" says that a later trigger event cannot reopen a met condition. The reading "Risk-based pricing notice" says that each credit request has its own DL-30 row.

## The problem

The code records the event `determinations_changed` each time a run of the rules changes a determination. The specification does not say if such an event starts a new duty or tells the system to check a duty that exists. The engine added one row for each event. One booked loan showed the same deadline 19 times (finding F-03).

The specification also does not say what happens to a row that is `met`, `waived` or `missed` when the determination changes again.

## What this step did (the working assumption, the more restrictive reading)

1. A rule with the trigger `determinations_changed` has one row for each deadline rule, subject and class. A later event updates that row. It does not close the row and make a new row. Reason: the duty is the same duty, and no reader then needs a mark for old rows. The list, the gates, the daily job and the warnings read the table as before.
2. The history stays in the event log and in the superseded determinations. A row keeps the `trigger_event_id` of the event that first made it.
3. The status and the due date of an `open` or `not_applicable` row come from the latest run. A row that is `not_applicable` can become `open` again.
4. A `met` or `waived` row does not become `open` again because the rules ran again. This is also true when the duty stops and then applies again. DL-30 keeps its own test: a `met` row is checked again against the approval and the consummation.
5. A `missed` row stays `missed` with its due date, also when a new expected closing date gives DL-27 a later date. The row is the record of the miss, and it still blocks the gate.
6. A withdrawal (EV-12) after the first trigger event ends the duty. A later run of the rules does not open the row again.
7. Rules with an act as the trigger (for example EV-07 or EV-08) did not change. Each act can start its own duty, so each event keeps its own row.

Cases that stay open:

- A change can make a duty new, for example a new structure as collateral after the flood determination of the first structure is complete. The row stays `met`, as the reading "Condition state" says. The system has no evidence that is tied to one structure.
- When AR-18 changes from the score disclosure to the notice, the other DL-30 row opens. One event type meets both rows, so an earlier send can meet the new row.
- The rows of DL-30 have the application as the subject, not the credit request. The reading in section 7.2 asks for one row for each credit request. This step did not change that.
- A database that an earlier version made keeps its repeated rows. The engine updates only the newest one. Load the demonstration data again.

## Proposed change to the specification

Say that a deadline with a state as the trigger has one row for each subject. Say which change of a determination makes a duty new, and which evidence then ties an act to the new duty.

## Resolution

Applied in revision 3. Section 7.2, reading "One row for a duty from a state". It also says that a change that makes a duty new opens a new duty, with its own evidence. The code does not build that point: see `s01-spec-revision-3-code-followups`, items 1 and 2.

## A14 implementation

Flood determination, notice and insurance duties now track current request and physical-building occurrences. The event log records each opening and assessment; an unchanged evaluation retains the same occurrence. A later building, reactivation or genuine reversal can open a new occurrence while earlier met or missed rows retain their IDs and evidence. Current gate status aggregates the live scoped duties, and missing building classification remains open for review. Historical unscoped evidence is retained without assigning it to a new building.
