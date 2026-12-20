# The sample loan

The sample loan is one application that each new demonstration holds: John and Mary Smith buy a farm with a home.
Use it as the example loan when you show the product or write a document.
All data is fictional. Nothing here is legal advice.

## The facts

| Fact | Value |
| --- | --- |
| Application number | `A-2026-0002` |
| Applicants | John Smith (born 1992-08-14) and Mary Smith. They apply together, and each signs the note. |
| Farm experience | They began to farm in 2023. Their gross cash farm income for 2026 is 185,000.00 USD. |
| Request | 425,000.00 USD, closed end, product "Term real estate loan" |
| Use of the money | 325,000.00 USD for the home and its site. 100,000.00 USD for the farm land. |
| Rate and term | 7.850 % fixed. 360 monthly payments of 3,074.18 USD. |
| Lien | First |
| Property | 240 acres at 1234 Rural Route 2, Eldora, Iowa. The home site has 5 acres and one home. The farm land has 235 acres. |
| Price and value | The contract price is 590,000.00 USD. The appraisals give 325,000.00 USD for the home site and 265,000.00 USD for the farm land. |
| Flood | Zone AE. The home is in a special flood hazard area. Its insurable value is 240,000.00 USD. |
| Lender | Demonstration Farm Credit, ACA |
| Staff | Olivia Oakridge is the Loan Officer. Cora Sorrel is the Customer Service Representative. |

## Where the facts come from

The facts come from the sample loan of the Compliance repository.
[The sample narrative](https://github.com/dullroar/compliance_poc/blob/master/sample_loan_narrative.md) is the compliance review of that loan.
It gives the outcome of each compliance regime, a sheet for the loan officer and the findings for an examiner.
The Compliance repository also has [a page for this loan](https://github.com/dullroar/compliance_poc/blob/master/SAMPLE_LOAN.md).

The narrative reviews the loan after it closed. This product shows the same loan before it closes.
The part [What differs from the narrative](#what-differs-from-the-narrative) lists each difference.

## Where the loan is on the demonstration date

The demonstration date is 2027-03-03. On that date the loan is approved and accepted, and it cannot close yet.

| Date | Event |
| --- | --- |
| 2026-12-30 | The Smiths apply in person. They do not have a property yet. |
| 2027-01-26 | The lender mails the notice of incompleteness. It names three missing items and gives 30 days. |
| 2027-02-22 | The Smiths supply the items and the purchase contract. The rate is set. The lender gives the Loan Estimate and orders two appraisals. |
| 2027-02-24 | The flood determination arrives. The application is complete, and underwriting starts. |
| 2027-02-26 | The appraiser records the two values. The Smiths get a copy of each appraisal. |
| 2027-03-01 | The Credit Analyst records the analysis. The Approver approves the loan. The notice of action goes out. |
| 2027-03-02 | The Smiths accept the commitment. The lender mails the two flood notices. |
| 2027-03-03 | The closing check does not pass. The flood insurance is not in force, and one HMDA fact is missing. |
| 2027-03-19 | The expected closing date. |

## How to open the loan

1. Start the demonstration. [Run the demonstration with Docker](docs/run-with-docker.md) gives the steps with Docker. With Python, run `uv run los demo`.
2. Choose a job role on the start page.
3. Click **Applications**.
4. Type `A-2026-0002` in the field **Application number or name**.
5. Click **Show**.
6. Click **A-2026-0002**.

The Appraiser has no list of applications. The Appraiser finds the loan on the page **Appraiser desk**.

## The loan in each job role

A tool made each image from the real screens. Each job aid has a part "See the sample loan" with the same steps.

### Customer Service Representative

Cora Sorrel took the application and sent the notice of incompleteness.
Her home page shows the loan with the notices that are due before closing.
Job aid: [Customer Service Representative](docs/job-aids/Job%20Aid-Customer%20Service%20Rep.md).

![The home page of the Customer Service Representative, with the sample loan](docs/job-aids/images/sample-loan/01-csr-home.png)

![The notices of the sample loan](docs/job-aids/images/sample-loan/02-csr-notices.png)

![The notice of incompleteness as sent](docs/job-aids/images/sample-loan/03-csr-incompleteness-notice.png)

### Loan Officer

Olivia Oakridge owns the application. The application page shows the two uses of the money, the two collateral records and each determination.
Job aid: [Loan Officer](docs/job-aids/Job%20Aid-Loan%20Officer.md).

![The application page of the sample loan](docs/job-aids/images/sample-loan/04-officer-application.png)

![The Loan Estimate as sent](docs/job-aids/images/sample-loan/05-officer-loan-estimate.png)

![The disclosures and the tolerance of the sample loan](docs/job-aids/images/sample-loan/06-officer-disclosures.png)

### Credit Analyst

Ulysses Underhill chose the appraisals that the decision relies on.
The young, beginning and small farmer rule reads the ages, the farm experience and the farm income.
Job aid: [Credit Analyst](docs/job-aids/Job%20Aid-Credit%20Analyst.md).

![The valuations of the home site](docs/job-aids/images/sample-loan/07-analyst-valuations.png)

![The determination of the young, beginning and small farmer rule](docs/job-aids/images/sample-loan/08-analyst-ybs.png)

### Appraiser

Vera Valmont valued the home site and the farm land. Her pages show the property and not the credit.
Job aid: [Appraiser](docs/job-aids/Job%20Aid-Appraiser.md).

![The appraiser desk with the two appraisals of the sample loan](docs/job-aids/images/sample-loan/09-appraiser-desk.png)

![The appraisal of the farm land](docs/job-aids/images/sample-loan/10-appraiser-value.png)

### Compliance Specialist

Colette Compton sees the compliance mark of each regulation for the loan.
The HMDA rule waits for one fact: the primary agricultural use of the home site.
Job aid: [Compliance Specialist](docs/job-aids/Job%20Aid-Compliance%20Specialist.md).

![The compliance dashboard with the sample loan](docs/job-aids/images/sample-loan/11-compliance-dashboard.png)

![The HMDA determination that waits for a fact](docs/job-aids/images/sample-loan/12-compliance-hmda.png)

![The compliance file of the sample loan](docs/job-aids/images/sample-loan/13-compliance-file.png)

### Examiner

Ezra Elmwood reads the records and changes nothing.
The lineage of the flood determination shows each fact, its source and the user who recorded it.
Job aid: [Examiner](docs/job-aids/Job%20Aid-Examiner.md).

![The events of the sample loan](docs/job-aids/images/sample-loan/14-examiner-events.png)

![The flood determination of the sample loan](docs/job-aids/images/sample-loan/15-examiner-flood.png)

![The lineage of the flood determination](docs/job-aids/images/sample-loan/16-examiner-lineage.png)

### Approver

Avery Ashford approved the loan on 2027-03-01. The record of the credit request shows the approved amount.
Job aid: [Other roles](docs/job-aids/Job%20Aid-Other%20Roles.md).

![The record of the credit request with the approved amount](docs/job-aids/images/sample-loan/17-approver-credit-request.png)

![The notice of action taken as sent](docs/job-aids/images/sample-loan/18-approver-notice-of-action.png)

### Closer

Corin Cedar cannot close the loan yet. The closing check names each open condition and the role that can clear it.
Job aid: [Other roles](docs/job-aids/Job%20Aid-Other%20Roles.md).

![The closing check of the sample loan](docs/job-aids/images/sample-loan/19-closer-closing-check.png)

## What differs from the narrative

| Fact | Narrative | This product | Why |
| --- | --- | --- | --- |
| Dates | 2024-03-15 to 2024-05-01 | 2026-12-30 to 2027-03-19 | The demonstration date is 2027-03-03. |
| Stage | Closed | Approved, before closing | Each job role has work to show on a loan that is not closed. |
| Place | Shelby County, Illinois | Hardin County, Iowa | The territory of the demonstration lender is in Iowa. |
| Collateral | One farm with a home | Two records: the home site and the farm land | The rules of this product read a home as a separate collateral record. |
| Annual percentage rate | 8.12, with a prime offer rate of 6.86 | The product calculates it. The prime offer rate is 6.520. | The rate tables differ. The loan is not a higher-priced mortgage loan in the two products. |
| Numbers | Case `TEST-2024-001`, loan `LN-2024-001` | Application `A-2026-0002` | Each product gives its own numbers. |
| Open questions | Findings for HMDA and three other regimes | One HMDA fact is missing, and conditions before closing are open | The narrative reviews a closed loan. This product stops the loan before it closes. |

## How to change the sample loan

- `data/demo/portfolio/20-sample-loan.json` holds the steps that make the loan. `data/demo/README.md` gives the form of this file.
- `tests/demo/test_sample_loan.py` proves the facts on this page. Change the test with the steps.
- `docs/job-aids/walks/sample-loan.json` is the walk that makes the images. `docs/job-aids/README.md` gives the form of a walk.
- Keep the first step of the loan in 2026. Then the number of each other application stays the same.

Make the images again after a change:

```bash
python3 scripts/dev.py run -- python tools/capture_screens.py --walk sample-loan
python3 scripts/dev.py run -- python tools/capture_screens.py --check
```
