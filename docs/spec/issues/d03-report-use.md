---
id: d03-report-use
spec_ids: [AR-17, AR-18]
kind: unclear
status: deferred
---
## What the specification says

The reading of report use (revision 2) names a target. Record the decision use against the decision and the pricing use against the version of the terms, with the report and the scores used for each act. Existing records without that evidence keep the flag reading.

## The problem

The reading does not say how to record the use, or how the record and the use flags work together:

1. The scores of a report that has several scores, when the user names only the report.
2. A decision that names a report, and another report that has the flag `used_in_decision` set to true.
3. A decision that used no report. A list with no report does not differ from no record.
4. Several decisions for one application, and the notice of action of an older decision.
5. A pricing that names the report of a party who is not a borrower.
6. A later pricing call that names no report.

## What this step did (the working assumption, the more restrictive reading)

1. A decision takes report IDs only. Each score of a named report counts. A pricing takes the only score of a report. For a report with several scores, the caller must name the score.
2. The record of the decision wins. AR-17 reads only the reports that the latest decision names. The plan step asks for this. This reading is narrower than the flag reading: a user must name each report that the decision used.
3. A decision that names no report keeps the flag reading. A report with the flag `Unknown` thus gives `indeterminate`. A user says that a report was not used with the flag `used_in_decision` set to false.
4. The latest decision counts. Two decisions with the same latest time both count. When AR-17 reads the reports of a later decision, the notice of an older decision that names no report stops.
5. AR-18 reads the named report only when it is a report of a borrower. If not, AR-18 reads the flags of the borrower reports. A named report of a guarantor thus never removes a duty that the flags give.
6. The report on the pricing terms stays until a call names another one. AR-18 reads only the report of the current terms.

The service also sets the flag (`used_in_decision` or `used_in_pricing`) of each named report to true. The flag is on the report of the party. Thus a second application of the same party with no record of its own sees the flag as true.

The pricing record is a fact of the pricing terms row. The fact history holds the earlier values. The terms have no separate version number.

## Proposed change to the specification

Add to section 3.6 or 3.11: a decision holds the list of the reports and scores that it used, and the pricing terms hold the report and score that set them. Say that this record, when it exists, replaces the flag reading for that act. Say how a user records that an act used no report. The institution or a lawyer must confirm item 2.

## Resolution

Deferred: owner to decide. Revision 3 added the records of use (sections 3.6, 3.7 and 3.11) and the reading of the proof of concept (section 5, AR-17), with this question marked open.

Question: must a report with the flag `used_in_decision` true, that the latest decision does not name, be in the notice of action? Options: (a) no, the record of the decision wins (the code does this); (b) yes, use the record and the flags together, which can add content and is the more restrictive choice; (c) refuse the decision until the user names the report or sets its flag to false.
