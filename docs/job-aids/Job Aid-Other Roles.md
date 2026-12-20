# Job aid: Other Roles

## Your work in this role

This job aid is for the Approver, the Closer, the Funding Authorizer, the Funding Releaser and the Administrator.
These roles approve, close and fund a loan, and they keep the demonstration in order.
It gives one task for each act that a tester of another role needs.

The data is fictional. Nothing here is legal advice.

## Before you start

1. Start the product as [Run the demonstration with Docker](../run-with-docker.md) tells you.
2. Wait until your browser shows the start page.

Each task names its user. To change the user, click **Sign out** at the top of the page. <!-- check_terms: ignore the name of a button -->
The start page opens. Then click **Start as** with the name of the user.
Do this each time a step says **Start as**.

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
A [Loan Officer](Job%20Aid-Loan%20Officer.md) or a
[Customer Service Representative](Job%20Aid-Customer%20Service%20Rep.md) does it.

1. Click **Start as Olivia Oakridge** on the start page.
2. Click **Applications**.
3. Click **A-2027-0013**.
4. Click **Open the decision screen**.

![The decision screen of the Loan Officer](images/other-roles/05-commitment.png)

5. Click **The applicant accepted the commitment**.

Result: the status is "Closing preparation".

## Close a loan

Do this task when an application has the status "Closing preparation".
The user is the Closer, Corin Cedar.

First, read the check before closing.

1. Click **Start as Corin Cedar** on the start page.
2. Click **Applications**.
3. Click **A-2027-0017**.
4. Click **Closing**.
5. Read the part "Gate before consummation". Each line gives what is missing, the rule and the citation.

For each credit request, click **Review disclosures and tolerance**.
Read the tolerance calculation and the refund still due. A provisional calculation needs review at settlement.
Click **Preview the Closing Disclosure** to read its content and cash-to-close comparison.
The preview has the disclosure content, not the official layout.
Return to the disclosure page and select a delivery method. Click **Send the Closing Disclosure** when ready.
Ask a Loan Officer to record refund and corrected disclosure evidence on the notices page when applicable.
Return to the closing page to continue this task.

![The closing page with the check before closing](images/other-roles/06-closing-check.png)

Next, record the executed terms. These are the terms of the documents that the parties signed.

6. Compare each field under **Executed** with the signed documents. The fields start with the approved values.
7. Click **Record the executed terms**.

Result: the page shows "The executed terms were recorded." and "The executed terms equal the approved terms."

![The recorded executed terms](images/other-roles/07-executed-terms.png)

Now try to consummate.

8. Click **Consummate the loans**.

Result: the page shows "The gate does not permit this act now." and one line for each open point.

![A gate stops the consummation](images/other-roles/08-consummation-stopped.png)

9. Click **Booking**.
10. Read the text. It says that a Closer must consummate the loans first.

Last, consummate a loan that has one open point. The Loan Officer, Oscar Orchard, records the condition first.

11. Click **Start as Oscar Orchard** on the start page.
12. Click **Applications**.
13. Click **A-2027-0015**.
14. In **Completed form for this building**, select the standard form for **Rural home loan, 204,000.00 USD — Building 1 — 88 Switchgrass Ln, Kelley, IA**. The demonstration supplies a fictional form linked to this building.
15. Click **Record the flood determination**.
16. Confirm the page says "The flood determination was recorded for this building."
17. Click **Start as Corin Cedar** on the start page.
18. Click **Applications**.
19. Click **A-2027-0015**.
20. Click **Closing**.
21. Click **Consummate the loans**.

Result: the page shows "The loans were consummated."

![The closing page after the consummation](images/other-roles/09-consummated.png)

## Authorize a disbursement

Do this task after the consummation of a loan.
The user is the Funding Authorizer, Fiona Fairbanks.

1. Click **Start as Fiona Fairbanks** on the start page.
2. Click **Applications**.
3. Click **A-2027-0017**.
4. Click **Disbursement**.

Result: the page says that a disbursement needs the status "Consummated" or "Funded".

![No disbursement before consummation](images/other-roles/10-authorize-stopped.png)

Next, authorize the disbursement of the loan that you consummated in the task above.

5. Click **Applications**.
6. Click **A-2027-0015**.
7. Click **Disbursement**.
8. Enter `204000.00` in **Amount**.
9. Enter "Three Rivers Title Co. (fictional)" in **Payee**.
10. Enter "Call back to a known number" in **Payee verification**.
11. Click **Authorize**.

Result: the page shows the disbursement and "Authorized by" with your name.

![An authorized disbursement](images/other-roles/11-disbursement-authorizer.png)

## Release a disbursement

Do this task when a disbursement is authorized and the money must go out.
The user is the Funding Releaser, Felix Fenwick.

1. Click **Start as Felix Fenwick** on the start page.
2. Click **Applications**.
3. Click **A-2027-0015**.
4. Click **Disbursement**.
5. Read the part "Gate before the release".

Result: two points are open. The lien position is not confirmed, and there is no hazard insurance.
One user cannot authorize and release the same disbursement (G-06).

![The gate before the release with two open points](images/other-roles/12-release-stopped.png)

The Loan Officer, Oscar Orchard, records the two missing items.

6. Click **Start as Oscar Orchard** on the start page.
7. Click **Applications**.
8. Click **A-2027-0015**.
9. Click **Lien record**.
10. Click **Edit the facts**.
11. Click **More fields**.
12. Select the check box **Lien position confirmed**.
13. Select **Observed by staff** in **Source**.
14. Click **Save**.
15. Click **Applications**.
16. Click **A-2027-0015**.
17. Click **Add: Insurance policy**.
18. Select **Hazard** in **Coverage type**.
19. Enter "Tallgrass Mutual Insurance (fictional)" in **Carrier**.
20. Enter `HO-5510924` in **Policy number**.
21. Enter `238000.00` in **Building coverage**.
22. Enter 2027-03-03 in **Effective date**.
23. Enter 2028-03-03 in **Expiry date**.
24. Enter "Demonstration Farm Credit, ACA, its successors and assigns" in **Mortgagee clause**.
25. Click **Save**.

Result: the page shows "The record was saved."

Now release the money.

26. Click **Start as Felix Fenwick** on the start page.
27. Click **Applications**.
28. Click **A-2027-0015**.
29. Click **Disbursement**.
30. Click **Release**.

Result: the page shows "Released by" with your name. Two different users authorized and released the money.

![A released disbursement](images/other-roles/13-disbursement-releaser.png)

## Book a loan

Do this task when a loan has the status "Funded".
The user is the Closer, Corin Cedar.

1. Click **Start as Corin Cedar** on the start page.
2. Click **Applications**.
3. Click **A-2027-0015**.
4. Click **Booking**.
5. Compare each field under **Booked** with the field under **Executed**.
6. Enter `1100` in **General ledger account of the loan**.
7. Select **RC-C 1.c.(2)(a)** in **Call Report category**.
8. Select **Residential real estate** in **CECL segment**.
9. Enter `50` in **Risk weight**.
10. Click **Book the loan**.

Result: the page shows "The loan was booked." and the link **Origination snapshot**.

![The booking page of a booked loan](images/other-roles/14-booking.png)

## Move the demonstration clock and run the daily job

Do this task when a test needs a later date.
The user is the Administrator, Adrian Aldridge.

1. Click **Start as Adrian Aldridge** on the start page.
2. Click **Applications**.
3. Click **A-2027-0026**.
4. Read the table "Internal warnings (not legal deadlines)". The warning "Deliver or mail Loan Estimate" is "Open".

![The deadlines before the daily job](images/other-roles/15-deadline-before.png)

5. Click **Administration**.
6. Read the part "Demonstration clock".

![The administration page](images/other-roles/16-administration.png)

7. Enter `1` in **Advance by days**.
8. Click **Advance the clock**.
9. Click **Run the daily job**.

Result: the page shows the day 2027-03-04 and a summary.
The summary counts "Missed legal deadlines" and "Missed internal warnings" apart.

![The summary of the daily job](images/other-roles/17-daily-job.png)

10. Click **Applications**.
11. Click **A-2027-0026**.
12. Read the table "Internal warnings (not legal deadlines)" again.

Result: the warning "Deliver or mail Loan Estimate" now has the status "Missed".
The legal deadline with the same name has the date 2027-03-05 and stays "Open".

![The deadlines after the daily job](images/other-roles/18-deadline-after.png)

Last, set the clock back to the demonstration date.

13. Click **Administration**.
14. Enter 2027-03-03 in **Set the date**.
15. Click **Set the clock**.

Result: the part "Demonstration clock" shows 2027-03-03.
A status "Missed" does not change back. To get the first data again, reset the demonstration.

## Change a parameter with a second Administrator

Do this task when a regulation or a decision of the institution changes a value.
Two Administrators do it: Adrian Aldridge proposes, and Ainsley Ashgrove approves.

1. Click **Start as Adrian Aldridge** on the start page.
2. Click **Administration**.
3. Click **Parameters**.
4. Click **Flood notice lead days**.
5. Enter `12` in **New value**.
6. Enter 2027-04-01 in **Effective from**.
7. Enter "Decision of the board of 2027-03-01" in **Source (a citation or a decision of the institution)**.
8. Click **Propose**.

Result: the page shows "The change was proposed. A second administrator must approve it."
The row of the change says "Another Administrator must approve."

![A proposed change that waits for a second user](images/other-roles/19-parameter-proposed.png)

9. Click **Start as Ainsley Ashgrove** on the start page.
10. Click **Administration**.
11. Click **Parameters**.
12. Click **Flood notice lead days**.
13. Click **Approve**.

Result: the page shows "The change was approved." The new value applies from 2027-04-01.

![An approved change](images/other-roles/20-parameter-approved.png)

## Record an HVCRE reclassification

The Approver records the act after there is evidence of both substantial completion and enough cash
flow generated by the financed property to cover its debt service and expenses under the applicable
permanent-financing underwriting criteria. Prepare the exact credit request, booked loan, financed
property, and dated evidence for both conditions and the current exposure. Projections alone do not
establish property cash flow.

Open the loan's **Origination snapshot** from **Booking**. **HVCRE history** separates the recorded
classification at booking from any authorized later determination. The snapshot page is a read view. The
example below is a booked loan with no reclassification recorded.

![The separate HVCRE history on the snapshot page](images/other-roles/21-hvcre-history.png)

Use the [reclassification API](../api.md) as the Approver to record the decision. Rehearse with **CB-05**
from the repository root. Use an unused path for the fictional database.

```sh
python3 test-cases/run.py --only CB-05 --db /tmp/los-hvcre-rehearsal.sqlite3
```

The rehearsal reports one pass. It books the project in March at 150%, refuses an attempted June reclassification with
insufficient cash-flow evidence, then records EV-20 with May observations. The original snapshot
remains unchanged. The example's supported current 100% weight is specific to its documented ordinary
corporate exposure. Without a supported new risk-weight basis, the display must leave it unresolved.
If a later approved correction puts the classification in review, the earlier act remains in
history but its weight is no longer shown as current.
The product records evidence and the acting user. It does not verify the underlying documents.

## See the sample loan

The sample loan is application **A-2026-0002** of John Smith and Mary Smith.
They buy a farm with a home, and they ask for 425,000.00 USD.
Each new demonstration has this loan. The page `SAMPLE_LOAN.md` in the main folder of the repository tells its story.

Do this task to see the work of your role on one example. You change no data in this task.

### Approver

1. Start as Avery Ashford.
2. Click **Applications**.
3. Click **A-2026-0002**.
4. Click **Term real estate loan, 425,000.00 USD**.

Result: the record of the credit request shows the approved amount and the user who recorded it.

![The record of the credit request with the approved amount](images/sample-loan/17-approver-credit-request.png)

5. Click **Applications**.
6. Click **A-2026-0002**.
7. Click **Notices**.
8. Find the first row with the code "N-01" in the list **Sent notices**.
9. Click **Open** in that row.

Result: the page shows the notice of action taken as sent on 2027-03-01.

![The notice of action taken as sent](images/sample-loan/18-approver-notice-of-action.png)

### Closer

1. Start as Corin Cedar.
2. Click **Applications**.
3. Click **A-2026-0002**.
4. Click **Closing**.

Result: the closing check does not pass. The part "Flood" shows that the flood insurance is not in force.
The part "Determinations" shows the open HMDA question.

![The closing check of the sample loan](images/sample-loan/19-closer-closing-check.png)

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
