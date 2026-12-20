# Job aid: Customer Service Representative

## Your work in this role

You enter the data of each application and you make the documents.
You call the applicant for missing items and supporting documents.
You get credit reports, send notices and record their receipt.
You do not price a credit request and you do not decide.

The data is fictional. Nothing here is legal advice.

## Before you start

1. Start the product as [Run the demonstration with Docker](../run-with-docker.md) tells you.
2. Wait until your browser shows the start page.

In this job aid, you are Cora Sorrel. The demonstration date is 2027-03-03.

Do the tasks in order, because some tasks change the data. To start again, reset the demonstration.

## Start the product and choose your role

Do this task at the start of your work.

1. Open the start page.

![The start page](images/customer-service-rep/01-start.png)

2. Click **Start as Cora Sorrel**.

Result: the home page shows "Welcome, Cora Sorrel" and the list "Applications that wait for data or a notice".

![The home page of the Customer Service Representative](images/customer-service-rep/02-home.png)

## Read the applications that wait for data or a notice

Do this task to choose your next work.

1. Click **Home**.
2. Read the columns "Missing items", "Open tasks" and "Notices due". The order of the rows can change.
3. Click **A-2027-0012**.
4. Read the status. It is "Incomplete".
5. Click **Tasks**.

Result: the page shows each open task of the application, with the rule that made it.
Click **Close** only after you did the work of the task.

![The tasks page of an application](images/customer-service-rep/03-tasks.png)

## Enter a new application from a telephone call

Do this task when an applicant calls to ask for credit. Here, two persons apply together.

1. Click **Applications**.
2. Click **Take a new application**.
3. Select **Telephone** in **Channel**.

![The form for a new application](images/customer-service-rep/04-new-application.png)

4. Click **Take the application**.
5. Click **Add a party**.
6. Select **Applicant** in **Role**.
7. Select **Primary** in **Liability**.
8. Select **Yes** in **Signs the note**.
9. Select **Individual** in **Party kind**.
10. Enter `Marisol T. Penrose` in **Legal name**.
11. Enter `900-55-0745` in **Tax ID**.
12. Select **SSN** in **Tax ID type**.
13. Enter `1987-04-12` in **Date of birth**.
14. Select **US citizen** in **Citizenship status**.

![The form for a party](images/customer-service-rep/05-party-form.png)

15. Click **Add the new party**.

Now add the second party.

16. Click **Add a party**.
17. Select **Co-applicant** in **Role**.
18. Select **Primary** in **Liability**.
19. Select **Yes** in **Signs the note**.
20. Select **Individual** in **Party kind**.
21. Enter `Devin A. Penrose` in **Legal name**.
22. Enter `900-55-1698` in **Tax ID**.
23. Select **SSN** in **Tax ID type**.
24. Enter `1985-09-23` in **Date of birth**.
25. Select **US citizen** in **Citizenship status**.
26. Click **Add the new party**.

Now add the address of the applicant.

27. Click **Address** in the row of Marisol T. Penrose.
28. Select **Residence** in **Address type**.
29. Enter `44 Prairie Smoke Lane` in **Address line 1**.
30. Enter `Iowa Falls` in **City**.
31. Enter `IA` in **One of the United States**.
32. Enter `50126` in **Postal code**.
33. Enter `19083` in **County FIPS code**.
34. Click **Save**.

Now add the credit request.

35. Click **Add a credit request**.
36. Enter `180000.00` in **Requested amount**.
37. Select **Closed end** in **Credit form**.
38. Select **Rural home loan** in **Product**.
39. Enter `360` in **Term in months**.
40. Select **Monthly** in **Payment frequency**.
41. Select **Purchase dwelling** in the first **Use of proceeds**. <!-- check_ste: ignore the label of a choice -->
42. Enter `180000.00` in the first **Amount**.
43. Select **Personal; family or household** in the first **Purpose class**. <!-- check_ste: ignore the label of a choice -->

![The form for a credit request](images/customer-service-rep/06-credit-request-form.png)

44. Click **Add the credit request**.

Result: the screen shows "The credit request was added." The application has a number, A-2027-0029.
The page shows the two parties, the credit request, the open tasks and the legal deadlines.

45. Select **Marisol T. Penrose** in **Notice recipient of the application**.
46. Click **Record the notice recipient**.

Result: the screen shows "The notice recipient was recorded."

![The new application](images/customer-service-rep/07-application.png)

## Get a credit report and read the score

Do this task when you have a permissible purpose for a report of a person.

1. Click **Credit reports** in the row of Marisol T. Penrose on the new application.
2. Select **Credit transaction** in **Permissible purpose**.
3. Click **Get a credit report**.
4. Read the "Score" and the "Key factors" in the part "Reports on record".

Result: the screen shows "The credit report was received. The score is 745."
The bureau is "Dewey, Scorem & Howe Credit Bureau (fictional)". The range of the score is 300 to 850.

![The credit reports page with a score](images/customer-service-rep/08-credit-report.png)

The score is not a decision. Do not tell the applicant that the credit is approved or denied.

## Record a supporting document and ask for a verification

Do this task when the applicant sends a document, or when a fact needs proof.

1. Click **Applications**.
2. Click **A-2027-0029**.

3. Select **Tax return** in **Type of the supporting document**.
4. Enter `Marisol T. Penrose` in **Who gave the document**.
5. Click **Record the document**.

Result: the screen shows "The document was recorded."

6. Select **Financial statement** in **Document to ask for**.

![The documents and verification forms](images/customer-service-rep/09-documents.png)

7. Click **Ask for the verification**.

Result: the screen shows "The request for verification was recorded."

## Mark an application incomplete and send the notice of incompleteness

Do this task when you cannot continue because the applicant did not give some items.

1. Click **Applications**.
2. Click **A-2027-0027**.
3. Enter `Pay statements for the last two months` in **Missing items (one on each line)**.
4. Enter `Purchase agreement for the home` on a new line of the same field.
5. Click **Mark incomplete**.

Result: the screen shows "The application is now Incomplete."

![The application with the status Incomplete](images/customer-service-rep/10-incomplete.png)

6. Click **Notices**.
7. Click **Preview** in the row "Notice of incompleteness (N-02)".
8. Read the list of items and the time to answer.

![The preview of the notice of incompleteness](images/customer-service-rep/11-incompleteness-preview.png)

9. Click **Back to the notices**.
10. Select **Tobias R. Kettleman** in the recipient list of the same row.
11. Select **US mail** in the method list of the same row.
12. Click **Send** in the same row.

Result: the screen shows the sent notice, with its time, its method and its text.
It also shows "Respond by" with the last date for the answer.
Call the applicant and tell them which items you need.

![The sent notice of incompleteness](images/customer-service-rep/12-incompleteness-sent.png)

## Record that the missing items arrived

Do this task when the applicant gave each missing item.

1. Click **Applications**.
2. Click **A-2027-0027**.
3. Read the part "Missing items". Check that you have each item.

![The missing items on the application page](images/customer-service-rep/13-missing-items.png)

4. Click **Items supplied**.

Result: the screen shows "The application is now Received."

![The application after the items arrived](images/customer-service-rep/14-items-supplied.png)

## Preview and send a notice, and record its receipt

Do this task when a notice is due. Here, the Loan Estimate (DL-01) is due on 2027-03-05.

1. Click **Applications**.
2. Click **A-2027-0026**.
3. Click **Notices**.
4. Read the columns "Citation" and "Due".

![The notices page](images/customer-service-rep/15-notices.png)

5. Click **Preview** in the row "Loan Estimate (summary sheet) (N-08-LE)".
6. Read the text. The preview stores nothing and sends nothing.

Select the credit request before you preview or send the Loan Estimate.
The preview shows the disclosure content, not the official layout.
Click **Disclosures and tolerance for this credit request** to review the same credit request.
Read the tolerance status. Return to **Notices and refund evidence** to send the Loan Estimate.

![The preview of the Loan Estimate](images/customer-service-rep/16-loan-estimate-preview.png)

7. Click **Back to the notices**.
8. Select **Tobias N. Harkness** in the recipient list of the same row.
9. Select **In person** in the method list of the same row.
10. Click **Send** in the same row.
11. Enter `2027-03-03` in **Received on**.
12. Enter `The applicant signed for the copy at the office.` in **Evidence of actual receipt**.
13. Select **Actual** in **Basis**.
14. Click **Record the receipt**.

Result: the screen shows "The receipt was recorded." and the time in "Received at".

![The sent notice with its receipt](images/customer-service-rep/17-receipt.png)

To open a sent notice again, do these steps.

15. Click **Applications**.
16. Click **A-2027-0026**.
17. Click **Notices**.
18. Read the part "Sent notices". Click **Open** to read a notice or to record its receipt.

![The list of the sent notices](images/customer-service-rep/18-sent-notices.png)

## See what you cannot do: price a credit request

Do this task one time, to learn who sets the pricing.

1. Click **Applications**.
2. Click **A-2027-0029**.
3. Read the part "Pricing" of the credit request.

Result: the part shows "Not priced yet." and "Only a Loan Officer can set the pricing."
The page has no button to mark the application complete.

![The application page does not let you set the pricing](images/customer-service-rep/19-no-pricing.png)

## See the sample loan

The sample loan is application **A-2026-0002** of John Smith and Mary Smith.
They buy a farm with a home, and they ask for 425,000.00 USD.
Each new demonstration has this loan. The page `SAMPLE_LOAN.md` in the main folder of the repository tells its story.

Do this task to see the work of your role on one example. You change no data in this task.

1. Click **Home**.
2. Find **A-2026-0002** in the list **Applications that wait for data or a notice**.

![The home page of the Customer Service Representative, with the sample loan](images/sample-loan/01-csr-home.png)

Result: the row shows the status "Closing preparation" and the two notices that are due before closing.

3. Click **A-2026-0002**.
4. Click **Notices**.

Result: the list **Sent notices** shows each notice that the applicants got.
The first notice is the notice of incompleteness of 2027-01-26.

![The notices of the sample loan](images/sample-loan/02-csr-notices.png)

5. Click **Open** in the first row of the list **Sent notices**.

Result: the page shows the text of the notice as sent. The text names the three items that were missing.
The applicants supplied the items on 2027-02-22, three days before the end of the 30 days.

![The notice of incompleteness as sent](images/sample-loan/03-csr-incompleteness-notice.png)

## What the product stops, and why

| What you see | Why | What to do next |
| --- | --- | --- |
| "Only a Loan Officer can set the pricing." The screen shows no citation. | The Loan Officer owns the application and its terms. | Give the application number to the Loan Officer. |
| "The notice recipient of this application is" and a name. The screen shows no citation. | A notice must go to the notice recipient of the application. The notices page shows the citation of each notice. | Select that name in the recipient list. Then send the notice again. |
| "List the missing items." The screen shows no citation. | The notice of incompleteness (12 CFR 1002.9(c)(2)) must name the items. | Enter one item on each line. Then click **Mark incomplete**. |
| "Correct the marked field." and the sum of the purposes. The screen shows no citation. | The amounts of the purposes must be equal to the requested amount. | Correct the amounts. Then click **Add the credit request**. |
| The outcome "Not determined" and "A gate does not pass with this outcome." The rule is DT-1, the rule for an outcome that is not determined. | A fact is missing. The product then takes the most restrictive path. | Read the column "Why". Get the fact from the applicant and record it. |
| A legal entity has no link **Credit reports**. It has a link **Credit report** in the column **Add**. The screen shows no citation. | The credit bureau of the demonstration gives a report only for a person. The link opens the form "Record a report by hand". | If you have a report from another source, record it with that form. If not, ask the Loan Officer. |
| "This application has a final status. No act can change it." The screen shows no citation. | The application is closed. | Take a new application if the applicant asks for credit again. |

## What you cannot do in this role

| Act | Role that does it |
| --- | --- |
| Set the pricing of a credit request. | Loan Officer |
| Mark an application complete and start underwriting. | Loan Officer |
| Charge a fee or record a condition before closing. | Loan Officer |
| Write the credit narrative. | Credit Analyst |
| Record a credit decision. | Credit Analyst, Approver |
| Choose the valuation that the decision relies on. | Credit Analyst, Approver |
| Complete an appraisal. | Appraiser |
| Confirm the reasons for a decision. | Credit Analyst, Approver, Compliance Specialist |
| Approve an override of a determination. | Approver, Compliance Specialist |
| Approve a compensating control. | Compliance Specialist |
| Set the date of the review committee or record its decision. | Approver, Compliance Specialist |
| Close the loan and book it. | Closer |
| Authorize a disbursement. | Funding Authorizer |
| Release a disbursement. | Funding Releaser |
| Change users, parameters or delegated authority. | Administrator |

## Words

The [glossary](../glossary.md) gives the meaning of each term.
