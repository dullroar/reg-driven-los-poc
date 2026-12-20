# Job aid: Credit Analyst

## Your work in this role

You analyse each credit request that the scorecard does not score, and you write the credit narrative.
You record a decision when it is inside the limit of your delegated authority.
For a scored credit request, you read the score, the recommendation and its reason.
A decision that is over your limit goes to an Approver.

The data is fictional. Nothing here is legal advice.

## Before you start

1. Start the product as [Run the demonstration with Docker](../run-with-docker.md) tells you.
2. Wait until your browser shows the start page.

In this job aid, you are Ulysses Underhill. The demonstration date is 2027-03-03.

Do the tasks in order, because some tasks change the data. To start again, reset the demonstration.

## Start the product and choose your role

Do this task at the start of your work.

1. Open the start page.

![The start page](images/credit-analyst/01-start.png)

2. Click **Start as Ulysses Underhill**.

Result: the home page shows "Welcome, Ulysses Underhill" and the list "Applications to analyse".

![The home page of the Credit Analyst](images/credit-analyst/02-home.png)

## Read the applications to analyse

Do this task to choose your next work and to learn which rules apply.

1. Click **Home**.
2. Read the list "Applications to analyse". It includes applications that need credit analysis or review of a purpose analysis.
3. Click **A-2027-0021**.
4. Click **AR-06** in the part "Determinations".
5. Click **All determinations**.
6. Read the outcome of each rule and the text under "Why".

Result: the page shows the determinations of the application.
The outcome "Not determined" means that a fact is missing. A gate does not pass with this outcome.
On A-2027-0021, the rule AR-06 has this outcome. You do not record the missing fact.
Ask the Loan Officer or the Customer Service Representative of the application to record it.

![The determinations of an application](images/credit-analyst/03-determinations.png)

## Read a scored credit request

Do this task when the amount is inside the scorecard limit and each borrower has a score.

1. Click **Applications**.
2. Click **A-2027-0022**.
3. Click **Open the decision screen**.
4. Read the "Recommendation", the "Reason" and the "Lowest score" in the part "Scorecard".

![The decision screen with the scorecard](images/credit-analyst/04-scorecard.png)

5. Enter `3` in **Risk rating of the scored decision**.
6. Enter `871.05` in the first **Payment amount**.
7. Click **Decide as the scorecard recommends**.

Result: the screen shows "The scored decision was recorded."

![A recorded scored decision](images/credit-analyst/05-scored-decided.png)

The recommendation is not a decision. A person with delegated authority decides.

## Analyse a credit request that is not scored

On the decision screen, read **Ability to repay** for each credit request.
Review the documented conclusion, its basis, the factors and qualified mortgage status.

Do this task when the scorecard shows "Not scored" or "Send to a Credit Analyst".

First, read an example of the underwriting standards.

1. Click **Applications**.
2. Click **A-2027-0013**.
3. Click **Open the decision screen**.
4. Read the table "Underwriting standards". It shows each measured value, its threshold and "Met".

![The underwriting standards of an application](images/credit-analyst/06-standards.png)

Next, choose the valuation and write the credit narrative.

5. Click **Applications**.
6. Click **A-2027-0016**.
7. Click **Valuations**.
8. Read the evaluator, the kind, the value and the date of the valuation.
9. Read **Relied on: the decision relies on this valuation**. This valuation is already in use.

![The valuation page](images/credit-analyst/07-valuation.png)

10. Click **Back to the application A-2027-0016 Harriet V. Osgood**.
11. Click **Open the decision screen**.
12. Enter your analysis in **Text of the credit narrative**.
13. Click **Save the credit narrative**.

Result: the screen shows "The credit narrative was saved." and your text.

![The credit narrative](images/credit-analyst/08-narrative.png)

You can change the credit narrative until the decision. The decision keeps a copy of the text.

Last, record each underwriting standard.

14. Enter `ltv` in **Name of the standard**.
15. Enter `80` in **Measured value**.
16. Enter `85` in **Threshold of the standard**.
17. Select **Yes** in **Is the standard met?**
18. Click **Record the standard**.

Result: the screen shows "The standard was recorded."
For a standard that is not met, the screen also lets you add an exception.

![A recorded underwriting standard](images/credit-analyst/09-standard-recorded.png)

## Record a decision

Do this task when your analysis is complete and the check before the decision passes.

1. Click **Applications**.
2. Click **A-2027-0023**.
3. Click **Open the decision screen**.
4. Read the part "Check before the decision". It must show "The check passes now."
5. Enter your analysis in **Text of the credit narrative**.
6. Click **Save the credit narrative**.
7. Select **Approve** in **Decision**.
8. Enter `3` in **Risk rating**.
9. Click **Record the decision**. The screen shows that the approved terms miss the payment amount.
10. Enter `105105.00` in **Payment amount**.
11. Click **Record the decision**.

Result: the screen shows "The decision was recorded." and the part "Recorded decision".
That part shows who decided, the authority and the risk rating.

![A recorded approval](images/credit-analyst/10-approved.png)

Now see what the check before the decision stops.

12. Click **Applications**.
13. Click **A-2027-0020**.
14. Click **Open the decision screen**.
15. Read the part "Check before the decision".

Result: the part says that the farm real estate has no valuation that the decision relies on.

![The check before the decision names what is missing](images/credit-analyst/11-check-stops.png)

Last, see the rule of two duties.

16. Click **Applications**.
17. Click **A-2027-0016**.
18. Click **Open the decision screen**.
19. Select **Approve** in **Decision**.
20. Enter `3` in **Risk rating**.
21. Enter `1010.67` in **Payment amount**.
22. Click **Record the decision**.

Result: the screen says that you did both duties of "order valuation vs decide".
The decision is not recorded.

![The rule of two duties stops the decision](images/credit-analyst/12-two-duties.png)

The product counts your choice of a valuation as part of the order. Then another person must decide.

## Deny a credit request with specific reasons

Do this task when the credit request does not meet the standards of the institution.

1. Click **Applications**.
2. Click **A-2027-0025**.
3. Click **Open the decision screen**.
4. Select **Deny** in **Decision**.
5. Enter `7` in **Risk rating**.
6. Click **Record the decision**. The screen says that a denial needs one or more reasons.
7. Select **Repayment capacity** in **Reason 1**.
8. Click **Record the decision**.

Result: the status is "Denied". The check before the notice of action asks for a second person.

![A recorded denial and the check before the notice of action](images/credit-analyst/13-denied.png)

A person who did not make the decision must confirm the reasons. In the demonstration, do these steps.

9. Click **Sign out**. <!-- check_terms: ignore the name of a button -->
10. Click **Start as Una Underwood**.
11. Click **Applications**.
12. Click **A-2027-0025**.
13. Click **Open the decision screen**.
14. Click **Confirm the reasons for the decision**.
15. Click **Sign out**. <!-- check_terms: ignore the name of a button -->
16. Click **Start as Ulysses Underhill**.

Now read the content of the notice of action.

17. Click **Applications**.
18. Click **A-2027-0025**.
19. Click **Notices**.
20. Click the first **Preview** in the table.

Result: the preview shows the action, the principal reasons and the equal credit opportunity text.
It also shows the right to a review. The preview stores nothing and sends nothing.

![The preview of the notice of action](images/credit-analyst/14-notice.png)

A Loan Officer, a Customer Service Representative or a Compliance Specialist sends the notice.



## See the limit of your authority

Do this task when the amount or the risk rating can be over your limit.

Your limit is a total exposure of 1,000,000.00 USD and a risk rating of grade 8.
A higher grade number is a weaker credit. The total exposure includes the other credit of the borrower.

1. Click **Applications**.
2. Click **A-2027-0021**.
3. Click **Open the decision screen**.
4. Select **Approve** in **Decision**.
5. Enter `9` in **Risk rating**.
6. Click **Record the decision**.

Result: the screen says that you have no delegated authority for this exposure and risk rating.
The decision is not recorded.
The exposure in the message is the total exposure of the borrower, from the lending limit check.
It is not the requested amount of this credit request.

![A decision over the limit of your authority](images/credit-analyst/15-authority.png)

7. Ask an Approver to record the decision. Give the Approver the application number.

The product has no button that sends the application to an Approver.
The Approver opens the decision screen of the application.

## See the sample loan

The sample loan is application **A-2026-0002** of John Smith and Mary Smith.
They buy a farm with a home, and they ask for 425,000.00 USD.
Each new demonstration has this loan. The page `SAMPLE_LOAN.md` in the main folder of the repository tells its story.

Do this task to see the work of your role on one example. You change no data in this task.

1. Click **Applications**.
2. Click **A-2026-0002**.
3. Click **Valuations** in the line "Dwelling for 1 to 4 families, first lien".

Result: the page shows two valuations of the home site.
The decision relies on the appraisal of 325,000.00 USD. The price that the applicants pay is on record for the Loan Estimate.

![The valuations of the home site](images/sample-loan/07-analyst-valuations.png)

4. Click **Back to the application A-2026-0002 John Smith**.
5. Click **AR-14** in the table "Determinations".

Result: the outcome is "YBS". The page shows each fact that the rule read.
John Smith was born in 1992 and began to farm in 2023. The gross cash farm income of 2026 is 185,000.00 USD for the two applicants.

![The determination of the young, beginning and small farmer rule](images/sample-loan/08-analyst-ybs.png)

## What the product stops, and why

| What you see | Why | What to do next |
| --- | --- | --- |
| A collateral has no valuation that the decision relies on. The rule is "Credit decision (G-03)". The screen shows no citation. | The decision must rely on a value of each collateral. | Ask the Loan Officer to order the valuation. When it is complete, open **Valuations**. |
| A valuation needs an interior inspection. The citation is 12 CFR 614.4260; 12 CFR 614.4265. | The collateral rules ask for this inspection for a higher-priced mortgage loan. | Ask the Loan Officer to get a valuation with an interior inspection. |
| The loan is over the lending limit. The citation is 12 CFR 614.4350 to 614.4359. | The institution cannot lend more than the limit to one borrower and related parties. | Tell an Approver. Reduce the amount, or ask for an override. A second person decides on the override. |
| The approved terms miss a term, for example the payment amount. The screen shows no citation. | An approval must give each term. | Enter the term, then record the decision again. |
| A denial or a counteroffer needs one or more reasons. The screen shows no citation. | The notice of action must give the specific reasons. | Select a reason in **Reason 1**. Add more reasons if they apply. |
| You did both duties of a pair. The screen shows no citation. | One person must not do two duties that control each other (requirement IC-2). | Ask another person to decide. Or ask for a compensating control with **Ask for the control**. A Compliance Specialist approves it. |
| You have no delegated authority. The screen shows no citation. | Each decision needs a person with authority for the exposure and the risk rating. | Ask an Approver to record the decision. |
| No reviewer confirmed the reasons. The rule is "Sending an adverse action notice (G-04)". | A second person checks the reasons before the notice goes out. | Ask a person who did not decide to confirm the reasons. |

## What you cannot do in this role

| Act | Role that does it |
| --- | --- |
| Create an application. Add a party, a credit request or a collateral. | Loan Officer, Customer Service Representative |
| Get a credit report. | Loan Officer, Customer Service Representative |
| Set the pricing, mark an application complete or charge a fee. | Loan Officer |
| Order a valuation. | Loan Officer, Customer Service Representative |
| Complete an appraisal. | Appraiser |
| Send a notice or record its receipt. | Loan Officer, Customer Service Representative, Compliance Specialist |
| Record the answer of the applicant to a commitment or a counteroffer. | Loan Officer, Customer Service Representative |
| Approve an override of a determination. | Approver, Compliance Specialist |
| Approve a compensating control. | Compliance Specialist |
| Set the date of the review committee or record its decision. | Approver, Compliance Specialist |
| Close the loan and book it. | Closer |
| Authorize a disbursement. | Funding Authorizer |
| Release a disbursement. | Funding Releaser |

You also do not see the monitoring information. The product holds it apart from the credit decision.

## Words

The [glossary](../glossary.md) gives the meaning of each term.
