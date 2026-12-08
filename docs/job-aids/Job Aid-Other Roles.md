# Job aid: Other Roles

## Your work in this role

This job aid is for the Approver, the Closer, the Funding Authorizer, the Funding Releaser and the Administrator.
These roles approve, close and fund a loan, and they keep the demonstration in order.
It gives one task for each act that a tester of another role needs.

The data is fictional. Nothing here is legal advice.

## Before you start

1. Start the product as [Run the demonstration with Docker](../run-with-docker.md) tells you.
2. Wait until your browser shows the start page.

Each task names its user. To change the user, open the start page and click **Start as** with the name.

| Role | User |
| --- | --- |
| Approver | Avery Ashford |
| Closer | Corin Cedar |
| Funding Authorizer | Fiona Fairbanks |
| Funding Releaser | Felix Fenwick |
| Administrator | Adrian Aldridge |
| Second Administrator | Ainsley Ashgrove |

The demonstration date is 2027-03-03.
Do the tasks in order, because some tasks change the data. To start again, reset the demonstration.

![The start page](images/other-roles/01-start.png)

## Approve a credit request and an override

Do this task when a decision is over the limit of the Credit Analyst, or when an override waits for a second user.
The user is the Approver, Avery Ashford.

First, approve a credit request. A risk rating of grade 9 is over the limit of a Credit Analyst.
Your limit is a total exposure of 3,000,000.00 USD and a risk rating of grade 10.

1. Click **Start as Avery Ashford** on the start page.
2. Click **Applications**.
3. Click **A-2027-0021**.
4. Click **Open the decision screen**.
5. Read the part "Check before the decision". It must show "The check passes now."
6. Select **Approve** in **Decision**.
7. Enter `11` in **Risk rating**.
8. Enter `364650.00` in **Payment amount**.
9. Click **Record the decision**.

Result: the screen says that you have no delegated authority for this exposure and this risk rating.

![A decision over the limit of the Approver](images/other-roles/02-decision-stopped.png)

10. Select **Approve** in **Decision**.
11. Enter `9` in **Risk rating**.
12. Enter `364650.00` in **Payment amount**.
13. Click **Record the decision**.

Result: the screen shows "The decision was recorded." The part "Recorded decision" shows your name and your authority.

Known problem: the part "Recorded decision" shows "Not recorded" for the risk rating of grade 9.

![The decision screen of the Approver](images/other-roles/03-decision.png)

Next, approve an override. Olivia Oakridge asked for it, so you are the second user.

14. Click **Compliance dashboard**.
15. Click **A-2027-0025**.
16. Click **AR-11**.
17. Read the part "Override": the new outcome, the reason and the name of the user who asked.
18. Enter "Credit policy of the institution" in **Authority**.
19. Click **Approve the override**.

Result: the page shows "The override was approved." and the "Outcome after the override" with your name.

![An approved override](images/other-roles/04-override.png)

## Record the answer of the applicant

Do this task after an approval, before the closing.
A Loan Officer or a Customer Service Representative does it, as the job aid of that role tells.

1. Click **Start as Olivia Oakridge** on the start page.
2. Click **Applications**.
3. Click **A-2027-0013**.
4. Read the part "Decision".

Result: the part says "Only a Credit Analyst or an Approver can open the decision screen."

Known problem: the application page has no link that lets these two roles record the answer.

![The application page of the Loan Officer](images/other-roles/05-commitment.png)

## Close a loan and book it

Do this task when an application has the status "Closing preparation".
The user is the Closer, Corin Cedar.

First, read the check before closing.

1. Click **Start as Corin Cedar** on the start page.
2. Click **Applications**.
3. Click **A-2027-0017**.
4. Click **Closing**.
5. Read the part "Gate before consummation". Each line gives what is missing, the rule and the citation.

![The closing page with the check before closing](images/other-roles/06-closing-check.png)

Next, record the executed terms. These are the terms of the documents that the parties signed.

6. Compare each field under **Executed** with the signed documents. The fields start with the approved values.
7. Click **Record the executed terms**.

Result: the page shows "The executed terms were recorded." and "The executed terms equal the approved terms."

![The recorded executed terms](images/other-roles/07-executed-terms.png)

Now try to consummate.

8. Click **Consummate the loans**.

Result: the page shows "The gate does not permit this act now." and one line for each open point.
When the gate passes, the same button consummates the loans.

![A gate stops the consummation](images/other-roles/08-consummation-stopped.png)

Last, read the booking page.

9. Click **Booking**.
10. Read the text. It says that a Closer must consummate the loans first.
11. Click **Applications**.
12. Click **A-2027-0014**.
13. Click **Booking**.

Result: the page shows a booked loan, with the executed terms, the booked terms and the link **Origination snapshot**.

![The booking page of a booked loan](images/other-roles/09-booking.png)

To book a loan with the status "Funded", compare the booked terms. Then enter the classification and click **Book the loan**.

Known problem: no demonstration application can pass the check before closing, so you cannot consummate or book.

## Authorize a disbursement

Do this task after the consummation of a loan.
The user is the Funding Authorizer, Fiona Fairbanks.

1. Click **Start as Fiona Fairbanks** on the start page.
2. Click **Applications**.
3. Click **A-2027-0017**.
4. Click **Disbursement**.

Result: the page says that a disbursement needs the status "Consummated" or "Funded".

![No disbursement before consummation](images/other-roles/10-authorize-stopped.png)

Next, read a disbursement that is complete.

5. Click **Applications**.
6. Click **A-2027-0014**.
7. Click **Disbursement**.
8. Read the amount, the payee, the payee verification and "Authorized by".

Result: the page shows a released disbursement that Fiona Fairbanks authorized.

![The disbursements page of the Funding Authorizer](images/other-roles/11-disbursement-authorizer.png)

For a loan with the status "Consummated", you authorize on the same page.
Select the **Loan**. Enter the **Amount**, the **Payee** and the **Payee verification**. Then click **Authorize**.

Known problem: the demonstration has no loan that waits for a disbursement.

## Release a disbursement

Do this task when a disbursement is authorized and the money must go out.
The user is the Funding Releaser, Felix Fenwick.

1. Click **Start as Felix Fenwick** on the start page.
2. Click **Applications**.
3. Click **A-2027-0014**.
4. Click **Disbursement**.
5. Read the first text of the page.
6. Compare "Authorized by" with "Released by".

Result: two different users did the two acts. One user cannot authorize and release the same disbursement (G-06).
The page also says that only a Funding Authorizer can authorize a disbursement.

![The disbursements page of the Funding Releaser](images/other-roles/12-disbursement-releaser.png)

For a disbursement with the status "Authorized", read the part "Gate before the release". Then click **Release**.

Known problem: the demonstration has no disbursement that waits for a release.

## Move the demonstration clock and run the daily job

Do this task when a test needs a later date.
The user is the Administrator, Adrian Aldridge.

1. Click **Start as Adrian Aldridge** on the start page.
2. Click **Applications**.
3. Click **A-2027-0026**.
4. Read the table "Internal warnings (not legal deadlines)". The warning "Deliver or mail Loan Estimate" is "Open".

![The deadlines before the daily job](images/other-roles/13-deadline-before.png)

5. Click **Administration**.
6. Read the part "Demonstration clock".

![The administration page](images/other-roles/14-administration.png)

7. Enter `1` in **Advance by days**.
8. Click **Advance the clock**.
9. Click **Run the daily job**.

Result: the page shows the day 2027-03-04 and a summary with "Missed deadlines".

![The summary of the daily job](images/other-roles/15-daily-job.png)

10. Click **Applications**.
11. Click **A-2027-0026**.
12. Read the table "Internal warnings (not legal deadlines)" again.

Result: the warning "Deliver or mail Loan Estimate" now has the status "Missed".
The legal deadline with the same name has the date 2027-03-05 and stays "Open".

Known problem: the count "Missed deadlines" also counts internal warnings.

![The deadlines after the daily job](images/other-roles/16-deadline-after.png)

## Change a parameter with a second Administrator

Do this task when a regulation or a decision of the institution changes a value.
Two Administrators do it: Adrian Aldridge proposes, and Ainsley Ashgrove approves.

1. Click **Administration**.
2. Click **Parameters**.
3. Click **Flood notice lead days**.
4. Enter `12` in **New value**.
5. Enter 2027-04-01 in **Effective from**.
6. Click **Propose**.

Result: the page shows "The change was proposed. A second administrator must approve it."
The row of the change says "Another Administrator must approve."

![A proposed change that waits for a second user](images/other-roles/17-parameter-proposed.png)

7. Click **Start as Ainsley Ashgrove** on the start page.
8. Click **Administration**.
9. Click **Parameters**.
10. Click **Flood notice lead days**.
11. Click **Approve**.

Result: the page shows "The change was approved." The new value applies from 2027-04-01.

![An approved change](images/other-roles/18-parameter-approved.png)

## What the product stops, and why

| What you see | Why | What to do next |
| --- | --- | --- |
| You have no delegated authority. The screen shows no citation. | Each decision needs a person with authority for the exposure and the risk rating. | Check the risk rating. If it is correct, ask an Approver with a higher limit. Amara Alder has one. |
| The approved terms miss a term, for example the payment amount. The screen shows no citation. | An approval must give each term. | Enter the term, then click **Record the decision** again. |
| Another user must approve your override. | Two users control each override. | Ask another Approver or a Compliance Specialist. |
| The Closing Disclosure waiting period has no start. The citation is § 1026.19(f)(1)(ii)(A). | The loan cannot close before the third business day after the applicant gets the Closing Disclosure. | Ask the Loan Officer to send the notice and to record its receipt. |
| The notice of the right to a review of the interest rate is not met. The citation is § 617.7200. | The borrower must get this notice not later than the closing. | Ask the Loan Officer to send the notice. |
| The flood hazard notice is not met. The citation is § 614.4955(c). | The borrower must get this notice a reasonable time before the closing. | Ask the Loan Officer to send the notice. |
| The flood insurance is not in force, or it is too low. The citations are § 614.4930(a) and 12 CFR 614.4925 to 614.4955. | A building in a flood hazard area needs flood insurance before the loan is made. | Ask the Loan Officer for evidence of a policy with the necessary coverage. |
| A disbursement needs the status "Consummated" or "Funded". | Money goes out only after the consummation. | Ask the Closer to consummate the loans. |
| A release by the user who authorized the disbursement. The rule is "Disbursement (G-06)". | One person must not control the money alone. | Ask the Funding Releaser to release it. |
| "Another Administrator must approve." | Two users control each change of a parameter. | Ask the second Administrator. |

## What you cannot do in this role

| Role | You cannot | The role that does it |
| --- | --- | --- |
| Each of the five roles | Create an application or enter its parties and credit requests. | Loan Officer, Customer Service Representative |
| Each of the five roles | Set the pricing, mark an application complete or charge a fee. | Loan Officer |
| Each of the five roles | Order a valuation. | Loan Officer, Customer Service Representative |
| Each of the five roles | Send a notice or record its receipt. | Loan Officer, Customer Service Representative, Compliance Specialist |
| Each of the five roles | Record the answer of the applicant to a commitment or a counteroffer. | Loan Officer, Customer Service Representative |
| Each of the five roles | Approve a compensating control. | Compliance Specialist |
| Approver | Write the credit narrative. | Credit Analyst |
| Approver | Close or book a loan. | Closer |
| Closer | Record a decision or approve an override. | Approver; a Compliance Specialist also approves an override |
| Closer | Authorize or release a disbursement. | Funding Authorizer, Funding Releaser |
| Funding Authorizer | Release a disbursement. | Funding Releaser |
| Funding Releaser | Authorize a disbursement or change its payee. | Funding Authorizer |
| Funding Authorizer, Funding Releaser | Consummate or book a loan. | Closer |
| Administrator | Record a decision. | Credit Analyst, Approver |
| Administrator | Close, book or fund a loan. | Closer, Funding Authorizer, Funding Releaser |
| Approver, Closer, Funding Authorizer, Funding Releaser | Change a parameter or the demonstration clock, or run the daily job. | Administrator |

## Words

The [glossary](../glossary.md) gives the meaning of each term.
