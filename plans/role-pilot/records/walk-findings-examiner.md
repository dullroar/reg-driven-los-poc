# Findings of the walk `examiner`

User: Ezra Elmwood (`u-exam`), role Examiner, on a new demonstration database.
An address with `{id}` stands for the ID of the application that the line names.
The walk `docs/job-aids/walks/examiner.json` passes.
Step `k01-walk-findings` repairs the product and removes the lines "Known problem:" from the job aid.

## F1: No screen has a link to the compliance file

- **What I did:** I looked for the compliance file on the home page, the dashboard and the application page of A-2027-0014.
- **What I expected:** a link to the compliance file.
- **What the product did:** no screen has a link. The page opens only when a person types `/compliance-file` after the address. The ID is random, so the walk cannot open the page.
- **Address:** `/applications/{id}/compliance-file`.
- **Effect:** the walk and the job aid have no image of the compliance file, which is a main screen of this role. Tasks 3, 5 and 6 stop before it.
- **Repair:** add the links (see the record of step `e03-compliance-file`). Then add the image and the steps to tasks 3, 5 and 6.
- **Job aid:** "Known problem:" under the tasks of the booked loan, the denied application and the controls.

## F2: No screen has a link to the lineage page

- **What I did:** I followed the determination AR-05 of A-2027-0014 from the application page.
- **What I expected:** a link from the determination page to the lineage page.
- **What the product did:** only the compliance file links to the lineage page. The walk opens `/lineage/698`. The number depends on the demonstration data.
- **Address:** `/applications/{id}/determinations/{determination_id}`, `/lineage/{determination_id}`.
- **Job aid:** "Known problem:" under "Follow one determination back to its facts and its requirement".

## F3: The Examiner has no link to the reports

- **What I did:** I looked for the reports, the overrides and the access log on the screens.
- **What I expected:** a link, as the Examiner can read these pages.
- **What the product did:** the link **Compliance** to `/reports` shows only for the Compliance Specialist (`NAV` in `src/los/web/routes/reports.py`).
- **Address:** `/reports`.
- **Job aid:** "Known problem:" under "Read the controls" and "Read the access log of the monitoring information".

## F4: The page "Notices" does not show the sent notices

- **What I did:** I clicked **Notices** on A-2027-0014 and on A-2027-0018.
- **What I expected:** each sent notice with its date, method and copy.
- **What the product did:** A-2027-0014 shows "No notice applies now." A-2027-0018 does not show the notice of action. Only **Events** and the compliance file show them.
- **Address:** `/applications/{id}/notices`.
- **Job aid:** "Known problem:" under "Read the compliance records of the booked loan".

## F5: A denied application shows open notices

- **What I did:** I clicked **Notices** on A-2027-0018, which is denied.
- **What I expected:** no notice that is due only for a loan that closes.
- **What the product did:** it shows the interest-rate review notice (DL-25), the risk-based pricing notice and the credit score disclosure (DL-30) as "Open". It also shows an open task for AR-18.
- **Address:** `/applications/{id}/notices`.
- **Job aid:** no line. Check the rule before a repair.

## F6: No screen with a link shows the decision to the Examiner

- **What I did:** I opened A-2027-0016 and A-2027-0018 to read who decided, the delegated authority and the reasons.
- **What I expected:** the decision, with no act.
- **What the product did:** it says "Only a Credit Analyst or an Approver can open the decision screen." Only the compliance file (F1) shows the decision.
- **Address:** `/applications/{id}`.
- **Job aid:** "Known problem:" under "Read the denied application" and "Read the controls".

## F7: No screen shows the text of the regulation

- **What I did:** I opened the trace page of AR-05 from the lineage page.
- **What I expected:** the requirement and the regulation text, or a link to the text.
- **What the product did:** it shows the rule text of the specification, code and tests. It shows no regulation text and no link to it. This can need a decision of the owner.
- **Address:** `/trace/AR-05`.
- **Job aid:** "Known problem:" under "Follow one determination back to its facts and its requirement".

## F8: A legal deadline is "Met" after its date

- **What I did:** I read the legal deadlines on the compliance file of A-2027-0014.
- **What I expected:** a deadline with the status "Met" has an event on or before its date, or the page explains the date.
- **What the product did:** "Copy of each appraisal and written valuation (DL-14)" has the due date 2027-02-22. It is "Met" by the delivery of 2027-02-24.
- **Address:** `/applications/{id}/compliance-file`.
- **Job aid:** no line. Check the rule of DL-14 before a repair.

## F9: Screens that break the standard for text

These do not stop a task. The job aid has no "Known problem:" line for them.

| Text on the screen | Problem | Address |
| --- | --- | --- |
| "AR-05 gives 'not hpml'." and "AR-06 gives 'regime a'." | Codes in quotation marks. | `/applications/{id}/compliance-file` |
| "Regulator: to verify." | A working mark, not a name. | `/applications/{id}/compliance-file`, `/reports` |
| "The decision used credit reports (a record)." | The report has no name. | `/applications/{id}` |
| "AR-05: HPML (128–136) [V]" | Working marks in the title. | `/trace/AR-05` |
| "YBS [V for the small test and entity look-through; U for exact age and experienc (AR-14)" | The name of the rule is cut and holds working marks. | `/applications/{id}` |
| "Application received under the institution's procedures (oral or written request for credi (EV-01)" | The name of the event is cut. | `/applications/{id}/events` |
| "pricing terms:(a record):rate spread is not known." | Internal form, not a sentence. | Determination page, older versions |
| "Dti" and "Hpml spread first lien conforming" | Wrong form of an abbreviation. | Compliance file, determination page |
| "reference-load" and a web address under "Approved by" | A value that is not a user. | `/lineage/698` |
| "Charge a fee on ..." for a user who cannot charge a fee | The title offers an act. | `/applications/{id}/fees` |
| Sentences "Only ..." and "Your role cannot ..." | No rule and no citation (screen standard, part 4). | Application pages |

## F10: The events do not show each duty

- **What I did:** I compared the users of the acts in **Events** of A-2027-0014.
- **What I expected:** who ordered the valuation and who authorized the funds.
- **What the product did:** **Events** shows neither act. Only the compliance file (F1) shows them, in the part **People**.
- **Address:** `/applications/{id}/events`.
- **Job aid:** covered by the line of "Read the controls".
