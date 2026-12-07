---
id: c05-deadlines-notice-clocks-event-names-and-readings
spec_ids: [DL-09a, DL-11, DL-14, DL-14a, DL-15, DL-16, DL-18, DL-19, DL-20, DL-21, DL-31, DL-32, DL-R1]
kind: unclear
status: applied
---
## What the specification says

Section 7.2 lists the triggers of DL-08 to DL-32 in words ("Notice of incompleteness sent", "Applicant election", "Final action", "Reporting year ends"). Only some of them have an event ID in section 6.2.

## The problem

1. Many triggers have no event ID. The code needs a name for each.
2. DL-14 says "promptly on completion, or 3 business days before consummation, whichever is earlier". No consummation date exists when the copy is due.
3. DL-14a says the waiver must be obtained at least 3 business days before consummation. The specification does not say what the system does when the waiver is late.
4. DL-15 applies when AR-05 is `hpml`. The engine reads a missing determination as "applies" (see the c04 issue). That gives each loan a DL-15 row at EV-03, before AR-05 can run.
5. DL-19 needs the receipt date. The specification does not say what to do when only the delivery is known.
6. DL-31 and DL-32 name "final action" and "reporting year ends" with no event.

## What this step did (the more restrictive reading where one exists)

1. New plain event types: `notice_of_incompleteness_sent`, `counteroffer_notified`, `counteroffer_accepted`, `statement_of_reasons_requested`, `appraisal_notice_sent`, `appraisal_copy_delivered`, `appraisal_copy_waiver`, `will_not_consummate`, `committee_meeting_scheduled` (payload `meeting_date`), `committee_notice_sent`, `committee_decision_made`, `independent_evaluation_requested`, `evaluator_list_provided`, `evaluator_engaged`, `reporting_year_ended`. The final action of DL-31 is EV-10.
2. The DL-14 and DL-16 copy rows are due on the completion date. The consummation wait is a separate `not_before` row (`DL-14 waiting`, `DL-16 waiting`): 3 Regulation B business days (the later of BD-G and BD-P) after the copy is delivered.
3. A waiver on file sets the open `DL-14 waiting` row to `waived`. The system does not check the 3-day lead of the waiver. DL-16 has no waiver.
4. DL-15 has no row until AR-05 has a determination of any outcome. An `indeterminate` outcome still gives a row.
5. DL-19 counts from `received_at`. With no `received_at` it counts from the event day, and the row note says so.
6. DL-32 uses the event `reporting_year_ended`: March 1 of the next year.

## Proposed change to the specification

Add an event ID for each trigger in the list above. Say in DL-14 that no consummation date is known when the copy is due. Say how DL-14a handles a late waiver.

## Resolution

Applied. Section 6.2 has a table of the event types that had no EV ID, with their payload keys. The readings list after the table of 7.2 covers DL-14 and DL-16 (no consummation date at the due time; a separate waiting row), DL-14a (a waiver on file sets the waiting row to `waived`; the lead time is not checked), DL-15, DL-19 and DL-32. No EV ID was added: the new names are event types, not IDs.
