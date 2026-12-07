# Decisions of plan role-pilot

The plan needs answers that the specification does not give. They are choices of the institution or of the owner. This file gives a working answer to each one. The owner approves this file when the owner merges the plan. To change an answer, edit this file before the loop starts.

Step `c01-roles` copies D-1 to D-5 into `docs/institution/decisions.md` and `decisions.csv` as P-13 to P-17.

Nothing here is legal advice.

## D-1: Job roles and system roles (becomes P-13)

A job role is the work of a person. A system role is the code that an operation checks.

| Job role | System role | Label on screens | Demonstration users |
| --- | --- | --- | --- |
| Financial Services Officer (FSO): owns the relationship with the customer | `loan_officer` | Loan Officer | `u-officer` Olivia Oakridge; `u-officer2` Oscar Orchard (new) |
| Customer Service Representative (CSR): enters the data, makes the documents, calls the customer for missing items | `customer_service_rep` (new) | Customer Service Representative | `u-csr` Cora Sorrel (new) |
| Credit Analyst: analyses the credit and writes the credit narrative | `underwriter` | Credit Analyst | `u-uw1`, `u-uw2` |
| Appraiser: values the property | `appraiser` (new) | Appraiser | `u-appraiser` Vera Valmont (new), linked to the evaluator party "Prairie Benchmark Appraisal LLC" (new) |
| Compliance Specialist: monitors compliance for the lender | `compliance` | Compliance Specialist | `u-comp` |
| Examiner: audits | `examiner` (new, reads only) | Examiner | `u-exam` Ezra Elmwood (new) |
| Approver | `approver` | Approver | `u-appr1`, `u-appr2` |
| Closer | `closer` | Closer | `u-closer` |
| Funding Authorizer | `funding_authorizer` | Funding Authorizer | `u-fauth` |
| Funding Releaser | `funding_releaser` | Funding Releaser | `u-frel` |
| Administrator | `administrator` | Administrator | `u-admin`, `u-admin2` |

Rules:

- The role codes that exist do not change. Only the labels change. The glossary says that many Farm Credit institutions call the loan officer a Financial Services Officer.
- The role `examiner` reads. Each operation that changes data refuses it. The one exception is the feedback operation of step `h02-feedback`.
- The role `examiner` does not read the values of the monitoring information. The specification gives them to "compliance reporting roles" only (MI-2). This is the more restrictive reading. The examiner reads the access log.
- The role `appraiser` reads the collateral, the property address and the valuation order. It does not read the amount of the credit request, the pricing or the decision. The reason is the certification that no target value was given (12 CFR 614.4250(a)(7)).

## D-2: Who may call which operation (part of P-13)

See `role-matrix.md` in this folder. The main rules:

- Each operation that changes data names its roles. No operation that changes data is open to each user.
- The roles of specification section 7.4 stay. The customer service representative is added to the acts of data entry and of notice delivery.
- Only the loan officer prices a credit request, marks an application complete and records a condition event. The loan officer owns the file.

## D-3: The credit bureau of the demonstration (becomes P-14)

- The product has no connection to a real consumer reporting agency. A simulator in the product gives the report.
- Name: **Dewey, Scorem & Howe Credit Bureau**. Address: `1 Algorithm Way, Nowhere, IA 50000`. Telephone: `515-555-0100`. Each one is a parameter. The name is fictional. Each screen and each notice that prints it adds "(fictional)".
- Score name: `DSH Score`, model version `1.0`. Range: 300 to 850, the same range as the scores of the three national agencies.
- The score comes from the tax ID of the party, so that a tester chooses the score. If the last three digits of the tax ID are a number from 300 to 850, that number is the score. If not, the score is `300 + (the last four digits as a number) modulo 551`. The same tax ID always gives the same score.
- The key factors come from a fixed table by score band: four factors for a score below 740, two for 740 or more.
- The simulator gives a report only for a party that is an individual with a tax ID. It refuses a legal entity.
- The user gives the permissible purpose. The report has the source `third_party`.

## D-4: The scored decision (becomes P-15)

The institution scores small loans. An analyst analyses each other loan.

| Parameter | Value | Meaning |
| --- | --- | --- |
| `scorecard_enabled` | `true` | The institution uses the scorecard. |
| `scorecard_max_amount` | `250000.00` | A credit request over this amount is not scored. |
| `scorecard_approve_min_score` | `720` | At or above: the scorecard recommends `approve`. |
| `scorecard_refer_min_score` | `660` | From this score to 719: the scorecard gives `refer`. Below it: `decline`. |

Rules:

- The scorecard gives a recommendation. It does not decide. A user with delegated authority records the decision (IC-1 does not change). The owner accepted this rule on 2026-12-07.
- A decision has a basis: `scored` or `judgmental`. A `scored` decision is equal to the recommendation, and each borrower who is an individual has a score. In each other case the basis is `judgmental`.
- The result `refer` sends the credit request to the analyst. The basis is then `judgmental`.
- A `scored` decision uses the credit report. Thus AR-17 and AR-18 read it as used.
- The reasons of a scored denial are the key factors of the score, as codes of `DenialReason`. "The applicant did not pass the score" is not a reason (specification section 3.11).
- A `judgmental` decision has a credit narrative: the text of the analyst that supports the decision (requirement 042). The decision screen and the compliance file show when the narrative is absent. The narrative is not a gate. The specification does not make it one.

## D-5: The compliance marks (becomes P-16)

A regime is a group of rules of one regulation. The dashboard shows one mark for each regime of each application.

| Mark | Shape and colour | Text | When |
| --- | --- | --- | --- |
| `out_of_compliance` | red square | Out of compliance | A legal deadline (class M) of the regime has the status `missed`. Or the application went past the milestone of a gate while a condition of the regime was not met. |
| `attention` | yellow triangle | Attention | No mark above applies, and one of these is true: a rule of the regime has no determination; its outcome is `indeterminate`; an open legal deadline of the regime is due in `deadline_warning_lead_days` days or less; an override of a rule of the regime waits for approval. |
| `in_compliance` | green circle | In compliance | The regime applies, and no mark above applies. |
| `not_applicable` | grey dash | Does not apply | The outcome of each rule of the regime says that the regime does not apply. |

Rules:

- The worst mark wins: red, then yellow, then green.
- An `indeterminate` outcome is never green and never "does not apply" (DT-1).
- Each mark has its reasons, with the rule or the deadline and the citation.
- A mark is a shape, a colour and a text. A person who cannot see colour reads the shape and the text.

The regimes:

| Regime ID | Label | Rules | Deadlines |
| --- | --- | --- | --- |
| `reg_z_trid` | Truth in Lending and TRID (Regulation Z) | AR-03, AR-04 | DL-01 to DL-07b |
| `hpml` | Higher-priced mortgage loan | AR-05 | DL-15, DL-16, DL-17 |
| `ecoa` | Equal credit opportunity (Regulation B) | AR-06, AR-07 | DL-08 to DL-14b |
| `hmda` | Home mortgage disclosure (Regulation C) | AR-08 | DL-31, DL-32 |
| `fcra` | Fair credit reporting | AR-17, AR-18 | DL-30 |
| `flood` | Flood insurance | AR-16 | DL-26 to DL-29 |
| `fca_borrower_rights` | FCA disclosure and borrower rights | AR-09 | DL-18 to DL-25 |
| `fca_eligibility` | Eligibility and scope of financing | AR-10, AR-11 | none |
| `territory` | Chartered territory | AR-12 | DL-33 |
| `collateral_evaluation` | Collateral evaluation | AR-13 | none |
| `lending_limit` | Lending limit | AR-15 | DL-34 |
| `ybs` | Young, beginning and small farmers | AR-14 | none |
| `hvcre` | High volatility commercial real estate | AR-19 | none |

AR-01 and AR-02 have no column. Each other rule reads them. When one of them is `indeterminate`, the rules that read it are `indeterminate` too.

Take the regulator of each regime from the specification. Where the specification does not name it, write "to verify" and name the regime in the issue file of step `e01-regime-status`.

## D-6: The demonstration date

After `los load`, the demonstration clock is `2027-03-03T09:00:00-06:00`. The seed data and the demonstration portfolio agree with that date. The administrator can change it.

## D-7: The container

- Image: `ghcr.io/dullroar/reg-driven-los-poc`. The owner publishes it. No agent pushes an image.
- The launcher binds the port to the computer of the tester only: `127.0.0.1:8000`. The product has no authentication, so it must not be open to a network.
- The data is in a named volume, so that the work of a tester stays after a restart. A second launcher removes the volume to start again.

## D-8: What this plan does not build

The purpose is a product that is simple and that proves the point: a working loan origination system can come from the regulations. This plan refuses each item that does not help a tester of one role, a compliance reader or a developer who reads the documents.

Not in this plan:

- A connection to a real credit bureau, flood vendor, document store or signature service.
- Authentication, single sign-on, branches, teams or an organization model past the assigned officer.
- A customer portal, electronic mail, text messages or a mobile layout.
- Loan servicing, the general ledger, the FCA Call Report, CECL.
- A pricing engine. The loan officer enters the rate.
- A workflow designer or a form designer.
- The regimes that the specification set aside (OI-10): OFAC, the SAFE Act and NMLS, RESPA, the Military Lending Act, the Servicemembers Civil Relief Act and state law. Step `g06-reader-documents` names them as limits.

Three steps are useful and not necessary. The owner can remove them before the start with no effect on the other steps: `e05-hmda-lar-file`, `h02-feedback`, `t09-entry-forms`. On 2026-12-07 the owner decided to keep the three steps.
