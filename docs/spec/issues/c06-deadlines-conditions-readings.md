---
id: c06-deadlines-conditions-readings
spec_ids: [DL-27, DL-R3, DT-1]
kind: unclear
status: applied
---
## What the specification says

DL-27 says the notice of special flood hazards is due a "reasonable time" before completion. DL-R3 says a waiver of the waiting period needs a signed statement and that pre-printed forms are prohibited. DT-1 says that an indeterminate outcome is the most restrictive reading.

## The problem

1. The specification has no field for the expected closing date, and the code set `document.document_type` has no value for a pre-printed waiver form.
2. The flood rule AR-16 has the subject `collateral_link`. The `applies_when` test of the engine reads only the application and its credit requests.
3. Many `determinations_changed` events make many rows for one condition rule.

## What this step did (the working assumption, the more restrictive reading)

1. The expected closing date is the payload key `expected_closing_date` of the latest event that carries it. DL-27 is due `flood_notice_lead_days` before it. With no date, the row has no `due_at`. The waiver refuses a document with `document_type` `preprinted_waiver_form`; the code set lacks this value, so only a caller that writes the fact directly can set it.
2. DL-26 to DL-29 are `function` rows that read AR-16 for each collateral link. A missing or `indeterminate` determination counts as applies (DT-1). An application with no collateral link has no structure.
3. `condition_state` does not read the rows. It reads the rule and the stop events, so a later trigger event cannot reopen a met condition.

## Proposed change to the specification

Add a field for the expected closing date, and add the code `preprinted_waiver_form` to the document types. Say how many days are a reasonable time for DL-27 (OI-03b).

## Resolution

Applied. `expected_closing_date` is in 3.14. The value `preprinted_waiver_form` is in the document types of section 4. The 7.2 readings say how DL-27 and the flood rows read AR-16 and the closing date, and how the condition state is read. Section 1.2 and Part III give 10 CD for OI-03b. The reference data still lacks the code value: see `c20-spec-revision-1-preprinted-waiver-code`.
