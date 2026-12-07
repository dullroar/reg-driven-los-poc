# Review findings: notices-web

Line numbers refer to commit `d60995d`.

### R1 Territory notices go to borrowers

- Kind: code
- Specification: AR-12, section 5, requires “notice to FCS institutions offering similar credit in the other territories”.
- Code: `src/los/services/disclosures.py:260`, `send_territory_notice`, calls `_send(rt, application_id, "N-11", ...)`. That helper uses the borrower recipients.
- Problem: The service records that notice was sent even when no other institution receives it.
- Test: With two borrowers and no identified institution, refuse the send and leave the notice date empty. Identify two institutions. Send one communication to each institution.
- Confidence: high

### R2 A caller can shorten the Closing Disclosure wait

- Kind: code
- Specification: CAL-2, section 7, says “3 BD-P after it is delivered or placed in the mail”.
- Code: `src/los/notices/send.py:210`, `record_receipt`, writes `(received_at.isoformat(), basis, communication_id)`.
- Problem: The receipt event uses the date supplied by the caller even when the caller selects presumed receipt.
- Test: Mail a CD on Tuesday, March 9, 2027. Refuse Wednesday as the presumed receipt date. Accept Friday, March 12. Keep EV-14 absent after the failed attempt.
- Confidence: high

### R3 An oral decision can count as written notice

- Kind: code
- Specification: AR-06, section 5, sets “a written notice with reasons in all three regimes”. N-09, section 8, requires “Decision and reasons, in writing”.
- Code: `src/los/notices/send.py:133`, `send_notice`, checks only `if method not in METHODS`. The list includes oral delivery.
- Problem: The system records a written decision notice as sent after an oral communication.
- Test: Submit valid N-01 and N-09 content with method `oral`. Refuse both before storing a communication.
- Confidence: high

### R4 The committee notice builder reads the original credit decision

- Kind: code
- Specification: N-09, sections 3.11 and 8, says “The notice reads the event `committee_decision_made`”.
- Code: `src/los/notices/content.py:323`, `n09_data`, selects `decision_id = max(rows, ...)` from credit decisions.
- Problem: After review, the builder can report the original denial. The service builds its own text before it records the committee event.
- Test: Enter an original denial, an upheld decision with ranked reasons, and then a reversal. Render after each event. Check the committee date, outcome and reasons.
- Confidence: high

### R5 The location on N-11 can be unrelated to the financed operation

- Kind: code
- Specification: N-11, section 8, requires “Borrower, operations location, credit type”.
- Code: `src/los/notices/content.py:343`, `n11_data`, builds the location from `_collaterals(rt, request_id)`.
- Problem: A pledged property can be in a different county from the operation. AR-12 already identifies the financed counties.
- Test: Put the operation in county 00002 and pledge property in county 00001. The notice must show county 00002. With only pledged property and no known operations location, stop.
- Confidence: high

### R6 The list of notices omits a required territory notice

- Kind: code
- Specification: DL-33, section 7, uses “AR-12 outcome”. Section 6 says the send “only sets `territory_notice_sent_on`”.
- Code: `src/los/operations/notices.py:73`, the table used by `applicable_notices`, matches only `("notice_sent:N-11",)`.
- Problem: No deadline stops on that event. The screen never offers N-11, even when AR-12 requires notice and the date is absent.
- Test: Store an AR-12 result of `notice_required` with no notice on file. List the notices over HTTP. The list must include N-11 for DL-33.
- Confidence: high

### R7 The party roles do not identify a territory notice recipient

- Kind: specification
- Specification: N-11, section 8, names “other FCS institutions”. Section 4 lists the values of `PartyRole`.
- Code: `src/los/notices/send.py:102`, `_check_recipients`, looks for each recipient in `application_party`.
- Problem: The specified roles do not say which linked legal entities must receive N-11.
- Test: Link a borrower and two institutions. An explicit role must distinguish the institutions for this application.
- Confidence: high

### R8 A non-applicant can supply an applicant TRID element

- Kind: code
- Specification: Requirement 056 and EV-02, sections 3.3 and 6.2, track receipt of the applicant's “name, income, SSN”.
- Code: `src/los/services/facts.py:150`, `record_facts`, uses `application_of(rt, entity, entity_id)` for every party role.
- Problem: Adding a seller's name or income can advance the application clock. Adding an institution as a notice recipient would have the same effect.
- Test: Record a seller's name and income. No EV-02 should result. Link that party as a co-applicant. Both known elements should then count.
- Confidence: high
