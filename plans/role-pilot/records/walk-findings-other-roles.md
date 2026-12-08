# Walk findings: Other Roles (step j07-aid-other-roles)

Date of the walk: demonstration date 2027-03-03, on a new demonstration database.
Each finding is for step `k01-walk-findings`. The addresses use `{id}` for the ID of the application.

## F-1: A Loan Officer cannot reach the answer of the applicant

- Did: signed in as Olivia Oakridge and opened A-2027-0013 (status "Approved").
- Expected: a link to the screen with the button "The applicant accepted the commitment".
- The product did: the part "Decision" says "Only a Credit Analyst or an Approver can open the decision screen." No other page has a link. The decision screen itself permits these roles and holds the buttons.
- Address: `/applications/{id}`; the screen with the buttons is `/applications/{id}/decision`.
- Effect: a Loan Officer or a Customer Service Representative cannot get to the buttons of the decision screen with a link. Check each act of these roles on that screen.

## F-2: No demonstration application can go from approval to booking on the screens

- Did: signed in as Corin Cedar and opened the closing page of A-2027-0015 and A-2027-0017.
- Expected: one application that can be consummated, funded and booked, to test the Closer and the two funding roles.
- The product did: A-2027-0015 has the open condition "Flood hazard determination" (DL-26). No screen records that condition (operation `deadlines.record_condition`). A-2027-0017 has five open points after the executed terms are recorded, which include no flood insurance. No application has the status "Consummated" or "Funded".
- Address: `/applications/{id}/closing`.
- Effect: the job aid cannot show consummation, authorization, release or the booking act. The tasks end before these acts.

## F-3: The recorded decision shows no risk rating for grade 9

- Did: signed in as Avery Ashford, approved A-2027-0021 with the risk rating 9.
- Expected: "Grade 9" in the part "Recorded decision".
- The product did: the row "Risk rating" shows "Not recorded".
- Address: `/applications/{id}/decision`.

## F-4: Error texts of a decision break the screen standard

- Did: recorded a decision with the risk rating 11, and a decision with no payment amount.
- Expected: names with no quotation marks, money with `USD`, the label of the field.
- The product did: "The user 'Avery Ashford' has no delegated authority for the exposure 460,000.00, the risk rating 11 and no exceptions." and "The approved terms of 'Operating line of credit, 340,000.00 USD' miss: payment amount."
- Address: `/applications/{id}/decision`.

## F-5: The daily job counts internal warnings as missed deadlines

- Did: signed in as Adrian Aldridge, advanced the clock one day and ran the daily job.
- Expected: separate counts of legal deadlines and internal warnings.
- The product did: "Missed deadlines 2". The two rows that changed on A-2027-0026 are internal warnings (DL-01 and DL-03). Their date is 2027-02-28, but they showed "Open" on 2027-03-03 before the job ran.
- Address: `/admin`, then `/applications/{id}`.

## F-6: Rule names and event names hold internal text

- Did: read the application page and the closing page.
- Expected: complete names with no internal mark and no abbreviation that the glossary does not hold.
- The product did:
  - the name of AR-14 is "YBS [V for the small test and entity look-through; U for exact age and experienc";
  - the name of event EV-01 ends in "request for credi";
  - the name of DL-05 holds "3rd BD-P";
  - the error box of the closing page says "right to request interest-rate review", and the list below it says "right to ask for".
- Address: `/applications/{id}` and `/applications/{id}/closing`.

## N-1: Links between job aids (not a defect of the product)

The task "Record the answer of the applicant" names the job aid of the Loan Officer and the Customer Service Representative.
Those two job aids did not exist when this step ran, so there is no link.
Step `k01-walk-findings` adds the two links when the files exist.
