# Job aid: Examiner

## Your work in this role

You audit the lender.
You choose applications and read the proof for each regime.
You follow each determination back to the facts and the regulation.
You read the records, and you change no data.
The data is fictional. Nothing here is legal advice.

## Before you start

You need the demonstration on your computer.
Double-click **Start LOS Demo** in the folder `launch`.
The browser opens the start page at `http://localhost:8000/start`.
If a person gave you another address, open that address.
Then use it in place of `http://localhost:8000` in this job aid.

In this job aid, you are Ezra Elmwood. Ezra Elmwood is the Examiner of the demonstration.
The demonstration date is 2027-03-03.
The examples assume a new demonstration. To make one, double-click **Reset LOS Demo**.

Some pages have no link in this version of the product.
For these pages, you type an address in the address bar of your browser.

## Start the product and choose your role

Do this task each time you start your work.

1. Open the start page.

![The start page](images/examiner/01-start.png)

2. Find the box **Examiner**.
3. Click **Start as Ezra Elmwood**.

Result: the home page shows "Welcome, Ezra Elmwood" and your role.
It lists each application with the mark "Out of compliance" or "Attention".

![The home page of the Examiner](images/examiner/02-home.png)

## Read the compliance dashboard and choose a sample

Do this task at the start of an examination.

1. Click **Compliance dashboard** at the top of the page.
2. Read the four marks above the table.
3. Read one line for each application, and one mark for each regime.
4. Read the part **Reasons** below the table.

![The compliance dashboard with the applications that have a problem](images/examiner/03-dashboard.png)

5. Click **All applications**.
6. Choose one booked loan. This job aid uses A-2027-0014.
7. Choose one denied application. This job aid uses A-2027-0018.
8. Choose one application that is out of compliance. This job aid uses A-2027-0016.

Result: you have a sample of three applications.
A-2027-0016 has the mark "Out of compliance" for Truth in Lending.

![The compliance dashboard with all applications](images/examiner/04-dashboard-all.png)

## Read the compliance records of the booked loan

Do this task to see the proof for a loan that the lender made.

1. Click **Applications** at the top of the page.
2. Enter `A-2027-0014` in **Application number or name**.
3. Click **Show**.
4. Click **A-2027-0014**.
5. Read the table of determinations: the rule, the outcome, the reason and the citation.
6. Read the legal deadlines: the date, the status and the citation.

![The application page of the booked loan](images/examiner/05-booked.png)

7. Click **Events**.
8. Read each line that starts with "Notice sent", "Notice received" or "Notice of action delivered".
   The line of the Loan Estimate starts with "Notice received".
9. Read the date, the time and the user of each notice.

Result: you see the determinations, the legal deadlines and the notices that went out.
For example, "Deliver or mail Loan Estimate (DL-01)" has the status "Met".

![The events of the booked loan](images/examiner/06-booked-events.png)

The compliance file puts these records on one page, in one part for each regime.
It also holds a copy of each sent notice.

10. Click **Back to the application**.
11. Click **Compliance file**.

![The compliance file of the booked loan](images/examiner/07-compliance-file.png)

The page **Notices** of an application also has the part "Sent notices".
That page has a link **Preview**. It only shows the text of a notice. It sends nothing and changes nothing.

## Follow one determination back to its facts and its requirement

Do this task to prove that an outcome is correct.

1. Click **Back to the application**. If you are on the application page, do not do this step.
2. Click **AR-05** in the line "HPML".
3. Read the outcome, the reason and the citation "12 CFR 1026.35(a)(1)".
4. Read **Facts that the rule read** and **Parameter versions**.
5. Read **Outcomes of other rules that this rule read**.

![The determination of the rule for higher-priced mortgage loans](images/examiner/08-determination.png)

6. Click **History** in the line "Rate spread".
7. Read the source of the fact, the time and the user.

![The history of one fact](images/examiner/09-fact-history.png)

8. Go back to the determination. Click **Lineage**.
9. Read the facts with their sources, and the parameters, on one page.

![The lineage page](images/examiner/10-lineage.png)

10. Click **AR-05** in the first heading.
11. Read **Rule text**. This is the requirement of the specification.
12. Open **Code and tests** to inspect the code and tests.

Result: the trace page shows the requirement AR-05. Code and tests are in a closed section until you open it.

The product does not show the text of the regulation.
To read it, search for the citation of step 3 on the official site `https://www.ecfr.gov`.
In "12 CFR 1026.35(a)(1)", 12 is the title, 1026 is the part and 35 is the section.
A citation with "U.S.C." is in the United States Code, not in the Code of Federal Regulations.

![The trace page of the requirement](images/examiner/11-trace.png)

## Read the denied application

Do this task to check an application that the lender denied.

1. Click **Applications** at the top of the page.
2. Enter `A-2027-0018` in **Application number or name**.
3. Click **Show**.
4. Click **A-2027-0018**.
5. Read the status "Denied" and the legal deadline for the notice of action (DL-08).

![The application page of the denied application](images/examiner/12-denied.png)

6. Click **Events**.
7. Read the time of "Credit decision made".
8. Read the time of "Notice of action delivered".

Result: the decision is on 2027-02-25 at 14:00.
The notice of action went out on 2027-02-25 at 16:00.

![The events of the denied application](images/examiner/13-denied-events.png)

To read the reasons and the copy of the notice of action, open the compliance file.

9. Click **Back to the application**.
10. Click **Compliance file**.

The part **Credit decision** shows each reason and the user who confirmed the reasons.
The notice is in the part for Regulation B, under **Sent notices**.

![The compliance file of the denied application](images/examiner/14-denied-file.png)

## Read the controls

Do this task to check who decided, and who asked to change an outcome.

1. Click **Compliance** at the top of the page.
2. Click **Overrides and exceptions**.
3. Read each line: the rule, the two outcomes, the reason and the users.

Result: the list shows three overrides and no underwriting exception.
"Approved by: Not recorded" shows that no second user approved the override.

![The overrides and underwriting exceptions](images/examiner/15-overrides.png)

Now check the separation of duties on the booked loan.

1. Click **Applications** at the top of the page.
2. Enter `A-2027-0014` in **Application number or name**.
3. Click **Show**.
4. Click **A-2027-0014**.
5. Click **Events**.
6. Compare the users of "Credit decision made", "Valuation completed" and "Funds disbursed".

Result: Avery Ashford decided, Vera Valmont valued the property and Felix Fenwick released the money.

![The users of the acts of the booked loan](images/examiner/16-booked-users.png)

The compliance file shows more. To open it, go to the application and click **Compliance file**.
The part **Credit decision** shows the delegated authority, the exceptions and the compensating controls.
The part **People** shows who ordered the valuation and who authorized the funds.

## Read the access log of the monitoring information

Do this task to see who used the monitoring information.

1. Click **Compliance** at the top of the page.
2. Find **A-2027-0014** in the table **Monitoring information**.
3. Click **Access log** in that line.
4. Read each line: the time, the user, the role, the action and "Allowed".

![The access log of the monitoring information](images/examiner/17-access-log.png)

5. Click **Back to the monitoring information**.

Result: the page shows the names of the parties and no value.
It says "Only a Compliance Specialist can read the values."

![The monitoring information with no values](images/examiner/18-no-values.png)

## See that your role changes nothing

Do this task one time, to learn the limits of your role.

1. Click **Applications** at the top of the page.
2. Enter `A-2027-0016` in **Application number or name**.
3. Click **Show**.
4. Click **A-2027-0016**.
5. Read the sentences that start with "Only".
6. Find the legal deadlines with the status "Missed".

![An open application with no act](images/examiner/19-no-acts.png)

7. Click **AR-03** in the line "Regulation Z coverage".
8. Read the part **Request an override**.

![A determination with no act to request an override](images/examiner/20-no-override.png)

9. Click **Back to the application**.
10. Click **Notices**, read the first sentence, then click **Back to the application**.
11. Click **Tasks**, read the first sentence, then click **Back to the application**.
12. Click **Fees**.

Result: no page has a button that changes the application.
Each page says that your role cannot do the act, or names the role that can.

## See the sample loan

The sample loan is application **A-2026-0002** of John Smith and Mary Smith.
They buy a farm with a home, and they ask for 425,000.00 USD.
Each new demonstration has this loan. The page `SAMPLE_LOAN.md` in the main folder of the repository tells its story.

Do this task to see the work of your role on one example. You change no data in this task.

1. Click **Applications**.
2. Type `A-2026-0002` in the field **Application number or name**.
3. Click **Show**.
4. Click **A-2026-0002**.
5. Click **Events**.

Result: the page shows each event of the loan and the user who did it. The newest event is first.

![The events of the sample loan](images/sample-loan/14-examiner-events.png)

6. Click **Back to the application**.
7. Click the first **AR-16** in the table "Determinations".

Result: the outcome of the flood rule for the home site is "Designated loan".
Flood insurance of 240,000.00 USD or more must be in force before the loan is made.

![The flood determination of the sample loan](images/sample-loan/15-examiner-flood.png)

8. Click **Lineage**.

Result: the page shows each fact that the rule read, its source, and the user who recorded it.

![The lineage of the flood determination](images/sample-loan/16-examiner-lineage.png)

## What the product stops, and why

You are the Examiner, and the role of the Examiner only reads.
Thus the product shows a sentence in place of each act.
These sentences show no citation.

| What you want to do | What you see | Why | What to do next |
| --- | --- | --- | --- |
| Do an intake act on an application. | "Only a Loan Officer or a Customer Service Representative can do the intake acts." | An examiner must not change the records of the lender. | Tell the Loan Officer of the application. |
| Set the pricing. | "Only a Loan Officer can set the pricing." | Same cause. | Tell the Loan Officer. |
| Open the decision screen. | "Only a Credit Analyst or an Approver can open the decision screen." | The decision belongs to the lender. | Read the compliance file. |
| Request an override. | "Your role cannot request an override." | An override changes an outcome. | Tell a Compliance Specialist. |
| Read the page of a determination of an application with a final status. | "The application has a final status. You cannot request an override." | A booked or denied application is a closed record. | Read the records as they are. |
| Send a notice. | "Your role cannot send a notice." | The lender sends notices. | Write the missing notice in your report. |
| Close a task. | "Your role cannot close a task." | A task is work of the staff. | Tell the staff of the lender. |
| Charge a fee. | "Only a Loan Officer can charge a fee." | Same cause as an intake act. | Tell the Loan Officer. |
| Read the values of the monitoring information. | "Only a Compliance Specialist can read the values." | The institution keeps these values apart from the credit work. | Use the access log. Ask a Compliance Specialist for a summary. |
| Change an application with a final status. | "This application has a final status. No act can change it." | A booked or denied application is a closed record. | Read the records as they are. |

## Reconcile original booked principal by activity

Open **Reports**, then **Original booked principal by activity**. The activity and principal are from
the loan's saved booking record. **Unclassified** is included in the total. In this demonstration,
$315,000 is classified as farm activity and $186,000 is unclassified, for $501,000 total. This is not
today's outstanding balance or a Call Report.

![The examiner's read-only classification report](images/examiner/21-classification.png)

## What you cannot do in this role

| You cannot | The role that does it |
| --- | --- |
| Create an application or enter its data. | Loan Officer, Customer Service Representative |
| Order a valuation. | Loan Officer, Customer Service Representative |
| Value a property as an appraiser. | Appraiser |
| Price the credit or charge a fee. | Loan Officer |
| Analyse the credit and write the credit narrative. | Credit Analyst |
| Approve credit. | Approver |
| Send a notice to the applicant. | Loan Officer, Customer Service Representative, Compliance Specialist |
| Request an override or close a task. | Each staff role but the Appraiser |
| Approve an override. | Approver, Compliance Specialist |
| Read the values of the monitoring information. | Compliance Specialist |
| Record the monitoring information. | Loan Officer, Customer Service Representative, Compliance Specialist |
| Close and book a loan. | Closer |
| Authorize a disbursement. | Funding Authorizer |
| Release the money of a disbursement. | Funding Releaser |
| Change users, parameters or the demonstration clock. | Administrator |

## Words

The [glossary](../glossary.md) gives the meaning of each term.
