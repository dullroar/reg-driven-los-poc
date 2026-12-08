# Job aid: Loan Officer

## Your work in this role

You own the relationship with the applicant.
Many Farm Credit institutions call this role Financial Services Officer (FSO).
You take applications, price the credit, order valuations and say when an application is complete.
You follow the legal deadlines, and you give the notices and disclosures to the applicant.
The data is fictional. Nothing here is legal advice.

## Before you start

You need the demonstration on your computer.
Double-click **Start LOS Demo** in the folder `launch`.
The browser opens the start page at `http://localhost:8000/start`.
If a person gave you another address, open that address.

In this job aid, you are Olivia Oakridge. Olivia Oakridge is a Loan Officer of the demonstration.
The demonstration date is 2027-03-03.
The examples assume a new demonstration. To make one, double-click **Reset LOS Demo**.
Do the tasks in the order of this job aid.

## Start the product and choose your role

Do this task each time you start your work.

1. Open the start page.

![The start page](images/loan-officer/01-start.png)

2. Click **Start as Olivia Oakridge**.

Result: the home page shows "Welcome, Olivia Oakridge" and "Your role: Loan Officer".

## Read your open applications and their compliance marks

Do this task at the start of each day.

1. Read the table **My open applications** on the home page.
2. Read the column **Compliance mark** first.
3. Read the columns **Next legal deadline** and **Open tasks**.

Result: the table shows each open application for which you are the Loan Officer.

| Mark | What it tells you |
| --- | --- |
| Out of compliance (red square) | A legal duty failed or is late. Open this application first. |
| Attention (yellow triangle) | A thing needs a person, for example a missing fact or a near date. |
| In compliance (green circle) | The product found no problem. |
| Does not apply (grey dash) | The rules of the regime do not apply. |

![The home page of the Loan Officer](images/loan-officer/02-home.png)

Now find your applications in the full list.

1. Click **Applications** at the top of the page.
2. Select the box **My applications**.
3. Click **Show**.

Result: the list shows only your applications, with the status, the amount and the next legal deadline.
To open an application, click its application number.

![The list of your applications](images/loan-officer/03-list.png)

## Take a new application for a consumer home loan

Do this task when a person asks for a loan to buy a home.
Use the values below as an example.

First, take the application.

1. Click **Take a new application** on the page **Applications**.
2. Select **In person** in **Channel**.
3. Click **Take the application**.

Result: the page shows "The application was taken." and the new application number A-2027-0028.

Next, add the party.

1. Click **Add a party**.
2. Select **Applicant** in **Role**.
3. Select **Primary** in **Liability**.
4. Select **Yes** in **Signs the note**.
5. Select **Individual** in **Party kind**.
6. Enter "Marisol T. Ashby" in **Legal name**.
7. Enter `900-11-2233` in **Tax ID**.
8. Select **SSN** in **Tax ID type**.
9. Enter 1988-05-14 in **Date of birth**.
10. Select **US citizen** in **Citizenship status**.

![The form for a party](images/loan-officer/04-party-form.png)

11. Click **Add the new party**.

Result: the page shows "The party was added."
Your browser can show a date in another order, for example month, day and year.

Next, add the credit request.
The amounts of the purposes must add up to the requested amount.

1. Click **Add a credit request**.
2. Enter `150000` in **Requested amount**.
3. Select **Closed end** in **Credit form**.
4. Select **Rural home loan** in **Product**.
5. Enter `360` in **Term in months**.
6. Select **Monthly** in **Payment frequency**.
7. Select `Purchase dwelling` in the first **Use of proceeds**.
8. Enter `150000` in the first **Amount**.
9. Select `Personal; family or household` in the first **Purpose class**.

![The form for a credit request](images/loan-officer/05-credit-request-form.png)

10. Click **Add the credit request**.

Result: the page shows "The credit request was added."

Last, add the collateral.

1. Click **Add a collateral**.
2. Select **Dwelling for 1 to 4 families** in **Collateral type**.
3. Leave **Address** empty. Read the known problem below.
4. Enter `IA` in **One of the United States**. This field is the postal abbreviation for the property.
5. Enter `19049` in **County FIPS code**.
6. Select **Yes** under **Has a structure**.
7. Enter `1` in **Residential units**.
8. Select **Site built** in **Construction method**.
9. Select **Yes** under **Attached to real property**.
10. Select **Principal residence** in **Occupancy**.
11. Enter `1` in **Lien position**.

![The form for a collateral](images/loan-officer/06-collateral-form.png)

12. Click **Add the collateral**.

Result: the page shows "The collateral was added."
The application page shows the party, the credit request and "Dwelling for 1 to 4 families, first lien".
The part **Open tasks** lists the facts that the rules still need.

You can leave **Address** empty. If you enter it, write it on one line: street, city, state and postal code. <!-- check_terms: ignore the state of an address -->

![The application page](images/loan-officer/07-application.png)

## Price the credit request and read what the rules decided

Do this task when you know the terms that you offer.
Continue on the application of the task above.

1. Click **Set the pricing**.
2. Enter `6.375` in **Note rate**.
3. Select **Fixed** in **Rate type**.
4. Enter 2027-03-03 in **Rate set date**.
5. Select **Actual over 365** in **Accrual basis**.

![The pricing form](images/loan-officer/08-pricing-form.png)

6. Click **Store the pricing**.

Result: the page shows "The pricing was stored. APR 6.375 %."
The part **Determinations** shows each rule, its outcome, the reason and the citation.
For example, the rule HPML (AR-05) has the outcome "Not HPML".

![The application page after the pricing](images/loan-officer/09-pricing-result.png)

Now read why one rule decided.

1. Click **AR-05** in the table of determinations.
2. Read the lines **Why** and **Citations**.
3. Read the table **Facts that the rule read**.

Result: the page shows the reason, the citation "12 CFR 1026.35(a)(1)" and each fact that the rule read.

![The page of one determination](images/loan-officer/10-determination.png)

## Give the Loan Estimate, record the intent to proceed, then charge a fee

Do this task for a consumer home loan, before you charge a fee.
Use the application A-2027-0026 of Oscar Orchard. Its Loan Estimate is not sent yet.
First, see what the product stops when the order is wrong.

1. Open the application A-2027-0026 from the page **Applications**. Do not select **My applications**.
2. Click **Fees**.
3. Select **Appraisal fee** in **Fee type**.
4. Enter `500` in **Amount (USD)**.
5. Click **Charge the fee**.

Result: the product charges no fee. The page shows "A gate stops this act." with two reasons.
The consumer did not receive the Loan Estimate, and did not give an intent to proceed.
The page names the rule G-01. Click **G-01** to read the rule.

![The fees page when the product stops a fee](images/loan-officer/11-fee-stopped.png)

Now give the Loan Estimate.

1. Click **Back to the application**.
2. Click **Notices**.
3. Find the row **Loan Estimate (summary sheet)**.
4. Select **Tobias N. Harkness** as the recipient.
5. Select **In person** as the method.

![The notices page](images/loan-officer/12-notices.png)

6. Click **Send** in that row.

Result: the page shows the sent notice, with its text, its method and its time.
The form to record the receipt is on this page of the sent notice.
To get back to this page later, click **Notices** on the application.
Then click **Open** in the part "Sent notices".

Next, record that the applicant received it.

1. Enter 2027-03-03 in **Received on**.
2. Enter "The applicant signed for the copy." in **Evidence of actual receipt**.
3. Select **Actual** in **Basis**.
4. Click **Record the receipt**.

Result: the page shows "The receipt was recorded."

![The sent Loan Estimate with its receipt](images/loan-officer/13-loan-estimate-received.png)

Then record the intent to proceed.

1. Open the application A-2027-0026 again.
2. Select **In person** in **Intent to proceed: method**.
3. Enter "Tobias N. Harkness" in **Who**.
4. Click **Record intent to proceed**.

Result: the page shows "The application is now Received."
![The application page after the intent to proceed](images/loan-officer/14-intent.png)

After the receipt and the intent, the rules permit a fee. Charge it.

5. Click **Fees**.
6. Select **Appraisal fee** in **Fee type**.
7. Enter `500` in **Amount (USD)**.
8. Click **Charge the fee**.

Result: the product charges the fee.

![The fees page after the fee](images/loan-officer/15-fee-charged.png)

## Order a valuation

Do this task when the loan needs a value of the property.
Use your new application A-2027-0028.

1. Open the application A-2027-0028.
2. Click **Valuations** in the line of the collateral.
3. Select **Prairie Benchmark Appraisal LLC** in **Evaluator**.
4. Click **Order**.

Result: the page shows "The valuation was ordered." and **Valuation 1**.
The Appraiser sees the order and records the value.
Do not tell the Appraiser which value you want.

**Kind** and **Completed** show "Not recorded" until the Appraiser records the value.

![The valuation page after the order](images/loan-officer/16-valuation.png)

## Mark the application complete

Do this task when you have each item that you need from the applicant.
After this, the Credit Analyst gets the application.
Use the application A-2027-0026.

1. Open the application A-2027-0026.
2. Make sure that the part **Open tasks** says "No open task."
3. Check the parties, the credit request, the collateral and the pricing yourself.
4. Click **Mark complete and start underwriting**.

Result: the page shows "The application is now Underwriting."

The product does not check that the application holds a party or a credit request. Step 3 is your check.

![The application page in underwriting](images/loan-officer/17-complete.png)

## Read the conditions before closing

Do this task before a closing, to learn what is still open.
Use the application A-2027-0017, which is in closing preparation.

1. Open the application A-2027-0017.
2. Find the part **Conditions before closing**.
3. Read each row with the status "Open".
4. Read the columns **Why** and **Citation** of that row.

Result: the table shows each condition, its status, the reason and the citation.

![The conditions before closing](images/loan-officer/18-conditions.png)

When you have the proof that a condition is met, record it.

The choices in **Condition that is met** use other words than the rows of the table.
Use the ID of the rule in the row to find the choice.

| Rule in the row | Choice in **Condition that is met** |
| --- | --- |
| DL-14a | The consumer waived the waiting period for a bona fide personal financial emergency |
| DL-17 | The HPML escrow account is established |
| DL-24 | Notice N-04 (effective interest rate disclosure) sent |
| DL-25 | Notice N-05 (right to request interest-rate review) sent | <!-- check_terms: ignore the words of the choice on the screen -->
| DL-26 | The flood hazard determination on the standard form is complete |
| DL-27 | Notice N-06 (special flood hazards) received by the borrower |
| DL-28 | Flood insurance is in force |
| DL-29 | Notice N-07 (flood escrow) sent |
| DL-30 | The risk-based pricing notice or credit score disclosure was sent |
| DL-33 | The territory notice or concurrence requirement is met |
| DL-34 | The lending limit check is done |

This example is for practice. It uses the open row of DL-28, for flood insurance.
In real work, record a condition only when you have the proof.

5. Select **Flood insurance is in force** in **Condition that is met**.
6. Enter `Practice entry: the policy is in the record.` in **Evidence of the condition**.
7. Click **Record the condition**.

Result: the page shows "The condition was recorded."

## Find why a field is on a form

Do this task when an applicant or a colleague asks why you collect a thing.
The example is the field **Has a structure**.

1. Open the application A-2027-0017.
2. Click **Add a collateral**.
3. Click **151** under the field **Has a structure**. The number is the requirement of the data.

Result: the page says why the field exists. It names the rules that read it: AR-02 and AR-16.

![The page that says why a field exists](images/loan-officer/19-why.png)

The part "Rules that read this fact, with their citations" gives a link to each rule and its citations.

Now go to the regulation.

1. Open the application A-2027-0017 again. You do not add a collateral.
2. Click **AR-16** in the table of determinations.

Result: the page shows the flood determination, its reason and its citations, for example "12 CFR 614.4930".

![The flood determination with its citations](images/loan-officer/20-flood-determination.png)

3. Click **AR-16** at the top of the page.

Result: the page shows the text of the requirement in the specification.

![The requirement of the specification](images/loan-officer/21-requirement.png)

## What the product stops, and why

| What you do | What you see | Why | What to do next |
| --- | --- | --- | --- |
| You charge a fee before the consumer receives the Loan Estimate. | "A gate stops this act." The reason names the Loan Estimate (EV-05) and the rule G-01. | The rules for the Loan Estimate permit only a credit report fee before then (12 CFR 1026.19(e)(1)(i)). | Send the Loan Estimate and record the receipt. |
| You charge a fee before the intent to proceed. | The reason names the intent to proceed (EV-06) and the rule G-01. | The consumer must first say that they want to continue (12 CFR 1026.19(e)(1)(i)). | Record the intent to proceed after the receipt. |
| You enter an address in another form for a collateral. | "Correct the marked field." | The product needs the parts of the address. | Write street, city, state and postal code, with commas. | <!-- check_terms: ignore the state of an address -->

The fees page shows no citation. The citation above is from the determination TRID (AR-04) of the application.

## What you cannot do in this role

| You cannot | The role that does it |
| --- | --- |
| Record the value of an appraisal. | Appraiser |
| Choose the valuation that the decision relies on. | Credit Analyst, Approver |
| Record the credit decision. | Credit Analyst, Approver |
| Approve an override of a rule. | Approver, Compliance Specialist |
| Approve a compensating control. | Compliance Specialist |
| Confirm the reasons of an adverse action. | Credit Analyst, Approver, Compliance Specialist |
| Record the decision of the review committee. | Approver |
| Record the executed terms, close and book a loan. | Closer |
| Authorize a disbursement. | Funding Authorizer |
| Release the money of a disbursement. | Funding Releaser |
| Change users, parameters or the demonstration clock. | Administrator |

## Words

The [glossary](../glossary.md) gives the meaning of each term.
