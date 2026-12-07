# Review findings: deadlines

### R1 A decision does not prove notice

- Kind: specification
- Specification: DL-08, section 7.2, “Notify applicant of action taken”. Section 6.2 lists EV-10 as a stop.
- Code: `c05-deadlines-notice-clocks.csv:2-3` used `EV-04,EV-10`.
- Problem: An internal decision stopped the notice clock.
- Test: Record a decision without a send. DL-08 stays open. Record a send. DL-08 is met.
- Confidence: high

### R2 A mailed denial does not prove receipt

- Kind: specification
- Specification: DL-19, sections 6.2 and 7.2, “Applicant receives the notice”. The section 7.2 reading also permits a fallback to the event day.
- Code: `src/los/deadlines/notice_clocks.py`, `review_request_due` (line 168), made a row for every EV-11.
- Problem: The send and receipt started separate clocks. The send could shorten the applicant's time.
- Test: Record the send on April 1 and receipt on April 5. Only the May 5 deadline exists. A request on May 5 meets it.
- Confidence: high

### R3 Each valuation needs its own copy

- Kind: code
- Specification: DL-14 and DL-16, section 7.2, “Copy of each appraisal and written valuation” and “HPML appraisal copy”.
- Code: `src/los/deadlines/engine.py`, `_stop_event` (line 307), matched on event type only.
- Problem: Delivery of one copy cleared other open copy duties.
- Test: Complete VAL1 and VAL2. Send only VAL2. Both copy rules leave VAL1 open.
- Confidence: high

### R4 A revised estimate cannot be provided on the Closing Disclosure date

- Kind: code
- Specification: DL-04, section 7.2, “none on or after the date the Closing Disclosure is provided”.
- Code: `c04-deadlines-engine.csv:4-5` had no stop for the send clock. `src/los/deadlines/trid.py`, `revised_estimate_receipt` (line 58), accepted any later revision.
- Problem: The send clock never became met. An invalid revision also set a wait.
- Test: On March 4, provide both the revision and the Closing Disclosure. DL-04 is missed and there is no receipt wait. Without the Closing Disclosure, the same revision meets the send clock.
- Confidence: high

### R5 A late notice looks timely if the daily job has not run

- Kind: code
- Specification: DL-08 and DL-18, section 7.2, “30 CD” and “never later than DL-08 or DL-12”.
- Code: `src/los/deadlines/engine.py`, `_sync_one` (line 327), marked any stop met. `decision_notice_due` excluded missed cap rows.
- Problem: A late notice could hide a missed deadline. Running the daily job first could also remove the FCA cap.
- Test: Complete March 1. Decide April 2. Notify April 3. Both deadlines remain March 31 and missed, with the send event on file.
- Confidence: high

### R6 The sixth actual TRID receipt starts the clock

- Kind: code
- Specification: EV-03 and DL-01, sections 6.2 and 7.2, “Sixth TRID element received”.
- Code: `src/los/workflow/events.py`, `record_trid_element` (line 188), used the just-entered element's time.
- Problem: Staff can enter earlier receipts after later receipts. Entry order is not receipt order.
- Test: Enter the March 5 receipt first and five March 1 receipts later. DL-01 is due March 10.
- Confidence: high

### R7 Stops use occurrence time, not insertion order

- Kind: code
- Specification: EVENT, section 3.10, “deadlines run from occurred_at”.
- Code: `src/los/deadlines/engine.py`, `_stop_event` (line 307), compared `e.event_id > trigger.event_id` before the repair.
- Problem: The engine ignored a send that happened later but was recorded first. It accepted an earlier send recorded afterward.
- Test: Log a March 3 send before logging March 1 intake. March 3 meets DL-01. A backdated February send cannot meet it.
- Confidence: high

### R8 Both kinds of notice can stop the incomplete application clock

- Kind: code
- Specification: DL-09 and DL-09a, section 7.2, “notify of action taken or send written notice of incompleteness”.
- Code: `c05-deadlines-notice-clocks.csv:4-6` used only EV-04 for DL-09 and did not read the N-02 send from the notice service.
- Problem: Both actual notices could leave DL-09 open. The N-02 send did not start a cure clock.
- Test: Send N-02 or an action notice on an incomplete application. It stops DL-09. N-02 starts the cure clock, which completion stops.
- Confidence: high

### R9 A follow-up denial can satisfy the counteroffer notice clock

- Kind: code
- Specification: DL-10, section 7.2, “Adverse action notice if counteroffer not accepted or used”.
- Code: `c05-deadlines-notice-clocks.csv:7` stopped only on `counteroffer_accepted`.
- Problem: The adverse action notice did not meet the deadline.
- Test: After a counteroffer, send the adverse action notice for the denial. The denial notice meets DL-10. A copy of a counteroffer notice does not.
- Confidence: high

### R10 An applicant's withdrawal must close open applicant clocks

- Kind: code
- Specification: EV-12, section 6.2, “All open applicant clocks”.
- Code: `src/los/deadlines/engine.py`, `_sync_one` (line 327), did not read EV-12.
- Problem: A withdrawn application kept open intake duties. A later daily run could mark them missed.
- Test: Record a withdrawal before DL-09 is due. DL-09 becomes not applicable and stays so on sync.
- Confidence: high

### R11 The price notice cannot precede communication of approval

- Kind: code
- Specification: DL-30, section 7.2, “Before consummation, and not before the approval decision is communicated”.
- Code: `src/los/deadlines/conditions.py`, `condition_state`, accepted any `risk_based_pricing_notice_sent` event.
- Problem: A notice sent too early met the condition.
- Test: Record the notice before approval notification. It does not meet DL-30. Record another after notification. It meets DL-30.
- Confidence: high

### R12 An open flood deadline and its warning follow the closing date

- Kind: code
- Specification: DL-27 and DL-R1, section 7.2, “latest event payload” and “internal warning at a configurable lead”.
- Code: `src/los/deadlines/engine.py`, `_sync_one` (line 327), kept the original date. `src/los/deadlines/notice_clocks.py`, `warnings` (line 235), kept the original warning.
- Problem: A new date could leave the warning later than the legal deadline.
- Test: Move June 30 closing to June 25. The flood deadline moves to June 15, and the five-day warning moves to June 10.
- Confidence: high

### R13 A determination refresh cannot reopen a met condition

- Kind: code
- Specification: DL-26 and condition state, section 7.2, “A later trigger event cannot reopen a met condition.”
- Code: `src/los/deadlines/engine.py`, `_stop_event` (line 307), accepted only stops after the latest trigger.
- Problem: A determination refresh left a new open row. The gate saw it even though the condition query said met.
- Test: Record the flood determination evidence, then refresh applicability. No DL-26 row is open.
- Confidence: high

### R14 The settlement provider list needs the Loan Estimate deadline

- Kind: code
- Specification: DL-03 and DL-01, section 7.2, “With the Loan Estimate timing” and “3 BD-G”.
- Code: `c06-deadlines-conditions.csv:2` used a condition without a due date.
- Problem: The list could have no due date or warning.
- Test: Trigger EV-03 on March 1 for a covered application. The list is due March 4.
- Confidence: high

### R15 The specification does not define proof that shopping is prohibited

- Kind: specification
- Specification: DL-03, section 7.2, “when shopping is permitted”.
- Code: `c06-deadlines-conditions.csv:2` reads coverage. Section 3.7 gives `fee.consumer_may_shop` for each fee.
- Problem: A partial fee list does not show whether the consumer can shop for another service.
- Test: For a covered application with no fee facts yet, keep the list duty. To prove no duty, the specification must define complete evidence.
- Confidence: high

### R16 Notification starts the reasons request window

- Kind: code
- Specification: DL-11, section 7.2, “within 60 CD of notification”.
- Code: `src/los/deadlines/notice_clocks.py`, `statement_of_reasons_due` (line 61), used the most recent EV-11, including a receipt.
- Problem: A later receipt could restart the 60-day window.
- Test: Notify March 1 and record receipt March 5. A request on May 1 does not start DL-11.
- Confidence: high

### R17 The settlement event date and the information date are separate

- Kind: specification
- Specification: DL-07b, section 7.2, “event within 30 CD after EV-16” and “30 CD after receiving the information”.
- Code: `src/los/deadlines/trid.py`, `post_consummation_correction` (line 85), used the learning date for both.
- Problem: The event contract does not give a separate settlement event date. The engine can omit a correction when staff learn about an in-window event later.
- Test: Consummate March 20. Learn May 1 about an event on April 19. The correction is due May 31.
- Confidence: high

### R18 Several clocks have no defined proof of completion

- Kind: specification
- Specification: DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-31 and DL-32, section 7.2. For example, DL-07a requires a “Refund of tolerance excess and corrected disclosure”.
- Code: `c04-deadlines-engine.csv:8-9` and `c05-deadlines-notice-clocks.csv:8,15,19,26-27` have blank stop fields.
- Problem: The specification names outcomes but not the event that proves each outcome or the key that links evidence to the duty.
- Test: For DL-07a, a corrected disclosure alone must not stop the clock. Record both the refund and the disclosure for that loan to stop it.
- Confidence: high

### R19 The review schedule, meeting, and receipt events differ

- Kind: specification
- Specification: DL-20, DL-21 and DL-23, section 7.2, “before the meeting”, “Committee meeting” and “Applicant receives the list”.
- Code: `c05-deadlines-notice-clocks.csv:22-25` reads the scheduled meeting and `evaluator_list_provided`.
- Problem: The trigger table and the later reading disagree. A scheduled date need not be the actual meeting date. The list service records the send but has no separate receipt.
- Test: The list goes out March 1 and arrives March 5. Use March 5 for the 30-day receipt clock when a receipt event is defined.
- Confidence: high

### R20 A DL-15 row may be missing before rate setting

- Kind: code
- Specification: DL-15, section 7.2, “has no row until AR-05 has a determination of any outcome”.
- Code: `src/los/deadlines/notice_clocks.py`, `hpml_disclosure_due` (line 97), waits for AR-05.
- Problem: The general missing determination rule might appear to require a row at EV-03.
- Test: EV-03 occurs before AR-05. No row yet. When AR-05 becomes indeterminate, compute the row from EV-03.
- Confidence: high

### R21 A late appraisal waiver does not get a system lead-time check

- Kind: code
- Specification: DL-14a, section 7.2, “The system does not check the 3-day lead of the waiver”.
- Code: `src/los/deadlines/notice_clocks.py`, `appraisal_copy_waiting` (line 87), checks that a waiver is on file.
- Problem: The waiver could appear to miss a timing check that the first table row describes.
- Test: Record a DL-14 waiver. It removes the DL-14 wait, not the DL-16 wait.
- Confidence: high

### R22 Condition attestations have no role map

- Kind: specification
- Specification: Conditions, section 7.2, “A user with the role of the act records the plain event”.
- Code: `src/los/operations/extra_h09.py:19-40` lists event names but has no role check. The note is optional.
- Problem: The API can record that a condition is met without proof the caller has the role for the act. The specification gives no map from condition to role.
- Test: A user outside the role for an escrow attestation cannot record it. A user in the role must provide the named evidence.
- Confidence: high

## Other checks

The calendar tests cover the trigger day, Saturdays, actual and observed holidays, and office closures. The deadline review checked the direction of the Regulation B counts and the separate class O warnings. It also checked which current determinations keep duties live when an outcome is absent or indeterminate. Deadline dates and states are derived from events. The deadline list operation reads those records. It does not return monitoring information. The API parity check covers the registered operations used by the screens.
