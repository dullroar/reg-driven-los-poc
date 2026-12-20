# Job aid: Compliance Specialist

## Your work in this role

You monitor the compliance of the lender in each regime.
You find which applications are out of compliance, why, and what must happen.
You approve an override that another user asked for.
You record monitoring information, keep the HMDA register and read the reports.

The data is fictional. Nothing here is legal advice.

## Before you start

1. Start the product as [Run the demonstration with Docker](../run-with-docker.md) tells you.
2. Wait until your browser shows the start page.

In this job aid, you are Colette Compton. The demonstration date is 2027-03-03.

Do the tasks in order, because some tasks change the data. To start again, reset the demonstration.

## Start the product and choose your role

Do this task at the start of your work.

1. Open the start page.

![The start page](images/compliance-specialist/01-start.png)

2. Click **Start as Colette Compton**.

Result: the home page shows "Welcome, Colette Compton".
It lists the applications with the mark "Out of compliance" or "Attention".

![The home page of the Compliance Specialist](images/compliance-specialist/02-home.png)

## Read the compliance dashboard

Do this task each day to find the applications that need work.

1. Click **Compliance dashboard**.
2. Read the four marks at the top of the page.

| Mark | Shape | Meaning |
| --- | --- | --- |
| Out of compliance | Red square | A duty of the regime is not met. For example, a legal deadline is missed. |
| Attention | Yellow triangle | A person must look. For example, a fact is missing or an override waits. |
| In compliance | Green circle | The product finds no problem in the regime. |
| Does not apply | Grey dash | The rules of the regime do not apply to the application. |

3. Read one row for each application and one column for each regime.

![The compliance dashboard](images/compliance-specialist/03-dashboard.png)

4. Click **All applications** to include the applications with no problem.
5. Click **Applications with a problem** to show only the applications that need work.

Result: the page shows the table and, below it, the part "Reasons".
Above the table, each mark shows the number of applications in the list.

## Read why an application is out of compliance

Do this task for each red square on the dashboard.

1. Find the row of **A-2027-0010** on the dashboard.
2. Click the first **Out of compliance** in that row.
3. Read each reason. Each reason names a rule and a citation.

Result: the page shows that legal deadlines for the notice of action are missed.

![The reasons on the compliance dashboard](images/compliance-specialist/04-reasons.png)

4. If you need the text of a rule, click its ID, for example **DL-18**. Then go back in your browser.
5. Click **A-2027-0010**.
6. Click **AR-06** in the part "Determinations".
7. Read the "Rule outcome", the text under "Why" and the "Citations".
8. Read "Missing facts" and the table "Facts that the rule read".
9. If you need the older values of a fact, click **History** in its row.

Result: the determination shows the facts, the parameter versions and the citations.
Here, the gross revenue of the prior fiscal year is missing.

![A determination with its facts and citations](images/compliance-specialist/05-determination.png)

10. Ask the Loan Officer to get the missing fact, or to do the missing act.

A missed legal deadline stays missed. A late notice does not change the mark.

## Open the compliance file of one application and print it

Do this task when an examiner or a manager needs the proof for one application.

1. Click **Compliance dashboard**.
2. Click **A-2027-0016**.

![The application page](images/compliance-specialist/06-application.png)

3. Click **Compliance file**.
4. Read each regime: its mark, reasons, determinations, overrides, legal deadlines and sent notices.

For an application with an applicable Regulation X duty, read its trigger and any evidence of provision. For an applicable military lending disclosure, read the exact recipient and credit request. A preview is not evidence. A staff attestation does not prove that the product independently verified the document or that a fictional bureau indicator qualifies for statutory safe harbor.

![The compliance file](images/compliance-specialist/07-compliance-file.png)

5. Click **Lineage** in a row to read the source of each fact.

![The lineage of one determination](images/compliance-specialist/08-lineage.png)

6. Go back in your browser.
7. Use the print command of your browser.

Result: the printed pages show the compliance file of the application.
The compliance file never shows the values of the monitoring information.

## Approve an override that another user asked for

Do this task when the dashboard says that an override waits for approval.

1. Click **Compliance dashboard**.
2. Click **A-2027-0025**.
3. Click **AR-11** in the part "Determinations".
4. Read the part "Override": the new outcome, the reason and the user who asked.
5. Examine the evidence before you approve.
6. Enter `Compliance policy` in **Authority**.
7. Click **Approve the override**.

Result: the screen shows "The override was approved." and "Outcome after the override".

![An approved override](images/compliance-specialist/09-override-approved.png)

You cannot approve an override that you asked for. To see this, do these steps.

8. Click **Compliance dashboard**.
9. Click **A-2027-0016**.
10. Click **AR-05**.
11. Select **HPML** in **New outcome**.
12. Enter your reason in **Reason**.
13. Click **Request an override**.

Result: the screen shows "Another user must approve your override."

![You cannot approve your own override](images/compliance-specialist/10-own-override.png)

To refuse a pending override requested by another user, enter a **Reason for refusal** and click **Refuse the override**. The record shows who refused it, when and why. The original determination stays in effect.

## Record the monitoring information and read its access log

Do this task when a rule asks the lender to collect the monitoring information.

1. Click **Compliance**.
2. Find the row of **A-2027-0015** in the part "Monitoring information".
3. Click **Record** in that row.
4. Read "Must the lender ask?" and its basis. It must show "Yes".
5. Select **Dominic A. Ferreira-Lund** in **Party**. Examine this field each time.
6. Select how the lender asked in **Inquiry channel**, here **In person**.
7. Select **Yes** in **Applicant present** when the applicant was there. If not, select **No**.
8. Select the answers of the applicant, here **Female**, **Married**, **Not Hispanic or Latino** and **White**.

![The form of the monitoring information](images/compliance-specialist/11-monitoring-record.png)

9. Click **Record**.

Result: the screen shows "The monitoring information was recorded."

If you do not select the channel and the presence, the product stops and shows "Record the inquiry channel and presence for this applicant."

10. Click **Compliance**.
11. Click **Parties** in the row of **A-2027-0015**.
12. Click **Dominic A. Ferreira-Lund**.

Result: the page shows the values of the party. The product records this view.

![The monitoring information of one party](images/compliance-specialist/12-monitoring-values.png)

13. Click **Access log**.

Result: the log shows each record and each view, with the time, the user and the party.

![The access log](images/compliance-specialist/13-access-log.png)

The form gives the aggregate categories. It does not give the detailed categories of Regulation C.
The product refuses a record with no answer.

## Keep the HMDA register

Do this task each quarter, within 30 calendar days after the end of the quarter (DL-31).

1. Click **Compliance**.
2. Click **HMDA register**.
3. Click **2027Q1**.
4. Click **Store register rows**.

Result: the screen shows "The register rows were stored." and the reportable final actions with stored rows. Storing rows does not lock the quarter or submit it.
Read the part "Validation problems". Click **Show** in a row to read its other fields.

![The HMDA register of a quarter](images/compliance-specialist/14-hmda-register.png)

Next, document an exclusion. Do this only when a credit request must not be on the register.
The entry here is for practice.

5. In **Document an exclusion**, select **Rural home loan, 139,000.00 USD** in **Credit request**. The **Record evidence of a stored row** section has a separate selector for documenting the actual row.
6. Enter the reason in **Reason**.
7. Select **Confirm the exclusion**.
8. Click **Document the exclusion**.

Result: the screen shows "The exclusion is documented." The row is not on the register.

![The register after an exclusion](images/compliance-specialist/15-hmda-exclusion.png)

Next, try to lock the quarter.

9. Select **Confirm the lock**.
10. Click **Lock the register**.

Result: the screen shows "A gate stops this act." It names the application to correct.

![A gate stops the lock](images/compliance-specialist/16-hmda-lock-stopped.png)

Now read the quarters and the register data file.

11. Click **Choose another quarter, or download the register data file**.
12. Click **Download the register data file** if you need a copy. When filing fields or edits need review, the download is marked **DRAFT**. The demo can record an acknowledgment from an external submission. It cannot submit a register or start the annual filing duty automatically.

![The quarters and the register data file](images/compliance-specialist/17-hmda-download.png)

Now lock a quarter that has no open problem.

13. Enter `2026Q4` in **Another quarter, for example 2026Q4**.
14. Click **Show the register**.
15. Select **Confirm the lock**.
16. Click **Lock the register**.

Result: the screen shows "The register is locked." You cannot change a locked quarter.

![A locked quarter](images/compliance-specialist/18-hmda-locked.png)

## Read the other reports

Do this task before a board meeting, an examination or the end of a reporting period.

1. Click **Compliance**.
2. Read the table "Reports of each regime": the receiver, the report and the date.

![The reports page](images/compliance-specialist/19-reports.png)

3. Click **Young, beginning and small farmers**.
4. Read the count and the amount for each flag. To change the period, use **From**, **To** and **Show**.

![The report on young, beginning and small farmers](images/compliance-specialist/20-ybs.png)

5. Click **Compliance**.
6. Click **Overrides and exceptions**.
7. Read each override. "Approved by: Not recorded" means that the override waits.

![The report of overrides and exceptions](images/compliance-specialist/21-overrides.png)

8. Click **Compliance**.
9. Click **Report to the board**.

Result: the report shows the overrides, the underwriting exceptions and the compensating controls.

![The report to the board](images/compliance-specialist/22-board.png)

10. Click **Compliance**.
11. Click **Retention**.

Result: the report lists the records that are past their disposal date. It deletes nothing.

![The retention report](images/compliance-specialist/23-retention.png)

## See how a change of a regulation enters the product

Do this task when a regulation changes a number, for example a limit or a count of days.

An Administrator proposes the new value. A second Administrator approves it.
You read the value and you give the Administrator the source of the change.

1. Click **Compliance**. Then click **Read the parameters and their sources**.
2. Click **Flood notice lead days**.

Result: the page shows each version, its source and "Only an Administrator can propose a change."

![A parameter as the Compliance Specialist sees it](images/compliance-specialist/24-parameter.png)

In the demonstration, you can also act as the two Administrators.

3. Click **Sign out**. <!-- check_terms: ignore the name of a button -->
4. Click **Start as Adrian Aldridge**.
5. Click **Administration**. The Administrator has no link **Compliance**.
6. Click **Parameters**.
7. Click **Flood notice lead days**.
8. Enter `12` in **New value**.
9. Enter 2027-04-01 in **Effective from**.
10. Enter the source of the change in **Source (a citation or a decision of the institution)**.
    For practice, enter "Decision of the board of 2027-03-01".
11. Click **Propose**.

Result: the screen says that a second administrator must approve the change.

![A proposed change that waits for a second user](images/compliance-specialist/25-parameter-proposed.png)

12. Click **Sign out**. <!-- check_terms: ignore the name of a button -->
13. Click **Start as Ainsley Ashgrove**.
14. Click **Administration**, then **Parameters**, then **Flood notice lead days**.
15. Click **Approve**.

Result: the screen shows "The change was approved."

![An approved change](images/compliance-specialist/26-parameter-approved.png)

16. Click **Sign out**. <!-- check_terms: ignore the name of a button -->
17. Click **Start as Colette Compton**.

## See the sample loan

The sample loan is application **A-2026-0002** of John Smith and Mary Smith.
They buy a farm with a home, and they ask for 425,000.00 USD.
Each new demonstration has this loan. The page `SAMPLE_LOAN.md` in the main folder of the repository tells its story.

Do this task to see the work of your role on one example. You change no data in this task.

1. Click **Compliance dashboard**.
2. Find the row **A-2026-0002**.

Result: the row shows the compliance mark of each regulation for the sample loan.

![The compliance dashboard with the sample loan](images/sample-loan/11-compliance-dashboard.png)

3. Click **A-2026-0002**.
4. Click **AR-08** in the table "Determinations".

Result: the outcome of the HMDA rule is "Not determined". The part "Missing facts" names the fact "HMDA primary agricultural use".
The loan cannot close until a person records this fact.

![The HMDA determination that waits for a fact](images/sample-loan/12-compliance-hmda.png)

5. Click **Back to the application**.
6. Click **Compliance file**.

Result: the compliance file shows the determinations, the deadlines and the sent notices of each regulation.

![The compliance file of the sample loan](images/sample-loan/13-compliance-file.png)

## What the product stops, and why

| What you see | Why | What to do next |
| --- | --- | --- |
| "Another user must approve your override." The screen shows no citation. | Two users must agree to an override. | Ask an Approver or another Compliance Specialist to approve it. |
| "A gate stops this act." on the HMDA register. The citation is 12 CFR 1003.3; 12 CFR 1003.4; 12 CFR 1003.5. | The register cannot be locked when the determination "HMDA (AR-08)" is not on record. | Find the credit request. Ask for its missing facts. Then lock the quarter again. |
| "The quarter is locked. No change is possible." The screen shows no citation. | A locked register is the record of the quarter. | Make no change. Tell your manager if a row is wrong. |
| "No rule asks for this information now. The form is closed." The screen shows the basis. | The lender collects monitoring information only when a rule asks for it. | Do not collect the information. |
| "Only an Administrator can propose a change." The screen shows no citation. | The product keeps the change of a parameter apart from the compliance work. | Give the Administrator the new value, its date and its source. |
| "Another Administrator must approve." The screen shows no citation. | The user who proposes a change cannot approve it. | Ask a second Administrator to approve it. |
| "A gate does not pass with this outcome." | A determination is "Not determined" because a fact is missing. | Ask the Loan Officer to record the fact. |

## What you cannot do in this role

| Act | Role that does it |
| --- | --- |
| Create an application. Add a party, a credit request or a collateral. | Loan Officer, Customer Service Representative |
| Set the pricing, mark an application complete or charge a fee. | Loan Officer |
| Order a valuation. | Loan Officer, Customer Service Representative |
| Complete an appraisal. | Appraiser |
| Rely on a valuation. | Credit Analyst, Approver |
| Record a credit decision. | Credit Analyst, Approver |
| Record the answer of the applicant to a commitment or a counteroffer. | Loan Officer, Customer Service Representative |
| Close the loan and book it. | Closer |
| Authorize a disbursement. | Funding Authorizer |
| Release a disbursement. | Funding Releaser |
| Propose or approve a change of a parameter. | Administrator |

## Words

The [glossary](../glossary.md) gives the meaning of each term.
