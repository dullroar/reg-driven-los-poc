# Demonstration tour: 20 minutes

This tour shows the main idea on the demonstration portfolio. Each stop says who you are, where to go and what to point at. The detail of the work of each role is in the [job aids](./job-aids/README.md).

All data is fictional. Nothing here is legal advice.

## Before you start

Start a new demonstration. Use one of these two ways:

- With Docker, see [run-with-docker.md](./run-with-docker.md). A reset gives new data.
- With one command, run `uv run los demo --reset` in the root of the repository.

Then open <http://127.0.0.1:8000/start>. The page header shows the demonstration date 2027-03-03. You do not set the clock.

The start page has one tile for each of six job roles, and buttons for the other users. To change the user, click **Sign out** and click another button.

The demonstration has applications in several stages, from an inquiry to a booked loan. These applications are in the tour:

| Application | What it shows |
| --- | --- |
| A-2027-0014 | A booked home loan with its records. |
| A-2027-0016 | A home loan that is out of compliance: the Loan Estimate was late. |
| A-2027-0017 | A loan in closing preparation, with open conditions before closing. |
| A-2027-0018 | A denied application. |
| A-2027-0026 | A home loan with no Loan Estimate yet. |
| A-2026-0002 | The sample loan: a farm with a home, approved, with the flood insurance open. [The sample loan](../SAMPLE_LOAN.md) shows it in each job role. |

## Stop 1: the work of one person (2 minutes)

**Start as** Olivia Oakridge (Loan Officer).

**Point at** the table **My open applications**: the compliance mark, the next legal deadline and the open tasks. A-2027-0016 shows "Out of compliance".

Job aid: [Loan Officer](./job-aids/Job%20Aid-Loan%20Officer.md).

## Stop 2: the compliance dashboard (2 minutes)

**Start as** Colette Compton (Compliance Specialist). **Click** **Compliance dashboard**.

**Point at**

- One row for each application and one mark for each regime.
- A mark is a shape, a colour and a text.
- The part **Reasons**: each red or yellow mark names its rule or deadline and its citation.

**Open** A-2027-0016, then **Compliance file**. This page puts the determinations, the deadlines, the sent notices and the decision of one application together. An examiner can print it.

Job aid: [Compliance Specialist](./job-aids/Job%20Aid-Compliance%20Specialist.md).

## Stop 3: from an outcome to the regulation (3 minutes)

**Start as** Ezra Elmwood (Examiner). **Open** A-2027-0014.

1. Click **AR-05** in the table of determinations.
2. Point at the outcome, the reason, the citation, the facts and the parameters.
3. Click **Lineage**.
4. Point at the source of each fact.
5. Click **AR-05** in the first heading.
6. Point at the rule text, the code and the tests.

This is the main idea of the project. A sentence of a regulation, a requirement, a fact, a rule, a test and a screen are linked. The AR-05 spread threshold shown here comes from a dated parameter.

**Point at** the sentence "This application has a final status." The Examiner reads and changes no data.

Job aid: [Examiner](./job-aids/Job%20Aid-Examiner.md).

## Stop 4: a gate stops a wrong act (3 minutes)

**Start as** Olivia Oakridge. **Open** A-2027-0026, then **Fees**. Select **Appraisal fee** and enter `500`. Set **What is this charge for?** to **Service** and enter `Appraisal`. Select **Unaffiliated third party**, **Yes** for required, **No** for shopping, and **Yes** for bona fide and best information. Enter `Fictional appraisal quote` as the basis. Click **Charge the fee**.

**Point at** the message "A gate stops this act." The consumer did not receive the Loan Estimate, and did not give an intent to proceed. The page names the rule G-01.

## Stop 5: the closing gate (2 minutes)

**Start as** Corin Cedar (Closer). **Open** A-2027-0017, then **Closing**.

**Point at** each open condition, with its rule and citation:

- the notice of the right to ask for an interest-rate review;
- the flood notice and the flood insurance;
- the Closing Disclosure waiting period.

The executed terms are also missing.

The demo can record delivery of the original appraisal copy. Entering a later clerical revision needs a separate valuation revision workflow.

Job aid: [Other roles](./job-aids/Job%20Aid-Other%20Roles.md).

## Stop 6: disclosure and tolerance correction (3 minutes)

**Start as** Ezra Elmwood (Examiner). **Open** A-2027-0014, then **Notices**. Open the sent Loan Estimate. Find **Projected Payments**.

Click **Disclosures and tolerance for this credit request** and find **Closing-cost tolerance**. Click **Open sent Closing Disclosure**. Find **Summaries of Transactions** and **Cash to Close**. The return link leads to the same credit request.

The disclosures present modeled content in a demo layout. The tolerance result uses the evidence on file. Some credit revisions still need review. An automated keyboard walk verified this stop at a viewport width of 1280 pixels. Staff usability testing is separate.

## Stop 7: a denial (2 minutes)

**Start as** Ezra Elmwood. **Open** A-2027-0018, then **Compliance file**.

**Point at** the part **Credit decision**: the specific reasons, and the user who confirmed them. Point at the sent notice of action in the part for Regulation B.

Job aid: [Credit Analyst](./job-aids/Job%20Aid-Credit%20Analyst.md).

## Stop 8: restricted data (1 minute)

**Start as** Ezra Elmwood. **Click** **Compliance**. In the table **Monitoring information**, find A-2027-0014 and click **Access log**.

**Point at** each entry: the time, the user, the role and the action. Go back to the monitoring information. The Examiner sees the names of the parties and no value (MI-2).

## Stop 9: paired independent second-line review (2 minutes)

**Start as** Ezra Elmwood (Examiner) or Olivia Oakridge (Loan Officer). **Open** A-2027-0014, then **Compliance file**. On the credit request row, click **Open independent review**.

**Point at**

- How the LOS connects to the separate [Compliance reviewer](https://github.com/dullroar/compliance_poc) using the same shared [RDD Foundation](https://github.com/dullroar/rdd-foundation) release of pinned authorities and lender policy decisions.
- **Two tailored views from one evidence snapshot:** Loan Officers see plain-language next actions; Examiners see rule findings, citations, cross-domain comparisons, and domain review states across all 18 regulatory domains plus the cross-domain policy audit.
- **Fail-safe when disconnected:** If the paired reviewer is not configured locally (see [GETTING_STARTED.md](../GETTING_STARTED.md#paired-independent-review)), the LOS remains usable and displays *"The independent review is unavailable. The record still needs review."*—never faking a green pass or substituting sample output.

## Stop 10: the same through the API (1 minute)

The screens use the same operations as the API. Open <http://127.0.0.1:8000/api/docs> to read each operation.

If you did not use Docker, you can also run one operation in a terminal, with no server:

```bash
uv run los api call gates.check --db var/demo.sqlite3 --user u-officer --path application_id=s01-app-1 --path gate_id=G-05
```

**Point at** the JSON: a list of reasons, each with its specification ID.

## Close (1 minute)

**Say** that the institution answers are working assumptions. Counsel review and staff testing remain open. The role selector has no authentication. Use fictional data only. Show the evidence and limits in [What this proves](./what-this-proves.md).

## If you want to run more

- Follow a [job aid](./job-aids/README.md) for one role, from the start to the end.
- Read the [walkthrough](./walkthrough/README.md).
- Move the clock and run the daily job. The job aid for the other roles shows how.
