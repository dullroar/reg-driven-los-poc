# Job aid: Appraiser

## Your work in this role

You value the property that secures a loan.
You record the value and the facts that support it.
You are independent of the credit decision, so you do not see the amount of the credit, the pricing or the decision.
The data is fictional. Nothing here is legal advice.

## Before you start

You need the demonstration on your computer.
Double-click **Start LOS Demo** in the folder `launch`.
The browser opens the start page at `http://localhost:8000/start`.
If a person gave you another address, open that address.

In this job aid, you are Vera Valmont. Vera Valmont is the Appraiser of the demonstration.
The demonstration date is 2027-03-03.
The examples assume a new demonstration. To make one, double-click **Reset LOS Demo**.

## Start the product and choose your role

Do this task each time you start your work.

1. Open the start page.
2. Find the box **Appraiser**.
3. Click **Start as Vera Valmont**.

![The start page](images/appraiser/01-start.png)

Result: the home page shows "Welcome, Vera Valmont" and your role.
The list **Valuations to complete** shows each order that waits for you.

![The home page of the Appraiser](images/appraiser/02-home.png)

## Read the valuations to complete

Do this task to find your next work.

1. Click **Appraiser desk** at the top of the page.
2. Read the table **Valuations to complete**.
3. Read the property, the address, the order time and the name of the person who ordered.

Result: the table shows one order, for "Farm real estate".
The table **Complete valuations** shows your completed work with each value.

![The appraiser desk](images/appraiser/03-desk.png)

## Open one order

Do this task before you value a property.

1. Click **Record the value** in the row "Farm real estate".
2. Read the part **Order and property**.
3. If you cannot identify the property, ask the person in **Ordered by**.

Result: the order page shows the property, the address and the order.
The order asks for the value of this property.
The form **Record the value** is below the order.

A fact that nobody recorded shows "Not recorded".

![The order page](images/appraiser/04-order.png)

## Record the value and your credential

Do this task when your valuation work is complete.
Use the values below as an example.

1. Select **Appraisal (USPAP)** in **Kind**.
2. Enter `615000` in **Value (USD)**.
3. Select **As is** in **Value basis**.
4. Enter 2027-03-03 in **Effective date**.
5. Enter 2027-03-03 in **Report date**.
6. Select **Income** under **Approaches used**.
7. Select **Sales comparison** under **Approaches used**.
8. Enter "The property has no building." in **Reason for each approach that you did not use**.
9. Select **State certified** in **Credential**.
10. Enter `IA` in **Credential: abbreviation of the issuer, for example IA**.
11. Enter 2028-12-31 in **Credential expiry date**.
12. Select **No** under **Interior inspection**.

Result: the form holds your data. The product did not record it yet.
Your browser can show a date in another order, for example month, day and year.

![The form with the data](images/appraiser/05-result-form.png)

## Confirm your independence

Do this task to send your value to the lender.
First, see what the product does when a confirmation is missing.

1. Click **Record the value** with the two boxes under **Confirmations** empty.
2. Read the message at the top of the page.

Result: the product does not record the value. The message says:

> Confirm that you had no part in the credit decision and have no interest in the property (12 CFR 614.4255). Certify that no target value was given (12 CFR 614.4250(a)(7)).

The evaluator is you. The form keeps your data.

![The product stops the value with no confirmation](images/appraiser/06-confirmations-missing.png)

Now confirm and record. Make each confirmation only if it is true.

1. Select **I had no part in the credit decision. I have no interest in the property.**
2. Select **I certify that no target value was given to me (12 CFR 614.4250(a)(7)).**
3. Click **Record the value**.

Result: the page shows "The value was recorded."
The part **Value and facts** shows what you recorded. The page has no form now.

It also shows the issuer and the expiry date of your credential.

![The order page after the product recorded the value](images/appraiser/07-recorded.png)

## See the completed valuation in your list

Do this task to make sure that your work is complete.

1. Click **Back to the appraiser desk**.
2. Read the table **Complete valuations**.

Result: the table **Valuations to complete** says "You have no valuation to complete."
The table **Complete valuations** shows the farm property with the value 615,000.00 USD.
To read your facts again, click **Show the value** in its row.

![The appraiser desk with the completed valuation](images/appraiser/08-desk-complete.png)

## See what you cannot do

Do this task one time, to learn the limits of your role.

1. Click **Home**.
2. Read the links at the top of the page.

Result: the page has no link to the applications.
It has no amount of credit, no pricing and no decision.
You cannot open the credit request.

![The home page has no link to the applications](images/appraiser/09-home-limits.png)

## See the sample loan

The sample loan is application **A-2026-0002** of John Smith and Mary Smith.
They buy a farm with a home, and they ask for 425,000.00 USD.
Each new demonstration has this loan. The page `SAMPLE_LOAN.md` in the main folder of the repository tells its story.

Do this task to see the work of your role on one example. You change no data in this task.

1. Click **Appraiser desk** at the top of the page.
2. Find the two rows with the address "1234 Rural Route 2, Eldora, IA 50627" in the list **Complete valuations**.

Result: one row is the home site with a value of 325,000.00 USD. The other row is the farm land with a value of 265,000.00 USD.

![The appraiser desk with the two appraisals of the sample loan](images/sample-loan/09-appraiser-desk.png)

3. Click **Show the value** in the row of the farm land.

Result: the page shows the appraisal of 235 acres of farm land with no home.
The page does not show the amount of the credit, the pricing or the decision.

![The appraisal of the farm land](images/sample-loan/10-appraiser-value.png)

## What the product stops, and why

| What you do | What you see | Why | What to do next |
| --- | --- | --- | --- |
| You record a value and the first box under **Confirmations** is empty. | "Confirm that you had no part in the credit decision and have no interest in the property (12 CFR 614.4255)." | The person who values a property must be independent of the credit. | Select the box if the statement is true. If it is not true, do not value the property. Tell the person who ordered the valuation. |
| You record a value and the second box is empty. | "Certify that no target value was given (12 CFR 614.4250(a)(7))." | Nobody may tell you which value the lender wants. | Select the box if nobody gave you a target value. If a person gave you one, tell a Compliance Specialist. |
| You record a value and a necessary field is empty. | Your browser marks the field and does not send the form. | The product needs the kind, the value, the basis, the two dates and the credential. | Complete the field. Then click **Record the value** again. |
| You open the address of an application. | "Your role does not allow this page." The page names the roles that can open it. | The credit data could change your value. The certification of 12 CFR 614.4250(a)(7) depends on this limit. | Click **Go to the home page**. |

The product also shows only the orders that are for you.

## What you cannot do in this role

| You cannot | The role that does it |
| --- | --- |
| Create an application or enter its data. | Loan Officer, Customer Service Representative |
| Order a valuation. | Loan Officer, Customer Service Representative |
| Record an applicant estimate, a purchase price or an automated valuation model. | Loan Officer, Customer Service Representative |
| Price the credit. | Loan Officer |
| Analyse the credit and write the credit narrative. | Credit Analyst |
| Choose the valuation that the decision relies on. | Credit Analyst, Approver |
| Approve credit. | Approver |
| Send a notice to the applicant. | Loan Officer, Customer Service Representative, Compliance Specialist |
| Read the compliance dashboard. | Each role but the Appraiser |
| Close and book a loan. | Closer |
| Authorize a disbursement. | Funding Authorizer |
| Release the money of a disbursement. | Funding Releaser |
| Change users, parameters or the demonstration clock. | Administrator |

You also cannot change a value after you record it.
If a value is wrong, tell the person who ordered the valuation.

## Words

The [glossary](../glossary.md) gives the meaning of each term.
