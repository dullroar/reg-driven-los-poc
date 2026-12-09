# Walk findings: Loan Officer

The walk `docs/job-aids/walks/loan-officer.json` passes. Each task ends before its defect.
Each finding is for step `k01-walk-findings`. Sign in as Olivia Oakridge (`u-officer`) on a new demonstration.

## F1: A fee stays blocked after the receipt of the Loan Estimate

- **What I did:** on A-2027-0026, I sent the Loan Estimate in person. I recorded the receipt with the date 2027-03-03 and the basis "Actual". I recorded the intent to proceed. I charged an appraisal fee.
- **What I expected:** the product charges the fee.
- **What the product did:** "A gate stops this act." The fee "is not allowed before the consumer receives the Loan Estimate (EV-05)".
- **Address:** `/applications/{id}/fees` and `/communications/{id}`.
- **Probable cause:** `src/los/operations/notices.py` stores a receipt date as 12:00 of that day. The demonstration clock is 09:00. Thus the receipt is in the future.
- **Job aid:** "Known problem:" under "Give the Loan Estimate". The walk ends before the fee.

## F2: The field "Address" of a collateral refuses a normal address

- **What I did:** I entered "412 Larkspur Lane, Woodward, IA 50276" in **Address** and clicked **Add the collateral**.
- **What I expected:** the product stores the address.
- **What the product did:** "Correct the marked field." and "Address: enter a valid value." The message does not say which form is valid.
- **Address:** `/applications/{id}/credit-requests/{id}/collateral/new`.
- **Probable cause:** the field needs the internal form of an address (see the portfolio files). A person cannot know it.
- **Effect:** a new application on a screen has no property address. Its Loan Estimate does not start, so task 5 uses A-2027-0026.
- **Job aid:** "Known problem:" under "Take a new application". The walk leaves the field empty.

## F3: No screen records a condition before closing

- **What I did:** on A-2027-0017, I looked for an act that records that a condition is met.
- **What I expected:** a form for the Loan Officer. The role matrix gives `deadlines.record_condition` to the Loan Officer.
- **What the product did:** the table **Conditions before closing** has no act. No screen calls the operation.
- **Address:** `/applications/{id}`.
- **Job aid:** "Known problem:" under "Read the conditions before closing". The walk only reads the table.

## F4: An empty application can be marked complete

- **What I did:** I took a new application and clicked **Mark complete and start underwriting** at once.
- **What I expected:** the product refuses, or says what is missing.
- **What the product did:** "The application is now Underwriting." The application has no party and no credit request.
- **Address:** `/applications/{id}`.
- **Note:** A-2027-0027, with open tasks and no collateral, also goes to underwriting. Step `k01` must read the specification before it decides what the check must hold.
- **Job aid:** "Known problem:" under "Mark the application complete".

## F5: The page that says why a field exists has no link and no citation

- **What I did:** on the form for a collateral, I clicked **151** under **Has a structure**.
- **What I expected:** a link to the requirement and the citation of the regulation.
- **What the product did:** the rules AR-02 and AR-16 are text with no link. The page has no citation and no list of requirements. The data definition shows as raw Markdown with `|` characters.
- **Address:** `/why/collateral/has_structure`.
- **Job aid:** "Known problem:" under "Find why a field is on a form". The walk goes through the determination of the application.

## F6: Screens that break the standard for text

These do not stop a task.

| Text on the screen | Problem | Address | Job aid |
| --- | --- | --- | --- |
| "Kind: · Completed:" for an ordered valuation | Empty places, not "Not recorded". | `/applications/{id}/collateral/{id}/valuations` | "Known problem:" under "Order a valuation" |
| "A 'appraisal' fee is not allowed ..." | A code in quotes and wrong grammar. The gate shows no citation (screen standard, part 4). | `/applications/{id}/fees` | None |
| The recipient list of a Loan Estimate offers the appraisal company. It can be the first choice. | The consumer is the recipient of a disclosure. | `/applications/{id}/notices` | The steps say whom to select |
| "The application is now Received." after **Record intent to proceed** | The message does not say that the intent was recorded. The page does not show the intent. | `/applications/{id}` | None |
| "One of the United States" | The label of the state field is not a name of the field. | `/applications/{id}/credit-requests/{id}/collateral/new` | The step explains the field |
| "credit request:Rural home loan, 150,000.00 USD:pricing terms is not known." | Internal form, not a sentence. | `/applications/{id}` | None |
