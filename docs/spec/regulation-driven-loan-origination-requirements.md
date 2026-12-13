# Loan origination requirements derived from regulatory obligations

> **Updated and expanded, December 4, 2026.** The first version (December 3) was a 225-item requirements inventory. This version corrects that inventory against the regulation text and adds a specification built on it: typed data definitions, applicability rules, a workflow state model, computable deadlines, hard-stop gates, notice content, a retention schedule, control tests and acceptance tests. Questions that need counsel or compliance are collected in [Part III](#part-iii-questions-for-counsel-and-compliance).
>
> **How it was produced:** an AI model (Claude) read the current regulation text and did the research, design and documentation. No business requirements interviews were held, and no lawyer or compliance officer has reviewed it. Every regulatory statement in Part II is marked as checked against the text, not checked, or left to institution policy.

**Scope:** A Farm Credit System direct lender originating agricultural, commercial and consumer loans, including residential mortgages.

**Organizing principle:** Rank requirements by their reuse across regulatory regimes and their importance as dependencies for subsequent business processes, rather than by the regulation that introduces them. Collect facts once, preserve their provenance, and derive the applicable regulatory classifications from those facts.

This is a regulation-driven set of logical business and data requirements, not a physical database design. Some fields are explicitly mandated; others are necessary to demonstrate compliance, determine applicability, calculate reportable values or support accounting and internal controls.

Not every requirement applies to every loan. Determining which requirements apply is itself a fundamental origination requirement. This document is not an exhaustive legal compliance checklist and not a legal opinion; mappings, citations, thresholds, exemptions and deadlines require validation before implementation or reliance.

## Contents

- [What changed in this version](#what-changed-in-this-version)
- [Part I: Requirements inventory](#part-i-requirements-inventory) (requirements 001–232 and 240–247)
- [Part II: Specification](#part-ii-specification) (sections 0–12)
- [Part III: Questions for counsel and compliance](#part-iii-questions-for-counsel-and-compliance)
- [Scope limitations](#scope-limitations)

## What changed in this version

**Revision 5 (2026-12-12).** The sibling audit and its follow-up plans prompted a review of 346 findings across 18 source regimes and their auditor. This revision records the verified LOS behavior and its evidence boundaries in the sections below. The source regimes are audit inputs; the LOS has its own 15-regime catalog. A missing fact, a conflict, an unrun check, an institution control and a proved legal breach are different results. No new legal conclusion follows from the number of checks. The issue files retain the unmodeled duties and questions for the institution and counsel. No existing requirement ID is retired by this revision. See `CHANGELOG.md` and `test-cases/results/cycle-10-summary.md` for the decisions and evidence.

**Revision 4 (2026-12-09).** It added requirements 226–232 and 240–247, rules AR-20 to AR-22, deadlines DL-35 to DL-41, notices N-14 to N-20, event EV-20 and acceptance cases AT-23 to AT-94. It specified bounded credit structure, RESPA, MLA, TRID and ability-to-repay paths.

### Earlier changes

**Added:** Part II (the specification) and Part III (questions for counsel and compliance).

**Corrected in Part I:** the rows below were changed after reading the regulation text. Rule and deadline identifiers (AR, DL) refer to Part II.

| Item | Finding | Effect |
|---|---|---|
| 071, 093 | FCA effective interest rate (EIR) disclosures apply to "all loans not subject to the Truth in Lending Act" (§ 617.7100(a)) **[V]** | EIR and TILA APR are alternatives per loan, not both. One rule (AR-09) chooses |
| 088 | Part 613 splits two things the first version merged: processing or marketing operations (§ 613.3010) and farm-related service businesses (§ 613.3020) **[V]** | Two eligibility classes with different tests and different data |
| 105–120 | Reg C excludes loans "used primarily for agricultural purposes" (§ 1003.3(c)(9)) and business-purpose loans unless home purchase, home improvement or refinancing (§ 1003.3(c)(10)) **[V]** | HMDA applies to a narrow slice of an FCS portfolio, mostly rural home loans |
| 105–120 | An FCS association is not a bank, savings association or credit union, so institutional coverage turns on the "for-profit mortgage-lending institution" test in § 1003.2(g)(2) **[V text; U as applied to FCS]** | Institution-level determination; see OI-01 |
| 081 | Quarterly HMDA reporting applies only to very large reporters (at least 60,000 covered loans and applications), within 60 days of quarter end (§ 1003.5(a)(1)(ii)) **[V]** | Configuration flag, almost certainly off |
| 079 | Three more clocks sit behind the 30-day request window: 15 days' advance notice of the review meeting, a decision within 30 days after the meeting, and 30-day steps for an independent collateral evaluation (§ 617.7310) **[V]** | Deadlines DL-20 to DL-23 |
| 137–150 | FCA's HVCRE definition also excludes loans originated for less than $500,000 and any loan made before January 1, 2025. The "community development" paragraph is reserved in FCA's text (§ 628.2) **[V]** | 141 narrows to the 1–4 family residential exclusion; two exclusions added |
| 121 | Monitoring information is required for credit "primarily for the purchase or refinancing of a dwelling occupied or to be occupied by the applicant as a principal residence, where the extension of credit will be secured by the dwelling" (§ 1002.13(a)(1)) **[V]** | Home improvement and home equity are out; applies regardless of HMDA status |
| 064, 065 | The appraisal-copy rule covers any application for credit "to be secured by a first lien on a dwelling" (§ 1002.14(a)(1)) **[V]**. It is not limited to consumer purpose | An agricultural loan with a first lien on the farmhouse is in scope |
| 014, 033 | "Dwelling" has three different definitions: Reg B § 1002.13 and § 1002.14 (1–4 units), Reg C (includes multifamily), Reg Z (1–4 units; principal dwelling tests) | Store structure facts; derive each regime's "dwelling" flag (AR-02) |

**Revision 1 (2026-12-04, after the build of the proof of concept).** The build found gaps in Part II. This revision closes each one. It adds, changes or removes no ID. `CHANGELOG.md` in this folder lists each change by issue.

- Section 0.3: new types `Int`, `Bool`, `Year`, `Decimal`, `Record`. A list is a `Record`. `Ref`, `Document` and `Communication` mean `Id`.
- Section 1: new parameter `institution_address`. Working values for the periods that the regulations leave open.
- Section 3: every type cell has its own type. New 3.14 lists the 46 attributes that the rules and gates read. `INSURANCE_POLICY` replaces the one `policy` record. 3.13 has tables with types, classes and requirement IDs. The ID attributes are keys, not facts.
- Section 4: code sets for every `Code` attribute that had none.
- Sections 6.2, 7.1, 7.2 and 8: event names, the observed holiday, and the readings that the engine and the notices use.
- Sections 3.11, 7.2 and AR-14: the source of `gross_cash_farm_income`, the act that meets a condition, and the underwriting results and exceptions.
- Part III: the working answers of the proof of concept. No question is closed. Counsel must confirm each one.

**Revision 2 (2026-12-04, after the acceptance, control and review steps).** It adds, changes or removes no ID. `CHANGELOG.md` lists each change by issue.

- Section 6.2: the stop of DL-08 is the send of EV-11, not EV-10.
- Section 7.2: new readings for DL-03, DL-07b, DL-08, DL-19, DL-20, DL-21, DL-23, DL-30 and for the clocks that have no stop evidence. The fallback of DL-19 to the send day is removed. The role of each condition act is in the new table 7.4.
- Section 7.3: G-03 splits into conditions for every decision and conditions for an offer. G-05 adds DL-30.
- Section 4: new party role `territory_notice_institution`. The class `similar_entity_participation` is not granted.
- Section 5: readings for AR-09, AR-10, AR-12, AR-14, AR-16, AR-17 and AR-18.
- Section 10: IC-2 says that a compensating control never lets one user authorize and release the same disbursement. IC-4 has a reading for locked register rows.
- Section 11: AT-14 sets the Given more exactly.
- Scope limitations: the list of requirements that a first release leaves out.

**Revision 3 (2026-12-08, after the build for a pilot by job role).** It adds, changes or removes no ID. `CHANGELOG.md` lists each change by issue.

- Section 3.7: new attributes `used_credit_report_id` and `used_credit_score_id`.
- Section 3.3: new attributes `application_number`, `assigned_officer_user_id` and `assigned_csr_user_id`. What an application must hold before a user marks it complete.
- Section 3.5: who cannot be the evaluator, when an appraisal or a valuation can be complete, and what an appraiser can see. The citation for independence is checked (§ 614.4255); the rule on what the appraiser sees is an institution choice that supports § 614.4250(a)(7).
- Section 3.6: how a credit report comes into the system, and the record of the reports that a decision and a pricing used.
- Section 3.9: a second user can refuse an override request.
- Sections 3.11 and 4: the scored path, `decision_basis`, `credit_narrative`, `credit_reports_used`, and a `DenialReason` code for each key factor.
- Section 4: what the HMDA register file does when a value is absent; the register must keep each field of the Filing Instructions Guide.
- Section 5: AR-14 scope is corrected in revision 4 below. AR-17 reads the record of the decision and the flags together.
- Section 7.2: one row for each duty that starts from a state; the status of rows at consummation; stop evidence for DL-14b and for DL-16 when the loan does not close; the DL-30 timing of the score disclosure; the days that "promptly" permits for DL-14; the status of rows after a denial or a withdrawal.
- Section 7.3: G-05 adds DL-33 and DL-34. G-07 asks for YBS flags only when AR-14 applies.
- Section 7.4: the full map of acts and roles, read-only access for an audit, and what an appraiser can read. The act that refuses an override. Choosing the relied-on valuation is part of the duty to order it.
- New section 7.5: compliance marks and regimes. Each citation links to an official public source.
- Section 8: the content of the risk-based pricing notice and of the credit score disclosure.
- Section 9: a record with no retention class has no disposal date until the institution sets a class and a period.
- Part III: working answers for OI-09 (HMDA register), OI-10 and OI-11.
- Section 1.2: new parameter `valuation_copy_prompt_days`.

## Proven by a reference implementation

This repository is a proof of concept. It implements bounded parts of Part II as software. A trace marker or catalog row does not prove every branch, calculation or delivery. Issue files record narrower implementation and evidence limits. It defers the Part I requirements listed below. The deferred IDs and the reason for each are in `docs/spec/deferred.csv`. The answers to the institution questions in Part III are working assumptions of the proof of concept. They are marked "adopted for the proof of concept; counsel to confirm". No lawyer has reviewed them or the specification.

## Part I: Requirements inventory

Requirements 001–232 and 240–247, grouped by how widely each is reused. IDs 233–239 are not assigned. Part II refers to these by number.

### A. Foundational requirements — highest priority

These are the shared business entities and attributes upon which much of the remaining regulatory compliance depends.

| ID | Required data or business capability | Regimes served | Required by |
|---|---|---|---|
| 001 | Unique application identifier | HMDA, ECOA, FCA, ICFR | Application receipt |
| 002 | Unique loan, commitment and note identifiers | FCA, CECL, ICFR, HMDA | Origination |
| 003 | Applicant legal name and identity | FACTA, TRID, ECOA, FCA | Intake |
| 004 | Applicant type: individual, partnership, corporation, trust, LLC, etc. | FCA, ECOA, HMDA, HVCRE | Intake |
| 005 | Party roles: applicant, co-applicant, primary obligor, guarantor, collateral owner | FCA, ECOA, HMDA, CECL | Before credit decision |
| 006 | Ownership interests and relationships between parties | FCA, HVCRE, YBS, lending limits | Before credit decision |
| 007 | Applicant address and contact information | FCA, ECOA, FACTA, TRID | Intake |
| 008 | Loan purpose, including multiple purposes and allocation of proceeds | FCA, HMDA, TRID, HPML, ECOA, HVCRE, CECL | Initial classification; finalized before approval |
| 009 | Agricultural, business, commercial or consumer purpose | FCA, HMDA, TRID, HPML, HVCRE | Initial classification |
| 010 | Requested credit amount | TRID, HMDA, ECOA, FCA | Application |
| 011 | Approved amount, commitment amount and final note amount | FCA, HMDA, ECOA, CECL, ICFR, TRID | Approval and closing |
| 012 | Collateral type: land, dwelling, commercial building, equipment, livestock, crops, etc. | FCA, HMDA, HPML, HVCRE, FZD, CECL | Initial classification; finalized before approval |
| 013 | Collateral physical location and property address | FCA, HMDA, TRID, FZD, HVCRE | As identified; before applicable disclosure or closing deadlines |
| 014 | Property use and occupancy, including principal residence | HMDA, HPML, TRID, VMI, HVCRE | Before applicable compliance determination |
| 015 | Lien position and security interest | FCA, HMDA, ECOA, HPML, HVCRE, CECL | Underwriting; confirmed at closing |
| 016 | Property and collateral values, valuation dates and methods | FCA, HMDA, TRID, HPML, HVCRE, CECL | Estimate at intake where required; verified before closing |
| 017 | Applicant income and revenue, by source | FCA, TRID, HMDA, ECOA, CECL, YBS | Intake and underwriting |
| 018 | Assets, liabilities, expenses and existing obligations | FCA, CECL, applicable Reg Z ability-to-repay requirements | Before credit decision |
| 019 | Repayment sources, including dependence on collateral sale or refinancing | FCA, HVCRE, CECL | Before credit decision |
| 020 | Credit history, credit scores and source of credit information | FACTA, HMDA, ECOA, FCA, CECL | Underwriting |
| 021 | Application, completion, decision, consummation and funding dates | HMDA, TRID, ECOA, HPML, FCA, CECL, ICFR | As each event occurs |
| 022 | Action taken: approved, denied, withdrawn, incomplete, approved but not accepted, originated | HMDA, ECOA, FCA | When action occurs |
| 023 | Specific reasons for denial or other adverse action | ECOA, HMDA, FCA, FCRA | At decision |
| 024 | Loan product, term, amortization, maturity and payment frequency | FCA, CECL, HMDA, TRID, HPML, ICFR | Underwriting through closing |
| 025 | Interest rate, rate type, index, margin and adjustment terms | FCA, HMDA, TRID, HPML, CECL, ICFR | Pricing through closing |
| 026 | Fees, points, charges, credits and third-party costs | TRID, HPML, HMDA, FCA, ICFR | Initial estimate through closing |
| 027 | Guarantees, insurance and other credit enhancements | FCA, CECL, HVCRE, FZD | Before approval or funding |
| 028 | Originating institution, branch, loan officer and approval authority | FCA, HMDA, ICFR, VMI | Throughout origination |
| 029 | Supporting documentation, source, effective date and verification status | All regimes | Throughout origination |
| 030 | Regulatory applicability, exemptions and documented rationale | All regimes | As soon as sufficient facts exist; re-evaluate when facts change |

**Primary regulatory foundations:**

- [HMDA — 12 CFR § 1003.4](https://www.consumerfinance.gov/rules-policy/regulations/1003/4/)
- [ECOA — 12 CFR § 1002.9](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/)
- [Regulation Z — 12 CFR § 1026.19](https://www.consumerfinance.gov/rules-policy/regulations/1026/19/)
- [FCA regulations — Parts 613, 614, 620, 621 and 628](https://www.fca.gov/laws-and-regulations/fca-regulations)
- [FCA collateral evaluation guidance](https://www.fca.gov/bank-oversight/guidance-faqs/collateral-evaluations)

Already, without soliciting a single discretionary business requirement, we have the beginnings of a party model, loan model, collateral model, financial information model, pricing model, document management system and origination workflow.

### B. Shared underwriting and classification requirements

These build upon the foundational data and drive credit analysis, regulatory applicability, capital treatment and financial reporting.

| ID | Required data or business capability | Regimes served | Required by |
|---|---|---|---|
| 031 | Open-end versus closed-end credit | HMDA, TRID, HPML, FCA, CECL | Application classification |
| 032 | Purchase, refinance, construction, improvement or operating credit | HMDA, TRID, VMI, HVCRE, FCA | Application classification |
| 033 | Dwelling type, construction method and number of units | HMDA, VMI, HPML, HVCRE, FCA | Underwriting |
| 034 | Manufactured housing and underlying land ownership | HMDA, FZD, FCA | Underwriting |
| 035 | Property state, county and census tract | HMDA, FCA, FZD | When property is identified; before applicable reporting |
| 036 | Existing liens and outstanding secured obligations | FCA, HPML, CECL, HVCRE | Underwriting |
| 037 | Loan-to-value and combined loan-to-value ratios | FCA, HMDA, HVCRE, CECL | Underwriting |
| 038 | Debt-to-income ratio, where applicable | HMDA, Reg Z, FCA | Underwriting |
| 039 | Debt-service coverage and repayment capacity | FCA, CECL | Underwriting |
| 040 | Borrower equity and capital contributions | FCA, HVCRE, CECL | Underwriting; verified before applicable advances |
| 041 | Industry, agricultural commodity and business activity classifications | FCA, CECL, concentration risk | Underwriting |
| 042 | Credit risk rating and supporting analysis | FCA, CECL, ICFR | Approval; updated as required |
| 043 | Probability of default and loss severity inputs, where methodology requires them | FCA, CECL | Initial loss measurement |
| 044 | Total borrower and related-party credit exposure | FCA, CECL, lending limits | Before approval |
| 045 | Lending limit calculation and available capacity | FCA, concentration risk | Before approval or extension |
| 046 | Policy exceptions, justification and approval | FCA, ICFR | Before affected transaction proceeds |
| 047 | Balloon payments, interest-only periods and negative amortization provisions | HMDA, TRID, HPML, FCA, CECL | Product selection and underwriting |
| 048 | Prepayment penalties and contractual prepayment provisions | HMDA, TRID, CECL | Pricing and closing |
| 049 | Rate-lock date and final pricing determination | HMDA, HPML, TRID | When rate is established |
| 050 | Annual percentage rate (APR) | HMDA, HPML, TRID | Applicable disclosures and closing |
| 051 | Average prime offer rate (APOR), reference date and source | HMDA, HPML | Applicable pricing determination |
| 052 | APR/APOR spread | HMDA, HPML | Pricing and closing |
| 053 | Appraiser qualifications and independence | FCA, HPML, Regulation Z | Before valuation engagement and acceptance |
| 054 | Appraisal delivery date and evidence of delivery | ECOA, HPML | Before applicable closing deadline |
| 055 | Joint-credit intent and authority to sign | ECOA, FCA, ICFR | Joint intent at application; signing authority before execution |

Primary sources: [FCA lending policies and underwriting standards, § 614.4150](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-D/section-614.4150); [HMDA, § 1003.4](https://www.consumerfinance.gov/rules-policy/regulations/1003/4/); [HPML, § 1026.35](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/); [Reg Z ability to repay, § 1026.43](https://www.consumerfinance.gov/rules-policy/regulations/1026/43/); [FCA risk identification guidance](https://www.fca.gov/bank-oversight/guidance-faqs/risk-identification).

### C. Origination workflow and regulatory deadlines

The regulations also provide substantial requirements for workflow orchestration, event management, document generation and delivery.

BD = business days; CD = calendar days. Business-day definitions vary by regulation and activity.

| ID | Required data, event or process | Regime | Deadline or trigger |
|---|---|---|---|
| 056 | Receipt of applicant name, income, SSN for credit report, property address, estimated property value and requested loan amount | TRID | Receipt of sixth element triggers TRID application |
| 057 | Loan Estimate generation and delivery | TRID | Within 3 BD of application; generally delivered or mailed at least 7 BD before consummation |
| 058 | Intent to proceed, including date and method | TRID | After receipt of Loan Estimate; before restricted fees are imposed |
| 059 | Application completeness determination | ECOA | During application processing |
| 060 | Notification of incomplete application | ECOA | Generally within 30 CD of receipt, subject to permitted alternatives |
| 061 | Notification of credit decision | ECOA | Generally within 30 CD of completed application |
| 062 | Adverse-action notice and supporting reasons | ECOA, FCRA, FCA | Applicable decision-notification deadline |
| 063 | Counteroffer, acceptance and expiration tracking | ECOA | Applicable 30/90 CD notification rules |
| 064 | Notice of right to receive appraisal copies | ECOA | Within 3 BD of an application for credit to be secured by a first lien on a dwelling, whatever the loan purpose |
| 065 | Copies of appraisals and written valuations | ECOA | Promptly upon completion or 3 BD before consummation/account opening, whichever is earlier, subject to permitted waivers |
| 066 | HPML appraisal-rights disclosure | HPML | Within 3 BD of covered application |
| 067 | HPML appraisal copies | HPML | At least 3 BD before consummation |
| 068 | Revised Loan Estimate and documented changed circumstances | TRID | Generally within 3 BD of receiving sufficient supporting information; subject to closing cutoffs |
| 069 | Closing Disclosure delivery and receipt | TRID | Received at least 3 BD before consummation |
| 070 | Corrected Closing Disclosure and new waiting period | TRID | New 3 BD period for specified APR, product or prepayment-penalty changes |
| 071 | Farm Credit effective-interest-rate, borrower-stock and interest-rate-review disclosures, for loans not subject to TILA | FCA | No later than loan closing |
| 072 | Flood hazard determination | FZD | Before making, increasing, extending or renewing a covered loan |
| 073 | Special flood hazard notification | FZD | Reasonable time before covered transaction completion |
| 074 | Required flood insurance coverage | FZD | In place before designated loan is made |
| 075 | HPML escrow account establishment | HPML | Before consummation, unless exempt |
| 076 | Risk-based pricing or applicable alternative disclosure | FACTA/FCRA | Applicable pre-consummation or account-opening deadline |
| 077 | Closing-cost tolerance calculations | TRID | At closing and during applicable cure period |
| 078 | Excess-charge refunds and corrected disclosures | TRID | Generally within 60 CD after consummation for tolerance violations |
| 079 | FCA credit review committee request and disposition | FCA | Written request within 30 days after the applicant receives the notice; 15 days' notice of the committee meeting; decision within 30 days after the meeting |
| 080 | HMDA loan/application register entry | HMDA | Within 30 CD after end of quarter of final action |
| 081 | HMDA annual submission | HMDA | March 1 following reporting year; quarterly reporting only for reporters with at least 60,000 covered loans and applications |
| 082 | Regulatory document retention and disposition | All applicable regimes | According to record type, governing rule and triggering event |

Primary sources: [TRID, § 1026.19](https://www.consumerfinance.gov/rules-policy/regulations/1026/19/); [ECOA, §§ 1002.9](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/), [1002.12](https://www.consumerfinance.gov/rules-policy/regulations/1002/12/) and [1002.14](https://www.consumerfinance.gov/rules-policy/regulations/1002/14/); [HPML, § 1026.35](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/); [FCA Part 617 — Borrower Rights](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-617); [FCA flood insurance regulations](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S).

### D. Farm Credit-specific eligibility and lending requirements

#### Eligibility, scope of financing and borrower rights

| ID | Required data or business capability | Source | Required by |
|---|---|---|---|
| 083 | Eligible borrower classification | Part 613 | Before extension of credit |
| 084 | Bona fide farmer or rancher determination | § 613.3000 | Eligibility determination |
| 085 | Full-time/part-time agricultural involvement | § 613.3005 | Eligibility determination |
| 086 | Agricultural and nonagricultural income breakdown | § 613.3005 | Eligibility determination, as needed |
| 087 | Permissible agricultural and nonagricultural financing purposes | Part 613 | Before approval |
| 088 | Processing or marketing eligibility (ownership, control, throughput) and farm-related service business eligibility (share of income) | §§ 613.3010, 613.3020 | Before approval |
| 089 | Rural housing eligibility and qualifying location | § 613.3030 | Before approval |
| 090 | Chartered territory and out-of-territory lending authority | § 614.4070 | Before extension of credit |
| 091 | Required borrower stock or participation certificates | Part 615, § 617.7130 | Before consummation |
| 092 | Stock purchase amount and at-risk disclosure | § 617.7130 | Before consummation |
| 093 | FCA effective interest rate (EIR), disclosed instead of the TILA APR on loans not subject to TILA | §§ 617.7100–7130 | No later than loan closing |
| 094 | Denial or reduction of loan request and review rights | §§ 617.7300–7315 | At adverse decision |

Sources: [FCA Part 613 — Eligibility and Scope of Financing](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-613); [FCA regulations](https://www.fca.gov/laws-and-regulations/fca-regulations); [FCA Part 617 — Borrower Rights](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-617).

#### Young, beginning and small farmers and ranchers (YBS)

| ID | Required data | Requirement | Required by |
|---|---|---|---|
| 095 | Qualifying borrower age or date of birth | Young: 35 years old or younger | Origination |
| 096 | Years of qualifying agricultural experience | Beginning: 10 years or less | Origination |
| 097 | Annual gross cash farm income | Small: less than $350,000 | Origination |
| 098 | Material ownership interests in borrower entities | Determine qualifying entity ownership | Origination |
| 099 | Primary obligor designation | Determine qualifying multi-obligor loans | Origination |
| 100 | Young farmer classification | Independently derived flag | Origination |
| 101 | Beginning farmer classification | Independently derived flag | Origination |
| 102 | Small farmer classification | Independently derived flag | Origination |
| 103 | YBS determination date and supporting evidence | Preserve original classification basis | Origination |
| 104 | Qualifying loan and commitment counts and amounts | YBS activity reporting | Reporting period |

Sources: FCA [§ 614.4165 and YBS program guidance](https://www.fca.gov/bank-oversight/young-beginning-and-small-farmer-lending), [YBS FAQs](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers), and [report definitions](https://www.fca.gov/bank-oversight/report-descriptions).

### E. Regime-specific additional requirements

These supplement the shared data rather than duplicate it.

#### HMDA — Home Mortgage Disclosure Act

Source: [12 CFR § 1003.4](https://www.consumerfinance.gov/rules-policy/regulations/1003/4/) and associated Regulation C appendices.

**Scope note:** Regulation C excludes loans used primarily for agricultural purposes, and loans made primarily for a business or commercial purpose unless they are home purchase, home improvement or refinancing loans (§ 1003.3(c)(9)–(10)). For a Farm Credit lender that leaves mostly rural home lending. Whether the institution is a HMDA reporter at all is question OI-01 in Part III.

| ID | Additional required data | Required by |
|---|---|---|
| 105 | Universal Loan Identifier (ULI), or permitted alternative | Applicable register entry |
| 106 | Preapproval request indicator | Application |
| 107 | Conventional, FHA, VA or other applicable loan type | Underwriting |
| 108 | Applicant and co-applicant ethnicity, race, sex and age | Applicable collection process |
| 109 | Demographic information collection method | Application |
| 110 | HOEPA status | Pricing/closing |
| 111 | Purchaser type | Sale, if applicable |
| 112 | Credit scoring model | Credit decision |
| 113 | Automated underwriting system and result | Credit decision |
| 114 | Mortgage loan originator NMLSR identifier | Applicable origination |
| 115 | Direct versus indirect application channel | Application |
| 116 | Initially payable to reporting institution indicator | Origination |
| 117 | Reverse mortgage indicator | Product classification |
| 118 | Multifamily affordable housing unit count | Underwriting |
| 119 | Specific disclosure-derived cost fields | Closing |
| 120 | Applicable HMDA exclusions, including agricultural-purpose and most business-purpose loans | Classification/reporting |

#### VMI — Voluntary Monitoring Information

Source: [Regulation B, § 1002.13](https://www.consumerfinance.gov/rules-policy/regulations/1002/13/).

| ID | Additional required data or process | Required by |
|---|---|---|
| 121 | Principal-residence purchase/refinance monitoring applicability | Application |
| 122 | Applicant ethnicity, race and sex | Covered application |
| 123 | Applicant marital status and age | Covered application |
| 124 | Applicant notification of voluntary furnishing | At information request |
| 125 | Applicant election not to furnish information | At information request |
| 126 | Visual observation/surname collection indicator, as applicable | Application |
| 127 | Protected information access and permitted-use controls | Throughout processing |

The applicant's provision of monitoring information may be voluntary; the lender's obligation to request it for covered transactions is not. Collection and permitted use must be distinguished, including when HMDA collection rules also apply.

#### HPML — Higher-Priced Mortgage Loans

Source: [12 CFR § 1026.35](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/).

| ID | Additional required data or process | Required by |
|---|---|---|
| 128 | Applicable conforming loan limit | Pricing classification |
| 129 | Applicable APR/APOR threshold | Pricing classification |
| 130 | HPML determination and exemption basis | Before closing |
| 131 | Escrow applicability and exemption basis | Before closing |
| 132 | Estimated property taxes and insurance obligations | Before escrow establishment |
| 133 | Seller acquisition date and acquisition price, where applicable | Before appraisal determination |
| 134 | Property resale price and elapsed ownership period | Before appraisal determination |
| 135 | Additional appraisal requirement or exemption | Before closing |
| 136 | Required interior-inspection evidence | Before appraisal acceptance |

#### HVCRE — High Volatility Commercial Real Estate

Sources: [12 CFR § 628.2](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-628/subpart-A/section-628.2) and [FCA HVCRE guidance](https://www.fca.gov/bank-oversight/guidance-faqs/risk-weighting-hvcre-exposures).

| ID | Additional required data or process | Required by |
|---|---|---|
| 137 | Acquisition, development and construction financing indicator | Underwriting |
| 138 | Real property development/improvement characteristics | Underwriting |
| 139 | Projected income, sale or refinancing dependency | Underwriting |
| 140 | Qualifying agricultural land exclusion | Classification |
| 141 | Qualifying one- to four-family residential exclusion | Classification |
| 142 | Existing income-producing property exclusion | Classification |
| 143 | Appraised as-completed property value or permitted alternative | Underwriting |
| 144 | Applicable regulatory LTV limit | Underwriting |
| 145 | Qualifying borrower-contributed capital amount and type | Before applicable advance |
| 146 | Borrower capital contribution percentage | Before applicable advance |
| 147 | Contractual retention of required contributed capital | Before applicable advance |
| 148 | HVCRE classification and exclusion rationale, including the under-$500,000 and pre-2025 exclusions | Origination |
| 149 | Regulatory risk weight | Initial capital reporting |
| 150 | HVCRE reclassification criteria and evidence | Subsequent qualifying event |

#### FZD — Flood Zone Determination

Sources: [12 CFR Part 614, Subpart S](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S) and [FCA flood insurance guidance](https://www.fca.gov/bank-oversight/guidance-faqs/flood-insurance).

| ID | Additional required data or process | Required by |
|---|---|---|
| 151 | Building or mobile-home collateral indicator | Underwriting |
| 152 | Standard Flood Hazard Determination Form | Before covered transaction |
| 153 | FEMA map/panel identifier and effective date | Flood determination |
| 154 | Special Flood Hazard Area designation | Flood determination |
| 155 | Flood insurance availability/community participation | Flood determination |
| 156 | Designated-loan determination | Before closing |
| 157 | Applicable flood insurance exemption | Before closing |
| 158 | Insurable value of covered improvements | Before coverage calculation |
| 159 | Applicable NFIP coverage limit | Before coverage calculation |
| 160 | Required flood insurance amount | Before closing |
| 161 | Actual coverage, carrier, policy and effective date | Before closing |
| 162 | Private flood insurance acceptance determination | Before closing |
| 163 | Flood hazard notice and receipt evidence | Before closing |
| 164 | Flood insurance escrow determination | Before closing |
| 165 | Flood determination and insurance monitoring arrangements | Origination |

#### FACTA — Fair and Accurate Credit Transactions Act

Sources: [15 USC § 1681m](https://uscode.house.gov/us/usc/119-124/t15/s1681m/), [Regulation V](https://www.consumerfinance.gov/rules-policy/regulations/1022/) and [16 CFR Part 681](https://www.ecfr.gov/current/title-16/chapter-I/subchapter-F/part-681).

| ID | Additional required data or process | Required by |
|---|---|---|
| 166 | Identity verification and supporting evidence | Before covered account opening |
| 167 | Identity theft red flags | During applicable screening |
| 168 | Address discrepancy detection and resolution | During applicable credit report processing |
| 169 | Fraud alert and active-duty alert status | Before applicable extension of credit |
| 170 | Fraud mitigation actions and disposition | Before proceeding, as appropriate |
| 171 | Consumer reporting agency identification | Credit report retrieval |
| 172 | Credit score date and relevant adverse factors | Applicable disclosure |
| 173 | Consumer report usage in credit decision | Credit decision |
| 174 | Risk-based pricing determination | Pricing |
| 175 | Applicable disclosure or exception determination | Before applicable deadline |

#### FATCA — Foreign Account Tax Compliance Act

Sources: [IRC §§ 1471–1474 and IRS withholding guidance](https://www.irs.gov/individuals/international-taxpayers/withholding-and-reporting-obligations); [IRS FATCA forms](https://www.irs.gov/businesses/corporations/fatca-related-forms).

| ID | Additional required data or process | Required by |
|---|---|---|
| 176 | Relevant party tax residency and tax classification | Applicable tax due diligence |
| 177 | Taxpayer identification number | Applicable documentation deadline |
| 178 | W-9 or applicable W-8 certification | Before applicable payment |
| 179 | Foreign financial institution or nonfinancial foreign entity status | Applicable tax due diligence |
| 180 | GIIN and substantial US owner information, where required | Applicable tax due diligence |
| 181 | Withholdable-payment determination | Before applicable payment |
| 182 | Withholding and reporting classification | Before applicable payment/reporting |

**Important distinction:** FATCA primarily concerns financial-account reporting and withholding on qualifying payments. It does not independently impose a universal set of borrower-data collection requirements on ordinary domestic loan originations. Its applicability may arise through borrower equity, patronage distributions, funding relationships or other payment arrangements.

#### Military Lending Act (240–247)

| ID | Requirement | Authority |
| --- | --- | --- |
| 240 | Assess consumer credit and each obligated consumer at the transaction, with recorded evidence and an unknown outcome. | 32 CFR 232.3(e)–(g) |
| 241 | Preserve the source, date, method and outcome of each covered-borrower check, and assess any claimed safe harbor independently. | 32 CFR 232.5 |
| 242 | Calculate MAPR on the prescribed charges; a covered extension must not exceed 36 percent. | 32 CFR 232.4 |
| 243 | Assess each applicable prohibited term from actual terms and evidence. | 32 CFR 232.8 |
| 244 | Provide required written and oral disclosures at or before obligation. | 32 CFR 232.6 |
| 245 | Preserve request, consumer, actor, source and delivery lineage; distinguish simulated evidence. | 32 CFR 232.5, 232.6 |
| 246 | Apply coverage and unresolved evidence to offer and closing gates. | 32 CFR 232.4, 232.6, 232.8 |
| 247 | Surface applicable MLA duties and evidence gaps in the compliance file. | 32 CFR 232.4–.8 |

SCRA is outside this MLA scope.

### F. Financial accounting, capital and internal controls

CECL and ICFR differ from the consumer compliance regimes in that they do not prescribe a universal loan application form. Instead, they drive data, accounting, reconciliation and control requirements.

#### CECL — Current Expected Credit Losses

Sources: FASB ASC Topic 326, FCA [Bookletter BL-049 (Revised)](https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-049%20REVISED.pdf) and [FCA risk identification guidance](https://www.fca.gov/bank-oversight/guidance-faqs/risk-identification).

| ID | Additional required data or process | Required by |
|---|---|---|
| 183 | Initial amortized cost basis | Initial recognition |
| 184 | Original principal and initial disbursement | Initial recognition |
| 185 | Deferred origination fees and costs | Initial recognition |
| 186 | Contractual cash-flow schedule | Initial loss measurement |
| 187 | Unfunded commitment amount | Commitment recognition |
| 188 | Unconditional cancellation rights | Commitment classification |
| 189 | Expected funding of applicable commitments | Initial loss measurement |
| 190 | Portfolio and common-risk-characteristic segmentation | Initial loss measurement |
| 191 | Individual versus collective evaluation determination | Initial loss measurement |
| 192 | Expected prepayments and contractual-life assumptions | Initial loss measurement |
| 193 | Collateral recovery and guarantee assumptions | Initial loss measurement, as applicable |
| 194 | Initial expected credit loss calculation | Initial recognition, as applicable |
| 195 | Applicable model, methodology and assumption versions | Loss measurement |
| 196 | Origination vintage | Origination |
| 197 | Original underwriting and credit-risk snapshot | Origination |

#### ICFR — Internal Control over Financial Reporting

Sources: FCA §§ 618.8430, 620.3 and Part 621, available through the [FCA regulations index](https://www.fca.gov/laws-and-regulations/fca-regulations).

| ID | Required data or business capability | Required by |
|---|---|---|
| 198 | Documented origination authorization | Before funding |
| 199 | Approval authority and delegated lending limits | Credit decision |
| 200 | Segregation of incompatible duties or compensating controls | Throughout processing |
| 201 | Approved terms versus executed-note reconciliation | Before funding |
| 202 | Executed-note versus booked-loan reconciliation | At booking |
| 203 | Authorized disbursement and payment recipient | Before disbursement |
| 204 | Loan accounting classification | At booking |
| 205 | General ledger account mapping | At booking |
| 206 | Accounting transaction and effective dates | At posting |
| 207 | Interest accrual basis and calculation parameters | At booking |
| 208 | Origination fee accounting treatment | At booking |
| 209 | Borrower stock accounting treatment | At booking |
| 210 | Participation ownership and allocation | At booking |
| 211 | Source-to-target data lineage | Throughout processing |
| 212 | Data changes, authorization and audit history | Throughout processing |
| 213 | Interface completeness and accuracy controls | At data transfer |
| 214 | Control exceptions, resolution and approval | Before applicable control release |
| 215 | Loan subledger-to-general-ledger reconciliation | Applicable control cycle |

#### FCA financial, capital and exposure reporting

Sources: [FCA Parts 615, 621 and 628](https://www.fca.gov/laws-and-regulations/fca-regulations), particularly § 621.15, and [FCA report descriptions](https://www.fca.gov/bank-oversight/report-descriptions).

| ID | Additional required data or process | Required by |
|---|---|---|
| 216 | Regulatory loan-purpose classification | Origination |
| 217 | Applicable Call Report loan category | Booking |
| 218 | On/off-balance-sheet exposure classification | Recognition |
| 219 | Regulatory exposure amount | Recognition/reporting |
| 220 | Regulatory capital risk-weight classification | Recognition/reporting |
| 221 | Qualifying guarantees and credit risk mitigation | Capital classification |
| 222 | Loan participation purchased/sold classification | Applicable transaction |
| 223 | Retained exposure and recourse obligations | Applicable transaction |
| 224 | Related borrower and concentration classifications | Underwriting/reporting |
| 225 | Accounts and exposures reporting data | Applicable reporting cycle |

#### RESPA — settlement and origination (12 CFR Part 1024)

| ID | Required data or process | Required by |
|---|---|---|
| 226 | Request-scoped federally related mortgage loan coverage and independently evidenced exemptions | §§ 1024.2, 1024.5 |
| 227 | Written homeownership counseling list and its source and provision evidence | § 1024.20 |
| 228 | Special information booklet and separate GFE/HUD-1 paths when applicable | §§ 1024.6–.8, .10 |
| 229 | Affiliated-business referral and disclosure evidence | § 1024.15 |
| 230 | Permitted and prohibited settlement-service conduct; disclosure preparation charges | §§ 1024.12, .14, .16 |
| 231 | Escrow analysis and limits | § 1024.17(c), (d) |
| 232 | Initial escrow account statement | § 1024.17(g) |

### G. What business functionality has fallen out of the regulations?

Without having conducted traditional business requirements interviews, we have identified requirements for the following major system components.

| Business capability | Examples |
|---|---|
| Party and relationship management | Applicants, borrowers, guarantors, ownership |
| Application management | Intake, completeness, status, disposition |
| Product management | Loan types, eligibility, terms |
| Collateral management | Assets, liens, valuations, insurance |
| Financial analysis | Income, expenses, assets, liabilities, cash flow |
| Credit underwriting | Risk ratings, repayment capacity, exposure |
| Pricing | Rates, fees, APR, EIR, payment schedules |
| Workflow management | Tasks, deadlines, approvals, dependencies |
| Document management | Generation, delivery, execution, retention |
| Loan closing and funding | Conditions, disbursements, reconciliation |
| Loan accounting | Booking, accruals, fees, general ledger |
| Capital and credit risk | Risk weights, commitments, expected losses |
| Regulatory reporting | Classification, aggregation, submissions |
| Data governance | Lineage, quality, provenance, history |
| Internal controls | Authorization, access, exceptions, auditability |

### H. A particularly useful example of shared requirements

Consider just one business attribute: **loan purpose**.

```mermaid
flowchart LR
    P["Loan purpose<br/>Shared business data"]
    P --> A[FCA eligibility]
    P --> B[HMDA coverage]
    P --> C[TRID coverage]
    P --> D[HPML coverage]
    P --> E[VMI applicability]
    P --> F[HVCRE status]
    P --> G[CECL grouping]
    P --> H[Call Reports]
    P --> I[Concentrations]
    P --> J[Credit analysis]
```

One business concept supports numerous downstream determinations. Individual regimes may require different classifications derived from the same underlying facts.

This is why a field called `loan_purpose` with a single institution-specific dropdown may be inadequate. The regulatory requirements drive out the need for multiple purposes, allocated proceeds, underlying facts and mappings to different classification schemes.

That is a **business data modeling requirement**, not merely a reporting requirement.

## Part II: Specification

**Purpose:** Turn the Part I inventory into something a team can build and test against: typed data definitions, code sets, applicability rules, a workflow state model, computable deadlines, hard-stop gates, notice content, retention rules and acceptance tests.

**Still not:** a physical schema, a legal opinion, or a substitute for compliance review.

### 0. Conventions

#### 0.1 Verification status

Regulation text was read from the eCFR (current as of 2026-12-02) for 12 CFR Parts 613, 614, 617, 628 (§§ 628.2, 628.32), 1002, 1003, 1022 (§§ 1022.72, .73, .82) and 1026 (§§ 1026.2, .3, .19, .25, .35), and from FCA's YBS FAQ page.

| Mark | Meaning |
|---|---|
| **[V]** | Checked against the regulation text on the date above |
| **[U]** | Written from general knowledge of the rule; not re-read for this draft. Validate before reliance |
| **[P]** | The regulation requires the institution to set this by policy; the value is an institution parameter |

#### 0.2 Obligation class

Every requirement carries one class, so a production spec can separate what the law says from what we infer.

| Class | Meaning |
|---|---|
| **M** | Mandated: the text requires this data, action or deadline |
| **E** | Evidence: not itself mandated, but needed to demonstrate compliance with an M requirement |
| **D** | Derived: computed from other facts by a rule in Section 5 |
| **O** | Operational: an internal milestone chosen to make an M deadline achievable |

#### 0.3 Logical data types

| Type | Definition |
|---|---|
| `Id` | Opaque, immutable, system-assigned. Never encodes meaning; never reused |
| `Code(set)` | A value from a named, versioned code set (Section 4) |
| `Money` | Decimal USD, 2 places. No floating point |
| `Rate` | Decimal percent, minimum 3 places, stored unrounded; rounding happens only at disclosure, per that disclosure's rule |
| `Ratio` | Decimal, 4 places, stored unrounded |
| `Date` | Calendar date in the institution's local time zone |
| `Timestamp` | Instant with offset. Used for every event, receipt and delivery |
| `Tri` | `Y`, `N`, `Unknown`. "Unknown" is a legal state and is never defaulted to `N` |
| `Text` | Free text; never the sole carrier of a fact a rule depends on |
| `Int`, `Bool`, `Year`, `Decimal` | Whole number; true or false; four-digit calendar year; decimal number that is not money, a rate or a ratio |
| `Record` | A structured value with named keys. A list (an attribute name that ends in `[]`) is a `Record` that holds a sequence of items. A list of codes is a `Record` of codes from one set |

In the tables of section 3, a reference to another entity is an `Id`. The words `Ref`, `Document` and `Communication` in a type cell mean `Id`. A cell that lists several attributes lists one type for each attribute, in the same order.

#### 0.4 Fact pattern (applies to every collected attribute)

The organizing principle is "collect facts once, preserve their provenance, derive classifications." That becomes four rules.

- **F-1 (E).** Every collected value is stored as a fact with: `value`, `as_of_date`, `source` (applicant-stated, document, third party, system-derived, staff-observed), `collected_at`, `collected_by`, `verification_status`, `supporting_document_id`. Supports 029, 211.
- **F-2 (E).** Facts are never overwritten. A change creates a new version with `superseded_at`, `changed_by`, `change_reason`. Supports 212.
- **F-3 (D).** No regulatory classification is keyed in directly. Each is produced by a rule (Section 5) and stored as a `Determination` with its inputs. A manual override is a separate, approved record, not an edit. Supports 030.
- **F-4 (D).** When a fact changes, every determination that used it is re-evaluated, and any change in outcome raises a task. Supports 030 ("re-evaluate when facts change").

### 1. Institution profile and regulatory parameters

These are configuration, not loan data. Each row is effective-dated and versioned; a determination records the parameter version it used.

#### 1.1 Institution profile

| Parameter | Type | Used by | Source |
|---|---|---|---|
| `institution_type` (ACA, FLCA, PCA, FCB, ACB) | Code | AR-10 to AR-13 | Charter |
| `chartered_territory` (set of state/county FIPS) | Set | AR-12 | § 614.4070 **[V]** |
| `lending_limit_base` and its as-of date | Money, Date | AR-15 | § 614.4351 **[U]** |
| `outstanding_loans_prior_fye` | Money | Rural home 15% cap, AR-11 | § 613.3030(d)(2) **[V]** |
| `hmda_reporter` for closed-end; for open-end | Tri, Tri | AR-08 | § 1003.2(g), § 1003.3(c)(11)–(12) **[V]** |
| `hmda_lei` | Text(20) | ULI generation | § 1003.4(a)(1)(i) **[V]** |
| `hpml_small_creditor_escrow_exempt` for the year | Tri | AR-05 | § 1026.35(b)(2)(iii) **[U detail]** |
| `offers_differential_rates` | Bool | DL-25 | § 617.7200 **[V]** |
| `ecoa_agency_name_address` (Farm Credit Administration, 1501 Farm Credit Drive, McLean, VA 22102-5090) | Text | N-01 | Reg B Appendix A **[V]** |
| `office_calendar` (days open for substantially all business) | Calendar | Section 7.1 | § 1026.2(a)(6) **[V]** |
| `institution_address` (the creditor name and postal address that N-01 prints) | Text | N-01 | No regulation gives the text **[P]**. Without it, N-01 is not produced |

#### 1.2 Regulatory parameters

| Parameter | Value | Source |
|---|---|---|
| HPML spread, first lien at or below the conforming limit | APR exceeds APOR by 1.5 or more points | § 1026.35(a)(1)(i) **[V]** |
| HPML spread, first lien above the conforming limit | 2.5 or more points | § 1026.35(a)(1)(ii) **[V]** |
| HPML spread, subordinate lien | 3.5 or more points | § 1026.35(a)(1)(iii) **[V]** |
| Conforming limit (Freddie Mac maximum principal obligation) | Annual table, by year, units and area | FHFA **[U]**; load annually |
| HPML appraisal small-loan exemption amount | Annual value | Commentary to § 1026.35(c)(2)(ii) **[U]**; load annually |
| HPML second appraisal triggers | Seller held 90 days or fewer and price up more than 10%; 91–180 days and more than 20% | § 1026.35(c)(4)(i) **[V]** |
| TRID 10% aggregate tolerance | 10% | § 1026.19(e)(3)(ii) **[V]** |
| Reg B business-credit revenue breakpoint | $1,000,000 gross revenue, preceding fiscal year | § 1002.9(a)(3) **[V]** |
| HMDA volume thresholds | 25 closed-end loans or 200 open-end lines in each of the two preceding years | § 1003.2(g) **[V]** |
| HMDA minimum amount | Under $500 excluded | § 1003.3(c)(7) **[V]** |
| FCA appraisal thresholds | Over $250,000: state licensed or certified appraiser. Over $1,000,000: state certified | § 614.4260(b) **[V]** |
| FCA business-loan appraisal exemption | $1,000,000 or less and not dependent on sale or cash rental of real estate | § 614.4260(c)(2) **[V]** |
| Lending limit, direct lender association | 15% of lending and leasing limit base | § 614.4353 **[V]** |
| Attribution: control | 50% or more of stock; or 25% or more of voting stock plus a listed control condition | § 614.4359(a)(3) **[V]** |
| Attribution: financial interdependence | Borrower supplies 50% or more of related borrower's annual gross receipts, or operations commingled | § 614.4359(a)(2) **[V]** |
| Rural area | Population not more than 2,500 | § 613.3030(a)(3) **[V]** |
| Moderately priced | Farmer Mac criteria, or at or below the 75th percentile of area values from a credible independent source | § 613.3030(a)(4) **[V]** |
| Farm-related service income test | More than 50% of annual income from farm-related services | § 613.3020(b) **[V]** |
| YBS: young | Age 35 or younger at loan transaction date | FCA YBS guidance **[V for $350k; U for age/experience wording]** |
| YBS: beginning | 10 years or less of farming experience at loan transaction date | Same |
| YBS: small | Aggregated gross cash farm income under $350,000 | FCA YBS FAQ **[V]** |
| HVCRE contributed capital | At least 15% of appraised "as completed" value | § 628.2 **[V]** |
| HVCRE small-loan exclusion | Originated for less than $500,000 | § 628.2 **[V]** |
| HVCRE start date | Loans made on or after 2025-01-01 | § 628.2 **[V]** |
| HVCRE risk weight | 150% | § 628.32(j) **[V]** |
| Flood small-loan exemption | Original principal $5,000 or less and term one year or less | § 614.4932(b) **[V]** |
| NFIP maximum coverage by property type | Table | FEMA **[U]**; load from FEMA |
| Flood notice lead time ("reasonable time") | Days. Adopted for the proof of concept: 10 CD (OI-03b); counsel to confirm | § 614.4955(c) **[V]**; value **[P]** |
| "Prompt" decision notice (FCA) | Days. Adopted for the proof of concept: 30 CD (OI-03a); counsel to confirm | § 617.7300 **[V]**; value **[P]** |
| "Reasonable time" notice to a business applicant with revenue over $1 million | Days. Adopted for the proof of concept: 30 CD (OI-03c); counsel to confirm | § 1002.9(a)(3)(ii) **[V]**; value **[P]** |
| Period to supply missing items after a notice of incompleteness | Days. Adopted for the proof of concept: 30 CD from the date of the notice (OI-03d); counsel to confirm | § 1002.9(c)(2) **[V]**; value **[P]** |
| "Promptly" for the copy of a valuation (`valuation_copy_prompt_days`, added in revision 3) | Days after the completion date. Default 0. The institution sets the number after a check of the official comments to § 1002.14(a)(1). **[P: owner decision 2026-12-08; counsel to confirm]** | § 1002.14(a)(1) **[V]**; value **[P]** |
| Federal legal public holidays | Annual list | 5 U.S.C. 6103(a) |

### 2. Logical data model

```mermaid
erDiagram
    PARTY ||--o{ PARTY_RELATIONSHIP : "owns / controls"
    PARTY ||--o{ APPLICATION_PARTY : "plays role in"
    APPLICATION ||--|{ APPLICATION_PARTY : has
    APPLICATION ||--|{ CREDIT_REQUEST : contains
    CREDIT_REQUEST ||--|{ PURPOSE_ALLOCATION : "proceeds used for"
    CREDIT_REQUEST ||--o{ COLLATERAL_LINK : "secured by"
    COLLATERAL ||--o{ COLLATERAL_LINK : secures
    COLLATERAL ||--o{ VALUATION : "valued by"
    COLLATERAL ||--o{ FLOOD_DETERMINATION : "assessed by"
    COLLATERAL ||--o{ INSURANCE_POLICY : "covered by"
    PARTY ||--o{ FINANCIAL_STATEMENT : reports
    PARTY ||--o{ CREDIT_REPORT : "subject of"
    PARTY ||--o| MONITORING_INFORMATION : "restricted"
    CREDIT_REQUEST ||--o{ PRICING_TERMS : "priced as"
    CREDIT_REQUEST ||--o{ FEE : carries
    CREDIT_REQUEST ||--o{ DETERMINATION : "classified by"
    APPLICATION ||--o{ EVENT : records
    APPLICATION ||--o{ DEADLINE : "must meet"
    APPLICATION ||--o{ COMMUNICATION : "sends / receives"
    APPLICATION ||--o{ CREDIT_DECISION : "decided by"
    CREDIT_REQUEST ||--o| LOAN : "becomes"
    LOAN ||--o{ DISBURSEMENT : funds
    LOAN ||--o| STOCK_PURCHASE : requires
    LOAN ||--o| ORIGINATION_SNAPSHOT : freezes
    DOCUMENT }o--o{ EVENT : evidences
```

Why a `CREDIT_REQUEST` sits between application and loan: one application often asks for several facilities (a real estate term loan plus an operating line). Each facility has its own purpose, collateral, pricing and regulatory treatment. The application carries the ECOA clock; the facility carries most other classifications.

### 3. Data definitions

Columns: **Req** is the Part I requirement ID. **Cl** is the obligation class. All attributes follow the fact pattern in 0.4.

An attribute of type `Id` that is named like the key of its entity (`party_id`, `application_id`, `credit_request_id`, `collateral_id`, `loan_id`) is the identity of the record. It is not a fact: F-1 and F-2 do not apply to it. The requirements 001, 002, 003 and 012 are met by the key. The facts that carry requirement 002 are `note_id` and `commitment_id` (3.13). The attributes that the rules and gates read, and that this section did not name before, are in 3.14.

#### 3.1 Party (003, 004, 007, 095–098, 166–170, 176–180)

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `party_id` | Id | One per real-world person or entity across all applications | E | 003 |
| `party_kind` | Code | `individual`, `legal_entity` | M | 004 |
| `entity_type` | Code(EntityType) | Required when `legal_entity` | M | 004 |
| `legal_name` | Text | As on formation documents or government ID | M | 003 |
| `tax_id`, `tax_id_type` | Text, Code | SSN, ITIN, EIN. Encrypted; masked in all displays | M | 177 |
| `date_of_birth` | Date | Individuals. Feeds age for YBS, HMDA, VMI. Not available to pricing or decision rules except capacity-to-contract | M | 095, 108, 123 |
| `citizenship_status` | Code | `us_citizen`, `permanent_resident`, `qualifying_visa`, `other`. Feeds the § 613.3000(a)(3) "person" test | M | 083 |
| `formation_jurisdiction` | Code | Entities. § 613.3000(a)(2) "legal entity" test | M | 083 |
| `addresses[]` | Address | Typed: residence, mailing, headquarters, operations. Each with as-of date | M | 007, 168 |
| `contact_points[]` | Contact | Phone, email, with e-delivery consent status and consent date | E | 007 |
| `year_began_farming` | Year | Year the person first operated a farm with ownership or management risk. Feeds "beginning" | M | 096 |
| `closely_held` | Tri | Entities. Gate for YBS look-through | M | 098 |
| `gross_revenue_prior_fy` | Money | Businesses. Selects the Reg B notice regime | M | 017 |
| `identity_verification` | Record | Method, evidence document, result, date, verifier | M | 166 |
| `red_flags[]` | Record | Flag type, detected at, disposition, resolved by | M | 167, 170 |
| `alert_status` | Code | `none`, `initial_fraud`, `extended_fraud`, `active_duty`, with source report | M | 169 |
| `tax_classification` | Record | W-9 or W-8 type, date, foreign status, GIIN where applicable | M | 176–180 |

#### 3.2 Party relationship (006, 044, 098)

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `from_party_id`, `to_party_id` | Id | Directed edge | M | 006 |
| `relationship_type` | Code | `owns`, `controls_votes`, `director_of`, `officer_of`, `general_partner_of`, `managing_member_of`, `guarantees`, `spouse_of`, `supplies_receipts_to`, `commingled_with` | M | 006 |
| `ownership_pct`, `voting_pct` | Ratio | Feeds control tests at 25% and 50% | M | 006, 044 |
| `receipts_share_pct` | Ratio | Share of the related party's annual gross receipts supplied. Feeds the 50% interdependence test | M | 044 |
| `material_influence` | Tri | Owner meaningfully influences financial decisions or operations. YBS look-through | M | 098 |
| `effective_from`, `effective_to` | Date | Ownership changes over time; never overwrite | E | 212 |

#### 3.3 Application and application party (001, 005, 021, 022, 055, 059)

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `application_id` | Id | Assigned at first contact that could become an application; must contain no applicant-identifying data | M | 001 |
| `channel` | Code | `in_person`, `telephone`, `mail`, `online`, `third_party` | M | 109, 115 |
| `received_at` | Timestamp | When the institution first received a request for credit under its own procedures (Reg B "application") | M | 021 |
| `trid_application_at` | Timestamp | Derived: receipt time of the last of the six elements (EV-03). Null until all six exist | D | 056 |
| `completed_at` | Timestamp | When all information the institution regularly obtains and considers has been received (Reg B "completed application") | M | 059 |
| `status` | Code(AppStatus) | Section 6 | D | 022 |
| `action_taken`, `action_taken_date` | Code(ActionTaken), Date | Set once, on entry to a terminal state | M | 022 |
| `joint_intent_evidence` | Record | How and when applicants stated intent to apply jointly; signed or recorded at application | M | 055 |
| `notice_recipient_party_id` | Id | Applicant designated to receive notices; must be a primary applicant where one is apparent | M | 061 |
| `application_number` | Text | A unique number that a person can read. The system sets it. A user cannot record or change it. It does not change, it is never used again, and it holds no applicant-identifying data. It does not replace `application_id`. The institution sets the form **[P]** | D | 001 |
| `assigned_officer_user_id` | Id | The loan officer of the application. The user must have the role `loan_officer`. A change needs a reason (F-2). Only the act of assignment writes it. An assignment gives no approval authority (IC-1) | E | 028 |
| `assigned_csr_user_id` | Id | The customer service representative of the application, with the same rules and the role `customer_service_rep`. A choice of the institution **[P: adopted for the proof of concept; counsel to confirm]** | E | 028 |
| `originating_institution_id`, `originating_office_id` | Id, Id | Record both with source and effective history. An office belongs to its recorded institution. It identifies local responsibility, not the actual mortgage loan originator. **[P: demo working choice; counsel to confirm]** | E | 028 |

The institution and office are local reference data. The originating association is material where § 614.4470(a) requires a territory or prior-approval assessment. That rule does not require this office code. Current assignment can change without rewriting who acted on the application at an earlier time. The local office requirement in G-03 is an offer control, not a condition of accepting an application or giving an adverse-action notice. **[P: demo working choice; counsel to confirm]**

The optional `LOAN_OFFICER_ORIGINATOR_PROFILE` keeps the officer's assigned identifier with its source and effective history. `MORTGAGE_ORIGINATOR_INVOLVEMENT` records an actual individual's involvement for one credit request: `originator_user_id`, `nmlsr_identifier` (an effective assigned ID, not an invented value), and `reporting_basis` (the role, period, sources, and basis for the primary-responsibility selection or a supported absence). Neither the current officer profile nor the current application assignment proves who acted at an earlier time. Preserve the selected originator and the source effective on the action date in the applicable register snapshot. Demo evidence uses clearly marked fictional actors and identifiers and attests to no registration. **[P: demo working choice; counsel to confirm]**

For a covered HMDA record, report the NMLSR ID when assigned even if it was not required for that transaction. If several originators acted, identify the one with primary responsibility as of the action date under a reasonable policy. Use `NA` for documented absence of both an assignment and a requirement, subject to the specified older purchased-loan exceptions. Unknown is not `NA`. An `Exempt` value requires established partial-exemption eligibility and election. Follow the applicable data-year FIG rules. **[V]** [Regulation C § 1003.4(a)(34) and interpretation](https://www.consumerfinance.gov/rules-policy/regulations/1003/interp-4/#4-a-34-Interp).

Regulation G applies to covered lenders and qualifying employees. The definition of a mortgage loan originator requires both taking a residential mortgage application and offering or negotiating residential mortgage terms for compensation or gain, subject to the definition's exclusions. Purely clerical work is not sufficient. The de minimis exception is limited to an employee who has never been registered or licensed and acted as originator on no more than five qualifying loans in the preceding 12 months. Regulation Z § 1026.36(g) separately provides for applicable names and assigned IDs on its specified documents. These rules do not assign IDs to all officers. **[V]** [Regulation G §§ 1007.101–.103](https://www.consumerfinance.gov/rules-policy/regulations/1007/101/), [Regulation Z § 1026.36(g)](https://www.consumerfinance.gov/rules-policy/regulations/1026/36/#g).

Mark an application complete (added in revision 3). Before a user can mark an application complete, the system requires at least one party and at least one credit request on the application. It refuses the mark when one is missing, and it says which one. **[P: owner decision 2026-12-08; counsel to confirm]** The system does not check any other content of a complete application. The institution decides by its procedures what it regularly obtains and considers. A checklist of that information, which the institution gives and the system checks, is a later step. This specification does not set it yet.

`APPLICATION_PARTY`:

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `role` | Code(PartyRole) | A party may hold several roles | M | 005 |
| `liability` | Code | `primary`, `secondary`, `none`. Primary means not conditioned on prior unsuccessful demand on another (§ 614.4350(d)) | M | 005, 099 |
| `signs_note` | Bool | Only note signers count for YBS coding | M | 099 |
| `signing_authority_evidence` | Id | Entities: resolution, operating agreement, trust instrument | E | 055 |
| `required_by_creditor` | Bool | With reason. Guards against requiring a spouse's signature improperly | E | 055 |

#### 3.4 Credit request and purpose allocation (008–011, 024, 031, 032, 047, 048, 226–232)

RESPA assessment records are scoped to one credit request and preserve source, date, actor and versions. Absence is unknown, not a negative answer. `respa_lender_basis` records the lender or funding limb and support; `respa_property_basis` records lien, qualifying residential property, units or unit interest, and prospective construction or placement and its timing; `respa_transaction_basis` records transaction-specific construction, bridge, assumption, conversion, transfer, funding and assistance facts and evidence. Each is a Record, not an unchecked conclusion. A `respa_referral` belongs to the request and records the recipient, provider, time, relationship and estimated charge evidence. A disclosure or list act retains exact request, recipient, source/version, method, time and immutable content. **[P: owner decision 2026-12-09; counsel to confirm]**

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `credit_request_id` | Id | | E | 002 |
| `requested_amount` | Money | | M | 010 |
| `approved_amount`, `commitment_amount`, `note_amount` | Money | Three distinct values, each with date and approver | M | 011 |
| `credit_form` | Code | `closed_end`, `open_end` | M | 031 |
| `product_id` | Code | From the product catalogue | E | 024 |
| `term_months`, `amortization_months`, `maturity_date` | Int, Int, Date | | M | 024 |
| `payment_frequency`, `first_payment_date` | Code, Date | | M | 024 |
| `balloon`, `interest_only_months`, `negative_amortization` | Bool, Int, Bool | | M | 047 |
| `prepayment_penalty_months`, `prepayment_terms` | Int, Text | | M | 048 |
| `advance_structure` | Code | `single`, `multiple_advance`, `revolving`, `construction_draws` | M | 137, 187 |
| `unconditionally_cancellable` | Bool | For CECL off-balance-sheet treatment | M | 188 |
| `existing_borrower_new_note` | Bool | Triggers a new EIR disclosure for existing borrowers | M | 071 |
| `industry_class`, `commodity_class`, `business_activity_class` | Code | Separate local classification fields. The classification basis records source and effective date. Missing evidence stays missing. **[P: demo working choice; counsel to confirm]** | E | 041 |

The demo uses the fictional lists of section 4. A business or agricultural offer needs a supported business activity class. This does not require commodity or industry at intake. For the demo portfolio report, group original booked principal once per loan by its request's supported activity class and show unclassified amounts separately. The sum reconciles to the included booked loans. This is an origination measure, not a reconstruction of current exposure or the Call Report. **[P: demo working choice; counsel to confirm]**

Section 614.4362 requires policies and measures for significant and reasonably foreseeable concentrations, including those in industry sectors. Section 620.5(a)(8) separately governs annual concentration disclosure. Neither cited section prescribes the demo lists. The applicable specialized reporting dictionaries and mappings are not verified **[U]**. [FCA § 614.4362](https://www.ecfr.gov/current/title-12/section-614.4362), [FCA § 620.5](https://www.ecfr.gov/current/title-12/section-620.5).

`PURPOSE_ALLOCATION` (one or more per request; amounts must sum to the requested amount):

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `use_of_proceeds` | Code(UseOfProceeds) | The factual use, not a regulatory label | M | 008 |
| `amount` | Money | | M | 008 |
| `purpose_class` | Code | `agricultural`, `business_commercial`, `personal_family_household` | M | 009 |
| `payoff_of_existing_debt` | Record | Creditor, original purpose of the debt paid off, secured-by | M | 032 |
| `property_improved_or_acquired` | Id | Link to collateral or other property | M | 032 |

Section H is why this is a table and not a field. The primary purpose (AR-01) is derived from the allocation, and each regime's own purpose code is mapped from the same rows.


**Revision 5 evidence.** For processing or marketing, record the throughput fact for the particular financed operation or allocation. The direct-extension assessment identifies the eligible borrower and operation and records the integration conclusions and applicable quantitative basis. A bare direct flag is not that assessment. A missing fact stays unresolved; a supported different route remains available. [Eligibility evidence limits](./issues/audit-elig-transfer-boundaries.md).

#### 3.5 Collateral, lien and valuation (012–016, 033–037, 053, 054, 133–136, 143)

`COLLATERAL`:

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `collateral_id` | Id | | E | 012 |
| `collateral_type` | Code(CollateralType) | | M | 012 |
| `address`, `state`, `county_fips`, `census_tract` | Record, Text, Text, Text | `state` is the postal abbreviation. `county_fips` has 5 digits. Tract with the geocoder and vintage used | M | 013, 035 |
| `legal_description`, `acres` | Text, Decimal | Real property | E | 013 |
| `has_structure` | Tri | Walled and roofed building, or mobile home on a permanent foundation. Triggers flood rules | M | 151 |
| `structures[]` | Record | Per structure: kind, residential use, detached-from-primary-residence, insurable value | M | 151, 158 |
| `residential_units` | Int | Number of individual dwelling units | M | 033 |
| `construction_method` | Code | `site_built`, `manufactured` | M | 033 |
| `manufactured_home_land_interest` | Code | `direct_ownership`, `indirect_ownership`, `paid_leasehold`, `unpaid_leasehold` | M | 034 |
| `attached_to_real_property` | Tri | Separates TRID (real property) from chattel-dwelling loans | M | 034 |
| `occupancy` | Code | `principal_residence`, `second_residence`, `investment`, `not_a_dwelling`, per occupying applicant | M | 014 |
| `income_producing` | Tri | With current cash flow facts. HVCRE exclusion test | M | 142 |
| `agricultural_land` | Tri | As defined in § 619.9025; an FCA HVCRE input | M | 140 |
| `hmda_primary_agricultural_use` | Tri | Primary agricultural use of the real property containing the securing dwelling for AR-08. A versioned collateral fact with effective date, source and supporting evidence under F-1. Unknown is distinct from false | M | 080 |
| `owner_party_ids[]` | Id | Collateral owners who are not borrowers still need notices and signatures | M | 005 |
| `seller_acquisition_date`, `seller_acquisition_price`, `contract_date`, `contract_price` | Date, Money | Purchase transactions on a principal dwelling. HPML second-appraisal test | M | 133, 134 |

`COLLATERAL_LINK` (credit request to collateral):

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `lien_position` | Int | 1 is first. Confirmed at closing from title evidence | M | 015 |
| `prior_liens[]` | Record | Holder, balance, as-of date | M | 036 |
| `taken_in_abundance_of_caution` | Bool | Requires documented analysis that credit stands without it (§ 614.4260(c)(3)) | M | 046 |
| `statutorily_required_lien` | Bool | Long-term real estate lending | M | 015 |

`VALUATION`:

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `valuation_kind` | Code | `appraisal` (USPAP), `valuation` (other evaluation), `applicant_estimate`, `avm`, `purchase_price` | M | 016 |
| `value`, `value_basis` | Money, Code | Basis: `as_is`, `as_completed`, `as_stabilized` | M | 016, 143 |
| `effective_date`, `report_date`, `completed_at` | Date, Date, Timestamp | `completed_at` starts the ECOA copy clock | M | 016, 054 |
| `approaches_used`, `approaches_excluded_reason` | Record, Text | List of codes: income, sales comparison, cost; exclusion must be explained (§ 614.4265(b)) | M | 016 |
| `evaluator_party_id`, `credential`, `credential_state`, `credential_expiry` | Id, Code, Text, Date | `credential` has the values `state_certified`, `state_licensed`, `qualified_internal`, `none`. `credential_state` is the postal abbreviation of the issuing state | M | 053 |
| `independence_attestation` | Record | Evaluator had no role in the credit decision or interest in the property | M | 053 |
| `no_target_value_certification` | Bool | Report certifies that the evaluation was not based on a requested minimum valuation, a specific valuation or the approval of a loan (§ 614.4250(a)(7)) **[V]** | M | 053 |
| `interior_inspection` | Tri | With date. Required for HPML appraisals | M | 136 |
| `appraisal_exemption_basis` | Code | Which § 614.4260(c) exemption, with file documentation | M | 046 |
| `relied_on_for_decision` | Bool | Exactly one value per collateral is flagged for LTV and HMDA | M | 037 |
| `copies_delivered[]` | Id | Each delivery to each applicant | M | 054, 065, 067 |

Evaluator independence and completion (added in revision 3). **[U: the proof of concept uses this reading]**

- A party cannot be the evaluator when it owns the collateral. It also cannot be the evaluator when it has a role other than `evaluator` on an application that holds the collateral. The system checks this at the order and at completion.
- A valuation of the kind `appraisal` or `valuation`, or with no kind, is complete only with `independence_attestation` true, `no_target_value_certification` true and a `credential` other than `none`. The completion must give the three values. A value from an earlier act does not count.
- Only the appraiser who is the evaluator of the order completes such a valuation (7.4).
- The appraiser sees the order, the collateral type, the property address, the legal description, the acres, the dwelling units and the construction method. The appraiser does not see an amount, a price or a term of the credit, or the decision. This is a choice of the institution. It supports the certification of § 614.4250(a)(7). Paragraph (a)(7) does not itself require it. **[P: adopted for the proof of concept; counsel to confirm]**
- Sources: § 614.4250(a)(7) for the certification that the evaluation was not based on a requested minimum valuation, a specific valuation or the approval of a loan, and § 614.4260(b) for the credential. For independence the proof of concept cites § 614.4255, "Independence requirements". Its paragraphs (c) and (d) require an appraiser with no direct or indirect interest, financial or otherwise, in the loan or the property. **[V: checked 2026-12-08 against 12 CFR part 614]** The rules of this reading are stricter than that text (the evaluator has no other role on an application that holds the collateral; the attestation covers a role in the credit decision). **[U]**


**Revision 5 evidence.** An abundance-of-caution conclusion is a documented, lien-scoped assessment; a missing assessment does not prove the exception. The valuation completion control refuses a known credit decider mapped to the evaluator. The recorded assessment and evaluator identity do not authenticate source documents or prove an unmapped user's independence. [Evaluation limits](./issues/audit-cev-transfer-boundaries.md).

#### 3.6 Financial information and credit reports (017–020, 038–040, 086, 097, 171–173)

`FINANCIAL_STATEMENT` and its lines:

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `statement_type`, `period_start`, `period_end`, `basis` | Code, Date, Date, Code | Balance sheet, income, cash flow, tax return; cash or accrual | M | 017, 018 |
| `income_lines[]` | Record | `source_category`, `amount`, `agricultural` (Bool), `recurring`, `ownership_share_pct` | M | 017, 086 |
| `gross_cash_farm_income` | Money | Derived: sum of agricultural cash receipts, taking only the party's share of income from operations it partly owns | D | 097 |
| `public_assistance_income` | Bool on the line | Must be considered on the same basis as other income | M | 017 |
| `assets[]`, `liabilities[]` | Record | Category, value, valuation basis, lien holder, payment terms | M | 018 |
| `income_relied_on` | Money | The figure used in the decision; reported to HMDA in thousands | M | 017 |
| `repayment_sources[]` | Record | Rank, description, `depends_on_collateral_sale`, `depends_on_refinancing`, `depends_on_real_estate_rental` | M | 019, 139 |

`CREDIT_REPORT`:

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `cra_name`, `cra_address`, `cra_phone` | Text | Printed on the adverse action notice | M | 171 |
| `pulled_at`, `permissible_purpose` | Timestamp, Code | | M | 020 |
| `scores[]` | Record | Score, model name and version, date, range, up to four (five if inquiries) key factors | M | 020, 112, 172 |
| `address_discrepancy_notice` | Record | Received, resolution steps, confirmed address furnished | M | 168 |
| `alerts[]` | Record | Fraud or active-duty alerts and the verification performed | M | 169 |
| `used_in_decision`, `used_in_pricing` | Bool, Bool | Drive AR-17 and AR-18 | M | 173, 174 |

Request for a credit report (added in revision 3). **[U]**

- Only a loan officer or a customer service representative requests a report (7.4). The user states the permissible purpose. **[P: adopted for the proof of concept; counsel to confirm]**
- Before the request, the system checks that the person is a party of the application and has the identity data that the agency needs.
- A use flag is `Unknown` until a user or a record of use sets it. An absent address discrepancy notice or alert does not prove that there is none, unless the agency interface reports both.
- An interface to a real consumer reporting agency must also do these things: keep the consent or written instruction of the consumer when the purpose needs it; check the purpose against the application and the role of the party; record the address discrepancy notice and its resolution (168); record fraud and active-duty alerts and the verification of identity (169); record which person the agency matched, and "no file" and "frozen file" results; keep the report for its retention period; protect the tax ID in transit and at rest; and record an event for the receipt of the report.
- The proof of concept has no such interface. A simulator of a fictional bureau gives the report **[P]** (`docs/institution/decisions.md`, P-14). It records no event for a report.

Record of use (added in revision 3). A credit decision holds the reports and scores that it used (`credit_reports_used`, 3.11). The pricing terms hold the report and the score that set them (3.7). The reading of section 5 (AR-17) says how the rules read these records.

`HVCRE_RECLASSIFICATION` (150) belongs to the credit request and financed property. It records the actual substantial-completion finding and its evidence, property-generated cash flow and its supporting analysis, the applicable version of the permanent-financing criterion, the result of that test, and the authorized decision and its time. The evidence identifies the property, version and relevant dates or period. The original decision and any booked result stay in history. The choice of authorized role and supporting records is institution policy, not a federally prescribed document type, test period or numerical ratio. No second reviewer is required by this specification just from the federal test. **[P: demo working choice; counsel to confirm]**

#### 3.7 Pricing, fees, borrower stock and credit enhancements (025–027, 049–052, 091–093)

`PRICING_TERMS` (versioned; each version records what changed and why):

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `note_rate`, `rate_type` | Rate, Code | `fixed`, `adjustable`, `variable_administered`, `step` | M | 025 |
| `index_name`, `margin`, `externally_published_index` | Code, Rate, Bool | The Bool selects which § 617.7130(b) and § 617.7135 terms apply | M | 025 |
| `first_adjust_date`, `adjust_frequency`, `periodic_cap`, `lifetime_cap`, `floor` | Date, Code, Rate, Rate, Rate | | M | 025 |
| `adjustment_factors` | Text | Factors the lender may take into account (§ 617.7130(b)(5)) | M | 071 |
| `rate_set_date` | Date | The date the rate was last set before consummation. Keys the APOR lookup | M | 049 |
| `rate_lock_expiry` | Date | | E | 049 |
| `accrual_basis` | Code | `actual_365`, `actual_360`, `30_360` | M | 207 |
| `apr` | Rate | Derived under Reg Z when AR-03 applies | D | 050 |
| `eir` | Rate | Derived under § 617.7125 when AR-09 applies | D | 093 |
| `apor`, `apor_table_date`, `apor_term_used` | Rate, Date, Int | From the published table, comparable transaction. `apor_term_used` is the term in years | D | 051 |
| `rate_spread` | Rate | `apr - apor` | D | 052 |
| `pricing_basis` | Record | Risk rating, program, exceptions; supports differential-rate review | E | 174 |
| `used_credit_report_id`, `used_credit_score_id` | Id, Id | The credit report and the score that set these terms (revision 3). AR-18 reads them | M | 174 |

`FEE`:

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `fee_type`, `amount`, `payee_party_id` | Code, Money, Id | | M | 026 |
| `paid_by`, `paid_to_category` | Code | Paid to: `creditor`, `affiliate`, `third_party` | M | 026 |
| `finance_charge` | Bool | Derived from Reg Z finance-charge rules. See the table below | D | 050 |
| `origination_charge_for_eir` | Bool | Any one-time charge paid to the lender for making the loan, including points (§ 617.7115). See the table below | D | 093 |
| `tolerance_bucket` | Code | `zero`, `ten_percent_aggregate`, `no_limit` | D | 077 |
| `consumer_may_shop`, `on_provider_list` | Bool, Bool | Feed the bucket | M | 077 |
| `disclosure_section` | Text | Loan Estimate section for the fee | M | 057 |
| `tolerance_evidence` | Record | Required-service status, list delivery, provider choice, payee relationship and estimate basis | E | 077 |
| `estimate_history[]` | Record | Each disclosed amount with disclosure id and changed-circumstance id | E | 068, 077 |
| `imposed_at` | Timestamp | Must not precede intent to proceed, except a bona fide credit report fee | M | 058 |
| `accounting_treatment` | Code | `deferred_net`, `recognized_at_origination`, `pass_through` | M | 185, 208 |

Current implementation derivation of the two fee flags (to be replaced by the planned § 1026.4 classification in section 8). **[U]** The table is a working assumption of the proof of concept. It is keyed by `paid_by` and `paid_to_category`, not by `fee_type`. The cases of § 1026.4 (for example a charge that all applicants pay, a bona fide fee, a real estate charge) are not covered one by one.

| Fee | `finance_charge` | `origination_charge_for_eir` |
|---|---|---|
| Paid to the creditor | true | true |
| Paid to an affiliate | true | false |
| Paid to a third party (appraisal, credit report, title, recording) | false | false |
| Paid by the seller or by the lender | false | not applicable |

A creditor fee that is not a finance charge is shown as one. This is the more restrictive reading for the APR: it raises the APR. A user with the compliance role may override a derived flag. The override is an approved `Determination` override (3.9), never an edit of the fact. Counsel must confirm the table and add the cases of § 1026.4 that the product must cover.

`STOCK_PURCHASE`:

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `stock_class`, `shares`, `amount` | Code, Decimal, Money | Required investment under the institution's bylaws | M | 091 |
| `funding_method` | Code | `cash`, `added_to_loan` | M | 092 |
| `included_in_eir` | Bool | True when purchased in connection with this loan (§ 617.7110) | D | 093 |
| `at_risk_disclosure_id` | Communication | Statement that stock is at risk and retired only at board discretion | M | 092 |

`CREDIT_ENHANCEMENT` (027) belongs to a credit request. It records the provider or guarantor, protected obligor and identified obligation, kind of support, covered amount or percentage and its base, applicable conditions, effective and end dates, and supporting agreement. If both amount and percentage are recorded, they must agree for the identified exposure and terms. An aggregate balance alone does not identify the protected obligation. Record the actual liability, not the full loan by default. Keep changes, ends and supporting versions. Separately document why a guarantee is requested. A signature needed only to reach collateral is not itself a guarantee record or personal liability. Unknown terms cannot establish exclusions or give credit for protection. These evidence and consistency controls are **[P: demo working choice; counsel to confirm]**. Capital recognition of enhancements stays outside scope (OI-11).

#### 3.8 Monitoring information (108, 109, 121–127)

Held in a separate, access-restricted store keyed by `application_id` and `party_id`.

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `ethnicity[]`, `race[]` | Code | Aggregate categories; or Reg C Appendix B disaggregated categories when HMDA applies | M | 108, 122 |
| `sex` | Code | | M | 108, 122 |
| `marital_status` | Code | `married`, `unmarried`, `separated`. Reg B monitoring only | M | 123 |
| `age` | Int | Derived from `date_of_birth` at application date | D | 108, 123 |
| `applicant_declined[]` | Bool per item | Recorded when the applicant chooses not to furnish | M | 125 |
| `collected_by_observation_or_surname` | Bool per item | In-person applications where the applicant declined | M | 126 |
| `voluntary_notice_given_at` | Timestamp | Applicant told the information is requested for monitoring and is not required | M | 124 |

- **MI-1 (M).** Whether to request is decided by AR-07 and AR-08, never by staff discretion.
- **MI-2 (E).** No underwriting, pricing or decision rule, screen or report may read this store. Read access is limited to compliance reporting roles, and every read is logged. Supports 127.


**Revision 5 evidence.** The supported store checks that the recipient is an individual applicant, co-applicant, borrower or co-borrower. An unknown role or party kind is review; a refused write is logged without its values. HMDA alone does not authorize the separate Regulation B marital-status monitoring field or its decline record. Observation is recorded only for ethnicity, race and sex. The restricted per-person collection context records staff-observed channel and presence; online video, online without video and an absent co-applicant are distinct. A conflict or unknown channel stays review. The locked HMDA snapshot retains the fact version. These controls do not establish that an earlier inquiry was lawful or unlawful. [VMI evidence limits](./issues/audit-vmi-transfer-boundaries.md).

#### 3.9 Determination (030 and every "classification" requirement)

| Attribute | Type | Rule or values | Cl |
|---|---|---|---|
| `determination_id` | Id | | E |
| `rule_id`, `rule_version` | Code | Section 5 | E |
| `subject` | Ref | Application, credit request, party or collateral | E |
| `outcome` | Code | Rule-specific; always includes `indeterminate` when a needed fact is missing | D |
| `missing_facts[]` | Ref | What is needed to resolve `indeterminate`; raises a task | D |
| `inputs_snapshot` | Record | The fact versions and parameter versions used | E |
| `rationale` | Text | Generated, citing the governing paragraph. The citation links to an official public source (7.5) | E |
| `evaluated_at` | Timestamp | | E |
| `override` | Record | Outcome, reason, approver, authority. Requires an approver different from the requester. A request can also be refused (see below); a refused request stays in the history | E |

- **DT-1 (D).** `indeterminate` is treated as the most restrictive outcome for gating. A loan cannot close on an unresolved determination.

Refusal of an override (added in revision 3). A second user, who is not the user who asked, can refuse an override request. The record of the refusal keeps the user, the time and the reason. The request stays in the history. A refused request has no effect: the outcome of the rule does not change. A request that nobody approves or refuses has no effect either. **[P: owner decision 2026-12-08; counsel to confirm]**


**Revision 5 examiner evidence.** The compliance file separates exact-source comparisons, missing evidence and checks not run. A supported comparison identifies the same request and fact version, or the same request-scoped consummation event and loan fact; it retains each source and recorded time. A mismatch needs review and does not identify which value is correct. This institution evidence check is not a new legal evaluator or a completeness score. [Cross-regime evidence limits](./issues/audit-cross-regime-evidence.md).

#### 3.10 Event, deadline, communication, document (021, 029, 056–082)

`EVENT` (append-only):

| Attribute | Type | Rule |
|---|---|---|
| `event_type` | Code(EventType) | Section 6.2 |
| `occurred_at` | Timestamp | When it happened in the world |
| `recorded_at`, `recorded_by` | Timestamp, Id | When the system learned of it. Both are kept; deadlines run from `occurred_at` |
| `evidence_document_ids[]` | Id | |

`DEADLINE`:

| Attribute | Type | Rule |
|---|---|---|
| `deadline_rule_id` | Code | Section 7.2 |
| `trigger_event_id` | Id | |
| `due_at` | Date | Computed with the calendar the rule names |
| `status` | Code | `open`, `met`, `missed`, `waived`, `not_applicable` |
| `satisfied_by_event_id` | Id | |
| `class` | Code | M or O |

`COMMUNICATION` (every disclosure, notice and delivery of a document):

| Attribute | Type | Rule |
|---|---|---|
| `template_id`, `template_version` | Code | Section 8 |
| `recipient_party_id` | Id | |
| `method` | Code | `in_person`, `us_mail`, `courier`, `electronic`, `oral` |
| `sent_at` | Timestamp | Placed in the mail or transmitted |
| `received_at`, `receipt_basis` | Timestamp, Code | `actual` (with evidence) or `presumed` (computed by rule) |
| `e_consent_id` | Id | Required when `electronic` to a consumer |
| `content_document_id` | Id | The exact rendered content, immutable |
| `data_snapshot` | Record | The values printed, for later reconciliation |

`DOCUMENT`: `document_id`, `document_type`, `received_or_generated_at`, `source`, `effective_date`, `expires_at`, `verification_status`, `hash`, `retention_class`, `legal_hold`.

#### 3.11 Credit decision, approvals and exceptions (022, 023, 042, 046, 198–200)

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `decision` | Code | `approve`, `approve_reduced`, `counteroffer`, `deny` | M | 022 |
| `decided_at`, `decided_by[]` | Timestamp, Id | | M | 021, 198 |
| `authority_basis` | Ref | Delegation row that authorized the approver at this exposure and risk level | M | 199 |
| `adverse_reasons[]` | Code(DenialReason) | Specific, principal reasons actually relied on, ranked. Not "internal standards" or "failed to score" | M | 023 |
| `counteroffer_terms`, `counteroffer_expires_at` | Record, Date | | M | 063 |
| `risk_rating` | Code | Decision grade on the 14-grade PD scale, with supporting analysis. Grade 1 is strongest and 14 weakest. Delegation uses the same ordering. **[P: owner decision 2026-12-09; counsel to confirm]** | M | 042, 043 |
| `pd_rating` | Code | Explicit PD grade 1 through 14, with the assessed borrower and evidence identified. It cannot identify a borrower by position alone. **[P: owner decision 2026-12-09; counsel to confirm]** | M | 042, 043 |
| `lgd_rating` | Code | Legacy numeric 1 through 5 only. Keep the as-recorded value, with no conversion into a facility tier. **[U]** | M | 042, 043 |
| `reasons_reviewed_by` | Record | List of user IDs who reviewed the adverse reasons against the file. G-04 needs one user who is not in `decided_by` | E | 023 |
| `underwriting_standard_results[]` | Record | Standard, measured value, threshold, met | M | 039 |
| `exceptions[]` | Record | Standard not met, compensating factors, approver | M | 046 |
| `conditions[]` | Record | Condition, due stage, satisfied at, evidence | E | 201 |
| `decision_basis` | Code | `scored`, `judgmental`. See the scored path below | M | 042 |
| `credit_narrative` | Text | The text of the analyst that supports the decision. Record the author identity in provenance (`collected_by`) with an allowed source kind, not `system_derived`. It does not replace the analysis document of `risk_rating` | M | 042 |
| `credit_reports_used` | Record | The credit reports and scores that the decision used | M | 173 |

The decision grade and `delegation.weakest_risk_rating` use the same 1–14 order. A worse numerical grade fails that grade limit. Effective date, exposure, exception authority and separation checks still apply independently. The grade threshold is local policy, not a rule that federal law fixes at a particular grade (§ 614.4150(e)). **[P: owner decision 2026-12-09; counsel to confirm]**

A scoped `CREDIT_RISK_ASSESSMENT` links one assessed borrower to one request, with the grade, assessment date, source and analysis. A facility LGD tier measures loss on that facility given default, not borrower PD. Actual asset classification is supported by evidence for the exposure. Record who made it and why, including the basis for any difference from the nominal demo map. Do not assign one borrower's assessment to a different borrower, infer an LGD from an old numeric grade, or treat a nominal map as an actual classification. Show missing evidence as review, not as a filed classification or numeric estimate. Split classifications of portions and exact System calibration are not modeled **[U]**. A payment guarantee and a collection guarantee can have different PD/LGD and classification effects. **[P: demo working choice; counsel to confirm]** [FCA risk-identification FAQ, questions 16–17](https://www.fca.gov/bank-oversight/guidance-faqs/risk-identification).

Scored path (added in revision 3). An institution can use a scorecard for small requests. The limits, the score model and the use of a scorecard are institution policy **[P: adopted for the proof of concept; counsel to confirm]** (`docs/institution/decisions.md`, P-15).

- The scorecard gives a recommendation (`approve`, `refer`, `decline` or `not_scored`). It does not decide. A user with delegated authority records each decision. IC-1, IC-2, CD-1, CD-2 and G-03 apply with no change.
- The total of all credit requests of the application counts against the limit of the scorecard. The lowest score of the borrowers decides. Only a score of the model and version that the limits were set for counts. The institution has set no maximum age of a report **[P: open]**.
- A `scored` decision is `approve` or `deny`, equal to the recommendation, and each borrower who is an individual has a score. Each other decision is `judgmental`. The result `refer` gives a `judgmental` decision.
- A `scored` decision uses the reports that the scorecard read. It records them in `credit_reports_used`.
- The reasons of a scored denial are the key factors of the lowest score, each as a specific code. "Failed to score" is not a reason.
- A `judgmental` decision has a credit narrative. The system shows when it is absent. The specification makes no gate of it.
- The source of a narrative (F-1) is the person who wrote it, also when only one act can write it.

A decision of the credit review committee (DL-21, N-09) is not a `credit_decision`. It is an event `committee_decision_made` with a payload: the outcome (denial upheld or denial reversed), the ranked reasons for an upheld denial, and the deciding users. It needs no risk rating and no gate G-03. The first `action_taken` stays (WF-2). A reversal returns the application to underwriting, where a new `credit_decision` is recorded as usual. N-09 reads this event, not the latest `credit_decision`.

The rows of `underwriting_standard_results[]` and `exceptions[]` come from the caller. The specification names no standard and no threshold. The institution must set them **[P]**; the proof of concept does not compute them. An exception is recorded before the decision, with its reason. A compensating control is recorded with its approver in one act, and the approver is not the recorder (CD-2). The reviewer of the adverse reasons is added by a separate act (G-04).

- **CD-1 (M).** § 614.4150(i) requires documentation, for each loan, of compliance with underwriting standards or of the compensating factors. A decision cannot be recorded with an unmet standard and no exception record. **[V]**
- **CD-2 (E).** The decider may not be the same user who entered the financial facts or ordered the valuation unless a compensating-control record exists. Supports 200. The choice of the valuation that a decision relies on is part of the duty to order it (7.4, IC-2). **[P: owner decision 2026-12-08; counsel to confirm]**

#### 3.12 Flood determination and insurance (151–165)

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `sfhdf_document_id` | Id | Standard Flood Hazard Determination Form, completed | M | 152 |
| `determination_date`, `vendor`, `life_of_loan_tracking` | Date, Text, Bool | | M | 152, 165 |
| `nfip_community_number`, `map_panel`, `panel_effective_date`, `flood_zone` | Text, Date, Code | | M | 153 |
| `in_sfha` | Tri | Building or mobile home is or will be in a special flood hazard area | M | 154 |
| `community_participates` | Tri | Whether NFIP insurance is available | M | 155 |
| `required_coverage` | Money | AR-16 | D | 160 |
| `notice_communication_id` | Id | With record of receipt | M | 163 |
| `escrow_required`, `escrow_exception_basis` | Bool, Code | AR-16 | D | 164 |

`INSURANCE_POLICY` (one or more for each collateral; the one `policy` record of the first version is split into these attributes):

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `carrier`, `policy_number` | Text, Text | | M | 161 |
| `policy_kind` | Code | `nfip`, `private` | M | 161 |
| `coverage_type` | Text | `hazard` or `flood`. A policy with no value is a flood policy. G-06 looks for a hazard policy | E | 161 |
| `building_coverage`, `contents_coverage`, `deductible` | Money, Money, Money | | M | 161 |
| `effective_date`, `expiry_date` | Date, Date | First and last day of the cover | M | 161 |
| `mortgagee_clause` | Text | | M | 161 |
| `private_policy_basis` | Code | `compliance_aid_statement`, `mandatory_acceptance_reviewed`, `discretionary_acceptance`, `mutual_aid` | M | 162 |

#### 3.13 Loan, disbursement and origination snapshot (002, 183–215)

All attributes of `LOAN` and `DISBURSEMENT` have class E (evidence) in the proof of concept. The types are working choices.

`LOAN`:

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `loan_id` | Id | The key of the loan | E | 002 |
| `note_id`, `commitment_id` | Id, Id | The executed note and the commitment | E | 002, 201, 202 |
| `consummated_at`, `booked_at` | Timestamp, Timestamp | EV-16 and EV-18 | E | 021 |
| `gl_account_map` | Record | General ledger accounts of the loan | E | 205 |
| `call_report_category` | Text | | E | 217 |
| `accounting_classification` | Text | | E | 204 |
| `amortized_cost_basis`, `deferred_fees_net`, `unfunded_commitment` | Money, Money, Money | | E | 183, 185, 187 |
| `cecl_segment`, `cecl_method_version` | Text, Text | | E | 190, 195 |
| `origination_vintage` | Year | | E | 196 |
| `participation_sold[]` | Record | Purchaser, share, recourse | E | 210, 222 |
| `risk_weight` | Decimal | Percent | E | 220 |
| `exposure_amount` | Money | | E | 219 |
| `ybs_young`, `ybs_beginning`, `ybs_small` | Bool, Bool, Bool | Copied at booking from the current AR-14 determination | E | 095, 096, 097 |

`DISBURSEMENT`:

| Attribute | Type | Rule or values | Cl | Req |
|---|---|---|---|---|
| `amount` | Money | | E | 184 |
| `payee`, `payee_verification` | Text, Text | | E | 203 |
| `authorized_by`, `released_by` | Id, Id | `released_by` must differ from `authorized_by` | E | 203, 200 |
| `released_at` | Timestamp | | E | 203 |
| `nominal` | Bool | A nominal advance. G-06 needs no verified contributed capital for it. Absent means not nominal | E | 145 |
| `purpose_allocation_id` | Id | The use of proceeds that the disbursement serves | E | 008 |
| `value_date`, `gl_posting_id` | Date, Id | | E | 206 |

Requirements that have no attribute here: 186, 189, 191 to 194, 209, 211 to 216, 218, 221 and 223 to 225. A report or a control computes them from the attributes above, or they wait for the data dictionaries of OI-11. Requirements 201 to 202 are the controls IC-3.

`ORIGINATION_SNAPSHOT` (written once at booking; immutable): the fact versions, determinations, ratings, ratios, valuation relied on, YBS flags, pricing and the approved-terms record as they stood at origination. Supports 103, 197.

Content shape of the snapshot (JSON). The reports read these keys and no others:

- `determinations`: a list of `{rule_id, details, determination_id}`. The AR-14 entry holds `young`, `beginning` and `small` in `details`. `determination_id` is optional.
- `term_sets.booked`: `{amount, rate}`, each as the text of a Decimal.

A snapshot with no AR-14 flags or no booked amount is not counted by the YBS report; the report lists its loan ID as unflagged. The booking date of a loan is the date part of the time that the snapshot was written.

#### 3.14 Attributes that the rules and gates read (added in revision 1)

The build found these attributes. A rule or a gate reads each one, and no table above named it. Each follows the fact pattern in 0.4. A flag that claims an exemption counts as false when it is absent: this is the more restrictive reading. An empty **Req** cell means that no requirement states the fact plainly; the fact serves the rule that the last column names.

| Entity | Attribute | Type | Cl | Req | Meaning | Rule |
|---|---|---|---|---|---|---|
| `credit_request` | `primary_purpose_analysis` | Record | M | 009 | Documented conclusion of a named person on the primary purpose: `conclusion`, `reasons`, `analyst_user_id` | AR-01 |
| `credit_request` | `reverse_mortgage` | Bool | M | | Reverse mortgage. Outside TRID. Exempt from HPML escrow and appraisal rules | AR-04 |
| `collateral` | `cooperative_unit` | Bool | M | | Cooperative unit. TRID covers it | AR-04 |
| `credit_request` | `bridge_loan` | Bool | M | 131 | Temporary financing to acquire a dwelling. A term of 12 months or less is exempt from HPML escrow and appraisal rules | AR-05 |
| `credit_request` | `initial_construction_of_dwelling` | Bool | M | 131 | The loan finances the initial construction of a dwelling | AR-05 |
| `credit_request` | `pace_financing` | Bool | M | 131 | Property Assessed Clean Energy financing | AR-05 |
| `credit_request` | `qualified_mortgage` | Bool | M | 135 | Qualified mortgage. Exempt from the HPML appraisal rule | AR-05 |
| `credit_request` | `streamlined_refinance` | Bool | M | 135 | Refinance that meets § 1026.35(c)(2)(vii) | AR-05 |
| `credit_request` | `temporary_financing` | Bool | M | | Financing to be replaced by permanent financing. Excluded from HMDA | AR-08 |
| `credit_request` | `fiduciary_capacity` | Bool | M | | The institution acts as fiduciary. AR-08 intake exclusion; G-08 reviews a non-originated final action | AR-08 |
| `collateral` | `population_of_place` | Int | M | 089 | Population of the place of the rural home | AR-10 |
| `collateral` | `moderately_priced` | Tri | M | 089 | Evidence that the dwelling is moderately priced for its area (§ 613.3030(a)(4)) | AR-10 |
| `party` | `owns_agricultural_land`, `produces_agricultural_products` | Tri, Tri | M | 084 | Facts of the farmer or rancher test | AR-10 |
| `party` | `pm_eligible_ownership_pct` | Ratio | M | 088 | Processing or marketing: share that eligible borrowers own | AR-10 |
| `party` | `pm_eligible_voting_or_management_control` | Tri | M | 088 | Processing or marketing: eligible borrowers hold voting or management control | AR-10 |
| `party` | `pm_throughput_supplied_pct` | Ratio | M | 088 | Processing or marketing: share of throughput that eligible owners supply | AR-10 |
| `party` | `pm_board_or_management_representation` | Tri | M | 088 | Processing or marketing: eligible borrowers hold board or management seats | AR-10 |
| `party` | `pm_direct_extension_of_eligible_operation` | Tri | M | 088 | Processing or marketing: a direct extension of an eligible operation | AR-10 |
| `party` | `furnishes_farm_related_services` | Tri | M | 088 | The party furnishes services directly related to agricultural production | AR-10 |
| `party` | `farm_related_service_income_share` | Ratio | M | 088 | Share of annual income from farm-related services | AR-10 |
| `party` | `other_fcs_rural_home_loan` | Tri | M | 089 | Another rural home loan is outstanding in the System | AR-10 |
| `party` | `farming_posture` | Code | M | 085 | Underwriter classification under § 613.3005 (set `party.farming_posture`, section 4) | AR-11 |
| `application` | `speculation_attestation` | Tri | M | 087 | Y: speculation is not a primary factor. N: it is | AR-11 |
| `application` | `territory_notice_sent_on`, `territory_concurrence_received_on` | Date, Date | M | 090 | Dates of the notice to other System institutions and of their concurrence | AR-12 |
| `application` | `territory_board_policy_basis` | Text | M | 090 | Board policy and the conditions of § 614.4070(c) that permit credit wholly outside the territory | AR-12 |
| `credit_request` | `transaction_value` | Money | M | 016 | Value of the real estate-related transaction (§ 614.4240). Without it the loan amount is used | AR-13 |
| `collateral_link` | `appraisal_exemption_claimed` | Code | M | 046 | The exemption of § 614.4260(c) that the institution claims for this lien (set `valuation.appraisal_exemption_basis`). The basis must be in the file | AR-13 |
| `credit_request` | `expected_closing_date` | Date | E | | Planned loan transaction date. Rules that test a date use it. DL-27 is due `flood_notice_lead_days` before it. Without it a rule uses the evaluation date and DL-27 has no `due_at` | AR-14, DL-27 |
| `party` | `existing_exposure` | Money | M | 044 | Unpaid principal, undisbursed commitments and purchased interests, less the exclusions of § 614.4358(b). A stand-in for a portfolio query | AR-15 |
| `party_relationship` | `control_condition_met` | Tri | M | 044 | A control condition of § 614.4359(a)(3) exists beside the voting share | AR-15 |
| `credit_request` | `home_equity_line` | Bool | M | 164 | Open-end line secured by a dwelling. A flood escrow exception | AR-16 |
| `collateral` | `state_owned_self_insured` | Bool | M | 157 | State-owned property under an approved self-insurance policy. Exempt from flood insurance | AR-16 |
| `collateral` | `association_paid_flood_policy` | Bool | M | 164 | A condominium or homeowners association pays the flood premium. A flood escrow exception | AR-16 |
| `collateral_link` | `senior_lien_flood_coverage_adequate` | Tri | M | 164 | Subordinate lien: the senior lien holder already requires adequate flood insurance | AR-16 |
| `collateral_link` | `lien_position_confirmed` | Bool | E | 015 | Lien position confirmed at closing from title evidence. G-06 needs it on each link | G-06 |
| `pricing_terms` | `materially_less_favorable_terms` | Tri | M | 174 | Terms are materially less favorable than the most favorable terms available to a substantial proportion of consumers | AR-18 |
| `credit_request` | `adc_for_income_producing_property` | Tri | M | 137, 138 | The loan primarily finances acquisition, development or construction to make the property income-producing | AR-19 |
| `credit_request` | `dwelling_share_of_collateral_value` | Ratio | M | 141 | For 1–4 family residential property: the dwelling share of the appraised collateral value | AR-19 |
| `credit_request` | `cash_flow_supports_permanent_financing` | Tri | M | 142 | Cash flow of existing income-producing property supports permanent-financing criteria | AR-19 |
| `credit_request` | `ltv_within_supervisory_limit` | Tri | M | 144 | The loan-to-value ratio is within the limit of 12 CFR Part 628 Appendix A | AR-19 |
| `credit_request` | `as_completed_value` | Money | M | 143 | Appraised value of the project as completed | AR-19 |
| `credit_request` | `borrower_contributed_capital` | Money | M | 145 | Cash, unencumbered readily marketable assets, paid development expenses or contributed real property | AR-19 |
| `credit_request` | `contribution_before_first_advance` | Tri | M | 145 | The contribution came before any advance that is not nominal | AR-19 |
| `credit_request` | `capital_retention_required_by_contract` | Tri | M | 147 | The contract requires the capital to stay in the project until reclassification | AR-19 |

Also added: `credit_decision.reasons_reviewed_by` (3.11), `insurance_policy.coverage_type` (3.12), and `disbursement.nominal`, `disbursement.released_at` and `loan.ybs_*` (3.13).

#### 3.4 MLA request and per-consumer evidence (240–247)

The following request-level records are versioned evidence, not blanket legal conclusions. Each relevant item carries its source, date, authenticated recorder and exact request and consumer identity where applicable. Record versions and prior decisions remain auditable. Collection and access remain subject to existing roles.

| Attribute | Type | Obligation | Meaning |
| --- | --- | --- | --- |
| `mla_transaction_evidence` | Record | E | Consumer purpose, financing, secured-property identity, purchase allocations, applicable exclusion evidence and sources. |
| `mla_consumer_checks` | Record | E | Per-consumer actual-status evidence and distinct source/method/result, check and response timestamps, initiation/application or offer/response links and maintained-record identity; mark simulation. |
| `mla_mapr_evidence` | Record | E | Cash flows and itemized charges, inclusion/exclusion basis and source version; retain enough precision to compare to the cap. |
| `mla_terms_evidence` | Record | E | Contract-specific facts for each prohibition and any applicable exception. |
| `mla_disclosure_evidence` | Record | E | Per-recipient actual retainable written delivery and oral delivery or qualified toll-free provision; exact content, method, source and timestamps. |

Fields within a record do not substitute for the underlying auditable evidence. Fictional-source checks are simulation, never a real DoD or bureau safe-harbor claim.

### 4. Code sets

Codes are versioned. Where a regulator publishes codes, store the internal code and map to the external one; do not store only the external code. HMDA numeric codes below are **[U]** and must be checked against the current Filing Instructions Guide.

| Set | Values |
|---|---|
| `PartyRole` | `applicant`, `co_applicant`, `borrower`, `co_borrower`, `guarantor`, `collateral_owner`, `authorized_signer`, `beneficial_owner`, `seller`, `settlement_agent`, `evaluator`, `territory_notice_institution` (revision 2: a `legal_entity` that receives N-11; staff identify the complete set on the application, the send stops if none is identified, and a compliance user verifies the list before delivery **[U]**) |
| `EntityType` | `sole_proprietorship`, `general_partnership`, `limited_partnership`, `llc`, `corporation`, `s_corporation`, `cooperative`, `trust`, `estate`, `tribal_entity`, `government`, `other` |
| `AppStatus` | See Section 6.1 |
| `ActionTaken` | `originated` (1), `approved_not_accepted` (2), `denied` (3), `withdrawn` (4), `closed_incomplete` (5), `purchased` (6), `preapproval_denied` (7), `preapproval_approved_not_accepted` (8) |
| `UseOfProceeds` | `purchase_real_estate`, `purchase_dwelling`, `construct_dwelling`, `improve_dwelling`, `construct_farm_improvements`, `develop_land`, `refinance_debt`, `operating_inputs`, `livestock`, `machinery_equipment`, `working_capital`, `processing_marketing`, `farm_related_service`, `family_living`, `stock_purchase`, `closing_costs`, `other` |
| `CollateralType` | `farm_real_estate`, `dwelling_1_4`, `multifamily`, `manufactured_home`, `commercial_real_estate`, `unimproved_land`, `equipment`, `livestock`, `crops`, `inventory`, `receivables`, `securities`, `government_guarantee`, `stock_in_institution`, `other` |
| `DenialReason` | Internal set of specific reasons, each mapped to: (a) Reg B sample-form wording, (b) HMDA reason code, (c) FCRA key-factor linkage. Must include `collateral_value`, `repayment_capacity`, `credit_history`, `insufficient_information`, `ineligible_borrower_part_613`, `out_of_territory`, `lending_limit`. Each key factor of a score that the lender relies on has its own code, with the same three mappings (revision 3) |
| `VerificationStatus` | `stated`, `documented`, `verified_third_party`, `waived_by_policy`, `failed` |
| `EligibilityClass` | `farmer_rancher_aquatic` (§ 613.3000), `processing_marketing` (§ 613.3010), `farm_related_service` (§ 613.3020), `rural_home` (§ 613.3030), `similar_entity_participation` (§ 613.3300; not granted by AR-10, see there), `ineligible` |

Sets for the `Code` attributes of section 3 that had no values (added in revision 1). The values are working values of the proof of concept **[U]**. A set that the institution defines **[P]** is marked so. The sets are named `<entity>.<attribute>`.

| Set | Values |
|---|---|
| `credit_request.product_id` **[P]** | `term_real_estate`, `rural_home`, `operating_line`, `equipment_term`, `other`. The institution owns its product catalogue |
| `credit_request.payment_frequency` | `monthly`, `quarterly`, `semiannual`, `annual`, `at_maturity` |
| `financial_statement.statement_type` | `balance_sheet`, `income_statement`, `cash_flow`, `tax_return` |
| `financial_statement.basis` | `cash`, `accrual` |
| `credit_report.permissible_purpose` | `credit_transaction`, `written_instruction`, `account_review`, `other` |
| `pricing_terms.index_name` **[P]** | `prime`, `sofr`, `treasury_constant_maturity`, `institution_cost_of_funds`, `other` |
| `pricing_terms.adjust_frequency` | `monthly`, `quarterly`, `semiannual`, `annual` |
| `fee.fee_type` **[P]** | `origination`, `application`, `appraisal`, `credit_report`, `flood_determination`, `title_insurance`, `recording`, `survey`, `other` |
| `fee.paid_by` | `applicant`, `seller`, `lender`, `third_party` |
| `stock_purchase.stock_class` **[P]** | `class_c_stock`, `participation_certificate`, `other` |
| `monitoring_information.sex` | `female`, `male`, `not_provided`. This is not enough when HMDA applies: Regulation C Appendix B needs more detail (see 3.8) |
| `flood_determination.flood_zone` | `a`, `ae`, `ah`, `ao`, `ar`, `a99`, `v`, `ve`, `x`, `d` |
| `flood_determination.escrow_exception_basis` | `none`, `business_agricultural`, `subordinate_senior_coverage`, `association_policy`, `home_equity_line`, `nonperforming`, `short_term`, `small_lender` |
| `insurance_policy.policy_kind` | `nfip`, `private` |
| `credit_decision.risk_rating` **[P]** | Grades 1 through 14. Same ordering for the decision and delegated grade limit (3.11). |
| `credit_decision.pd_rating` **[P]** | Grades 1 through 14 for the assessed borrower. |
| `credit_decision.lgd_rating` **[U]** | Historical grades 1 through 5. No conversion or new meanings. |
| `credit_risk_assessment.facility_lgd_tier` **[P] [U]** | `tier_1`, `tier_2`, `tier_3`, `tier_4`, `tier_5`, `tier_6`. Local placeholders for six distinct tiers. No meaning, external code or breakpoints are assigned. |
| `credit_risk_assessment.ucs_class` | `acceptable`, `special_mention`, `substandard`, `doubtful`, `loss`. Record the actual exposure class only with supporting analysis. |
| `credit_enhancement.enhancement_type` **[P]** | `guarantee`, `insurance`, `other`. The kind alone does not prove the liability or an exclusion. |
| `credit_enhancement.signature_basis` **[P]** | `needed_additional_party`, `permitted_business_relationship`, `voluntary`, `unknown`. Security-only actions remain separate. |
| `credit_request.industry_class` **[P]** | `agriculture`, `local_business`, `other_identified`. Fictional list. |
| `credit_request.commodity_class` **[P]** | `grain`, `livestock`, `other_identified`. Fictional list. |
| `credit_request.business_activity_class` **[P]** | `farm_operation`, `processing_marketing`, `other_identified`. Fictional list. |
| `document.document_type` | `application_form`, `identity_document`, `tax_return`, `financial_statement`, `appraisal_report`, `credit_report`, `flood_determination_form`, `title_evidence`, `note`, `notice`, `other`. DL-R3 also needs `preprinted_waiver_form`: a waiver that is a pre-printed form is refused. The reference data does not hold this value yet |
| `party.farming_posture` | `full_time`, `part_time`, `essentially_other_than_farming` (§ 613.3005) |

Nominal demonstration risk map **[P: owner decision 2026-12-09; counsel to confirm]**. It gives a starting class, not the actual asset classification or a nonaccrual or loss determination.

| PD grade | Nominal Uniform Classification System class |
|---|---|
| 1–9 | Acceptable |
| 10 | Special Mention (Other Assets Especially Mentioned) |
| 11 | Substandard, viable |
| 12 | Substandard, nonviable |
| 13 | Doubtful |
| 14 | Loss |

The range and labels match a first-party institution disclosure, not a federally mandated grade-to-class table. FCA guidance names PD 10 as Special Mention and PD 12 as nonviable Substandard. It does not make PD 12 automatically nonaccrual. The basis, thresholds and exact tier labels in the underlying System guidance remain unverified **[U]**. [AgFirst 2025 annual report, printed p. 54](https://www.agfirst.com/sites/default/files/PDFs/financials/2025%20AgFirst%20Farm%20Credit%20Bank%20Annual%20Report.pdf#page=62), [FCA risk-identification FAQ, questions 22 and 24](https://www.fca.gov/bank-oversight/guidance-faqs/risk-identification).

HMDA register file (added in revision 3). **[U]** This specification does not give the file layout, the codes or the full field list of the Filing Instructions Guide, and the internal codes do not cover all of them.

- A field with no value, or with no equal code, stays empty. The system writes no `NA`, no `Exempt` and no code that it must guess.
- The system lists each empty field. A file with such gaps is not ready to file.
- The register entry must keep which party is the applicant, so that applicant and co-applicant data are not mixed.
- The transmittal sheet data of the institution and its contact person are institution data (1.1).
- The register must keep each field of the HMDA Filing Instructions Guide (FIG) that applies to the institution. **[P: owner decision 2026-12-08; counsel to confirm]** The field list and the code lists, with the Regulation C Appendix B codes for ethnicity and race, are not yet in this specification. They are added after a check against the current guide (OI-09). The reference for that check is `plans/archive/role-pilot/reference/hmda-lar-fields.md`: the 2027 FIG, version 1.0, November 2026 (15 fields for the transmittal sheet and 110 for each entry), read on 2026-12-07 at https://ffiec.cfpb.gov/documentation/fig/2027/overview. Until the lists are added and checked, the file stays not ready to file.

**Revision 5 FIG validation boundary.** Signed relied-on income is rounded in thousands, including −12,500 to −13. V654 checks accepted signed-integer or authorized `NA` formatting. Unknown reverse-mortgage status remains review unless an independent basis supports `NA`. The V716 state/county prefix check is partial; county existence, address, tract and other unimplemented edits remain not run. Locked rows retain their original lineage. [HMDA evidence limits](./issues/audit-hmda-transfer-boundaries.md).

### 5. Applicability rules

Each rule is a pure function of facts and parameters. Output is a `Determination`. The order below is the dependency order.

```mermaid
flowchart TD
    F[Facts: parties, purpose allocation, collateral, terms] --> AR01[AR-01 Primary purpose]
    F --> AR02[AR-02 Dwelling flags]
    AR01 --> AR03[AR-03 Reg Z coverage]
    AR03 -->|covered| AR04[AR-04 TRID]
    AR03 -->|covered| AR05[AR-05 HPML]
    AR03 -->|not covered| AR09[AR-09 FCA EIR disclosure]
    AR01 --> AR06[AR-06 Reg B notice regime]
    AR02 --> AR07[AR-07 Reg B appraisal and monitoring]
    AR01 --> AR08[AR-08 HMDA]
    AR02 --> AR08
    AR01 --> AR10[AR-10 FCA eligibility class]
    AR10 --> AR11[AR-11 Scope of financing]
    F --> AR12[AR-12 Territory]
    F --> AR13[AR-13 Collateral evaluation type]
    F --> AR15[AR-15 Lending limit]
    AR10 --> AR14[AR-14 YBS]
    F --> AR16[AR-16 Flood]
    F --> AR17[AR-17 FCRA adverse action]
    F --> AR18[AR-18 Risk-based pricing]
    AR01 --> AR19[AR-19 HVCRE]
    AR01 --> AR20[AR-20 RESPA]
    AR04 -. integrated disclosure route only .-> AR20
```

#### AR-01 Primary purpose (009) **[V for the exemption text; U for the commentary factors]**

- Inputs: purpose allocation rows; borrower kind.
- Output: `agricultural`, `business_commercial` or `consumer`, plus the allocation shares.
- Rule: the class holding the majority of proceeds, unless a documented analysis concludes otherwise. Where allocation is mixed, a named person records the primary-purpose conclusion and reasons.
- An allocation change after an analysis makes that analysis stale. AR-01 is `indeterminate` until a named person affirms it for the current allocation or records a replacement. Open a task assigned to that person. Reassess downstream rules after the valid analysis. **[P: owner decision 2026-12-09; counsel to confirm]**
- Cite: § 1026.3(a)(1); § 1003.3(c)(9)–(10).

#### AR-02 Dwelling flags (014, 033)

Outputs four independent Booleans from structure facts: `dwelling_reg_b` (residential structure, 1–4 units, attached to real property or not, including manufactured homes), `dwelling_reg_c` (any residential structure including multifamily), `principal_dwelling_reg_z` (consumer's principal dwelling), `residential_improved_real_estate_flood`. **[V for Reg B and Reg C definitions]**

#### AR-03 Regulation Z coverage **[V]**

| Condition | Outcome |
|---|---|
| AR-01 is `agricultural` or `business_commercial` | Exempt, § 1026.3(a)(1) |
| Borrower is not a natural person | Exempt, § 1026.3(a)(2) |
| Otherwise | Covered |

#### AR-04 TRID **[V]**

Covered when all hold: AR-03 covered; `credit_form = closed_end`; secured by real property or a cooperative unit; not a reverse mortgage (§ 1026.19(e)(1)(i)). A manufactured home that is not real property is outside TRID but remains under Reg Z and may be an HPML.

#### AR-05 HPML (128–136) **[V]**

- HPML when: AR-03 covered; closed-end; secured by the consumer's principal dwelling; and `rate_spread` meets the threshold for lien position and size, with APOR taken as of `rate_set_date` and the conforming limit in effect on that date.
- Report HPML status separately from the second-appraisal result. A covered purchase with missing seller acquisition or consumer contract facts has a `pending` second-appraisal result. A refinance or documented exception does not wait for seller facts. Pending does not satisfy G-05: before extending credit, obtain the extra appraisal if the creditor cannot demonstrate that it is not required. Escrow and the first appraisal use their own applicability and exemptions; neither waits for the flip facts. HPML status does not itself establish either duty. **[P: owner decision 2026-12-09; counsel to confirm]**
- **Escrow (131):** required before consummation for a first-lien HPML, unless: cooperative shares; initial construction of a dwelling; bridge loan of 12 months or less; reverse mortgage; PACE; or the institution-level small-creditor exemption applies (§ 1026.35(b)(2)).
- **Appraisal (135, 136):** written appraisal by a certified or licensed appraiser with an interior visit, before consummation, unless exempt under § 1026.35(c)(2): qualified mortgage; amount at or below the annual threshold; secured by a mobile home, boat or trailer; initial construction; bridge loan of 12 months or less for acquiring a principal dwelling; reverse mortgage; qualifying streamlined refinance; or the manufactured-home alternatives.
- **Second appraisal (133, 134):** for an acquisition of the principal dwelling when the seller acquired it 90 or fewer days before the consumer's contract and the price is more than 10% higher, or 91–180 days and more than 20% higher. Different appraiser; no charge to the consumer for the second.

AR-05 reads the supported AR-22 portfolio QM result for the QM appraisal exemption. An ATR exemption alone does not prove this exemption. A transaction exempt from ATR may independently meet applicable QM criteria; agency and ATR-exempt criteria not modeled here require review. Do not infer that such loans are ineligible for the exemption. Other appraisal exemptions remain separate.


**Revision 5 implementation boundary.** The supported appraisal-disclosure clock uses the creditor's general business days. A no-second-appraisal conclusion needs the current scoped prior-sale review and its supporting evidence; a missing or conflicting basis remains pending. Electronic appraisal-copy delivery requires the recipient-specific electronic evidence. [HPML evidence limits](./issues/s12-hpml-transfer-boundaries.md).

#### AR-06 Regulation B notice regime (060–063) **[V]**

| Condition | Regime |
|---|---|
| AR-01 `consumer` | **A:** written notice within 30 days; reasons or right-to-reasons |
| Business or agricultural credit, applicant's gross revenue $1 million or less in the preceding fiscal year | **B:** same 30-day clock; action may be stated orally; right-to-reasons disclosure may be given at application |
| Business or agricultural credit, revenue over $1 million | **C:** notice within a reasonable time, oral or written; written reasons only on written request within 60 days |

FCA's § 617.7300 separately requires prompt **written** notice with specific reasons for every adverse credit decision. For an FCS lender the practical floor is therefore a written notice with reasons in all three regimes; the regime still controls timing and record retention. See N-01.

An application can hold several credit requests. If any credit request has AR-01 outcome `consumer`, the outcome is regime A and no revenue test runs (the most protective regime governs). An application with no borrower party is `indeterminate`: an empty revenue test never gives regime C. Regime C needs revenue over the breakpoint for each borrower party; one party at or below it gives regime B. **[U]** Adopted for the proof of concept; counsel to confirm.

#### AR-07 Regulation B appraisal copies and monitoring information **[V]**

- **Appraisal copies (064, 065):** applies when credit is to be secured by a first lien on a `dwelling_reg_b`. Purpose is irrelevant.
- **Monitoring information (121):** applies when the credit is primarily to purchase or refinance a `dwelling_reg_b` occupied or to be occupied by the applicant as a principal residence, and will be secured by that dwelling.


The request-level determination is not a record that a person was asked or answered. The separate restricted store applies the person and field checks in 3.8. A missing collection, a prohibited inquiry and an institution policy exception are not the same finding. The written-application and inquiry exceptions require separate proof. [VMI evidence limits](./issues/audit-vmi-transfer-boundaries.md).

#### AR-08 HMDA (105–120) **[V for transaction tests; institution test per OI-01]**

Reportable when the institution is a reporter for the credit form and the transaction is a closed-end mortgage loan or open-end line secured by a lien on a `dwelling_reg_c`, and none of these exclusions applies: unimproved land; temporary financing; under $500; primarily agricultural purpose, including a securing dwelling on real property used primarily for agriculture; primarily business or commercial purpose unless home purchase, home improvement or refinancing; fiduciary capacity; the purchase-related exclusions; below-threshold volume for that credit form.

The property-use test is independent of the use of proceeds. Record a reasonable basis for the primary use of the property. A farm address, a farmer or a dwelling alone does not establish it. Missing decisive evidence gives `indeterminate`. This exclusion does not decide Regulation B coverage (§ 1003.3(c)(9), comment 3(c)(9)-1).

Output also sets `collect_demographics` (drives 3.8) and `hmda_business_purpose_flag`. AR-08 retains the fiduciary intake classification. At lock, G-08 separately reviews a non-originated fiduciary final action; request-scoped EV-16 and matching loan evidence support an origination. A sibling request's event does not establish it. The documented exclusion route and its counsel review remain available. [HMDA evidence limits](./issues/audit-hmda-transfer-boundaries.md).

#### AR-09 FCA effective interest rate disclosure (071, 093) **[V]**

Required when AR-03 is "exempt." The EIR is computed by discounted cash flow including principal and interest, the cost of stock or participation certificates required in connection with the loan, and loan origination charges (§ 617.7125). When several loans close together, stock and charges are allocated among them by a documented method **[P]**.

Reading (revision 2). The pricing service reads the amounts recorded on each credit request. It does not infer a shared cost from an application ID or from equal amounts. A shared cost needs a record of the closing group, the costs that the group shares, and the per-loan share of each. The shares must sum to the original cost, and the working weights are the loan principals (OI-06). Requests on one application do not necessarily close together. For each group, record the borrower, simultaneous closing, eligible shared stock costs and origination charges, the policy version, and each loan share. Allocate stock costs only among loans that need stock; allocate shared eligible charges pro rata by principal. Charges for one loan stay with it. Reconcile each cost to its shares and include only costs within § 617.7115. Rounding must preserve the total. **[P: owner decision 2026-12-09; counsel to confirm]**

#### AR-10 Eligibility class (083–089) **[V]**

| Class | Test | Data needed |
|---|---|---|
| Farmer, rancher, aquatic producer | A "person" (citizen, permanent resident, qualifying visa holder, or legal entity formed under U.S., state or tribal law) who owns agricultural land or is engaged in producing agricultural products | 3.1 citizenship, formation; land ownership or production facts |
| Processing or marketing | One of the § 613.3010(a) paths: producer supplies some throughput; eligible borrowers own more than 50%; or own 50% or less with voting or management control; or own at least 25%, supply 20% or more of throughput and hold board or management representation; or direct extension of an eligible operation | Ownership graph (3.2); throughput percentages; governance facts |
| Farm-related service business | Furnishes services directly related to agricultural production. If more than 50% of annual income comes from those services, all farm-related activities may be financed; otherwise only the service activities | Income by activity, measured consistently on gross or net sales |
| Rural home | Individual, not a farmer; single-family, moderately priced dwelling in a rural area; owner-occupied principal residence; no other FCS rural home loan outstanding | Population of place; price evidence; occupancy; system-wide existing-loan check |
| Ineligible | None of the above | Deny with reason `ineligible_borrower_part_613` |

Similar entity participation (§ 613.3300) has no fact set and no decision table in this specification. A code set value is not evidence of eligibility, so AR-10 does not grant eligibility through this class. It still tests the classes in the table. A decision table for the class is a gap that counsel and the institution must close. (revision 2) **[U]**


**Revision 5 implementation boundary.** A direct extension of an eligible operation needs the documented assessment for that producer and operation; the statutory alternatives have their own bases and denominators. A bare direct-extension flag or an unknown assessment does not establish the route. The other proved routes remain independent. [Eligibility evidence limits](./issues/audit-elig-transfer-boundaries.md).

#### AR-11 Scope of financing and credit posture (084–087) **[V]**

- Classify the applicant under § 613.3005 as `full_time` (farming is the primary business and vocation), `part_time`, or `essentially_other_than_farming`. Inputs: agricultural versus nonagricultural income (086), time and management involvement (085).
- Output constrains purposes: full credit to creditworthiness for full-time; agricultural, mortgage and family needs for qualifying part-time; agricultural needs only where the applicant's business is essentially other than farming.
- Hard rule: no credit where investment in agricultural assets for speculative appreciation is a primary factor. Requires an explicit underwriter attestation.
- Portfolio checks, evaluated at approval: rural home loans not over 15% of total outstanding loans at the prior fiscal year end (§ 613.3030(d)(2)); processing and marketing loans to borrowers supplying under 20% of throughput are tracked against the district 15% limit (§ 613.3010(b)).


For the supported processing-purpose path, the throughput conclusion is tied to the same allocation or operation. Unknown and explicit negative evidence have different outcomes. Offer and closing check the current allocation facts, not only a stale prior result. Denial remains available. [Eligibility evidence limits](./issues/audit-elig-transfer-boundaries.md).

#### AR-12 Territory (090) **[V]**

| Operations financed | Requirement |
|---|---|
| Wholly within chartered territory | Permitted regardless of applicant residence |
| Headquartered in territory, partly outside | Permitted with **notice** to FCS institutions offering similar credit in the other territories |
| Headquartered outside, operations partly inside | Requires **concurrence** of those institutions |
| Wholly outside | Only under board policy and the further conditions of § 614.4070(c) |

Data: location of headquarters and of each financed operation; notice or concurrence record with date, counterparty and document.

Reading (revision 2). A financed operation is a property that a use of proceeds names (3.4). A property that only secures the loan is not an operation: the rule does not infer an operation from a lien alone. The county of a named property comes from its own record. If the named property has no county, the outcome is `indeterminate`. **[U]**


The supported closing review binds the financed operation, recipient and applicable notice or concurrence to the request. A missing file indicator is a review hold; it is not by itself proof of a past regulatory breach. The system does not independently establish the complete universe of institutions. [Territory evidence limits](./issues/audit-terr-scope-and-timing.md).

#### AR-13 Collateral evaluation type (016, 053) **[V]**

For each real estate-related transaction, with `transaction_value`:

| Condition | Requirement |
|---|---|
| Over $1,000,000 | Appraisal by a state certified appraiser |
| Over $250,000 up to $1,000,000 | Appraisal by a state licensed or certified appraiser |
| $250,000 or less | Valuation by a qualified evaluator |
| Business loan of $1,000,000 or less, not dependent on sale or cash rental of real estate as the primary repayment source | Valuation suffices |
| Lien taken in abundance of caution; lien not statutorily required and taken for other reasons; qualifying subsequent transaction; U.S. agency-guaranteed with conforming appraisal | Valuation suffices; exemption basis documented in the file |

The business-loan category under § 614.4240(e) is independent of AR-01 and the Regulation Z purpose flag. Test the primary repayment source for the § 614.4260(c)(2) business-loan exemption only when that exemption is asserted. If the category is unclear, do not grant that exemption; record the classification question for counsel. A consumer home transaction that does not assert the exemption does not wait for this source to determine the evaluation type. Other exemptions and the separate documentation duty of § 614.4265(c) retain their own tests. **[P: owner decision 2026-12-09; counsel to confirm]**

AR-05 can impose a stricter requirement on the same collateral; the stricter one wins. Where transaction value exceeds $250,000 and the real estate supports the principal repayment source, the income and debt-servicing capacity of the property must be documented (§ 614.4265(c)).


The supported abundance-of-caution path requires documented independent support for the same lien. A known mapped decision maker cannot complete the valuation as evaluator. A staff assessment is evidence of the review, not independent verification of its document. [Evaluation evidence limits](./issues/audit-cev-transfer-boundaries.md).

#### AR-14 YBS (095–104) **[V for the small test and entity look-through; U for exact age and experience wording]**

Three independent flags per loan, evaluated at the loan transaction date and frozen in the origination snapshot:

- Consider only parties with `signs_note = true` and primary liability. Guarantors never count.
- **Young / beginning:** true if any qualifying individual meets the age or experience test. For a closely held entity borrower, look through to owners with `material_influence = true`. Entities that are not closely held never qualify.
- **Small:** aggregate gross cash farm income of all primary obligors is under $350,000. Include only each party's share of income from operations it partly owns. If only the entity signs, use the entity's income. The attribute `gross_cash_farm_income` is derived from the agricultural income lines of the financial statement (3.6). The system derives it when the lines are recorded. A client cannot key it. A party with no agricultural income line has no value. Until a value exists, the outcome is `indeterminate` (DT-1). A person with authority may override it with the second-person approval of IC-2. **[U: the proof of concept uses this reading]**
- Store the evidence and the date; never recompute history (103).
- **YBS scope (revision 4).** Evaluate each credit request using borrower, lending authority, loan and record type, and the applicable filing-year instructions. AR-01 consumer purpose alone does not decide YBS scope. The demo rural-home loan to a verified non-farmer is `not_applicable`; no flags are assigned or counted for it. A possible eligible farmer loan or unknown classification is not excluded on consumer purpose alone; keep it `indeterminate` and block booking until resolved. Confirm classification and filing-year exclusions with counsel. **[U]** **[P: owner decision 2026-12-09; counsel to confirm]**
- **Shared receipts (revision 2).** The same receipts can be in the income facts of an entity and of its owner when both sign. The rule sums the recorded shares and does not deduct income because of an ownership link alone. This is the more restrictive reading for the small flag. To count shared receipts once, each income line needs the ID of the operation that earned it, and a rule must reconcile them. **[U]**


**Revision 5 implementation boundary.** Use the actual unique loan consummation date when it is available, otherwise the supported planned or evaluation date; resolve the policy parameters at that date. Preserve the original booked snapshot. A supported closely held sole entity's own income can establish Small independently of an individual's Young or Beginning flag. The 2024 BL-040 definitions and the forward FAQ interpretation use different effective periods; the 2026 entity interpretation is not applied to unsupported earlier dates. The current report selects booked loans by booking date for association data to the funding bank; it is a subset, not an annual portfolio filing. These are reporting classifications, not proof of program compliance. [YBS evidence limits](./issues/audit-ybs-classification-evidence.md).

#### AR-15 Lending limit and attribution (044, 045) **[V]**

- `borrower_total` = unpaid principal of all loans and leases + undisbursed commitments + purchased interests + loans attributed from related borrowers, less documented exclusions in § 614.4358(b) (U.S. government-guaranteed portions, interests sold without recourse, and others).
- Attribute a related borrower's loans when any of these holds: the borrower is liable (to the extent of liability, unless taken in abundance of caution); financial interdependence; control. Tests are in 1.2 and use 3.2.
- Block the commitment if `borrower_total` after the new commitment exceeds 15% of the lending limit base. A stricter internal hold limit is a **[P]** parameter.
- "Makes a loan" includes entering a commitment, advancing new funds, substituting a borrower, or adding another person's liability (§ 614.4350(c)). Each of those re-runs this rule.

Apply the signature rule separately from the exposure rule. If an individual applicant qualifies, do not require another person's signature on a credit instrument merely because of their relationship, subject to the specific exceptions in § 1002.7(d). If additional liability is actually necessary, the applicant may offer a spouse, but the creditor cannot require that spouse to be the additional party. A signature needed to make property available relies on an applicable-law basis and is not automatically a guarantee. For a qualifying business, the official commentary allows certain guarantees tied to the person's role or ownership. It does not automatically require the spouse of that guarantor. Joint applicants must have contemporaneous joint intent. **[V]** [Regulation B § 1002.7(d) and interpretation](https://www.consumerfinance.gov/rules-policy/regulations/1002/7/#d).

Apply the liability basis only to the actual primary or secondary liability under § 614.4359(a)(1)(i). An abundance-of-caution exception needs documented support for the same credit on the same basic terms without that guarantee. It does not negate a separately established control or financial-interdependence basis. Interruption of receipts must affect ability to service debts for the gross-receipts test, and commingling must materially affect survival or repayment. Test exclusions under § 614.4358 independently, not on a product name or a government guarantee flag alone. **[V]** The demo must show unresolved evidence separately from an established exception. **[P: demo working choice; counsel to confirm]** [FCA § 614.4359](https://www.ecfr.gov/current/title-12/section-614.4359), [FCA § 614.4358](https://www.ecfr.gov/current/title-12/section-614.4358).


A documented included guarantee that exceeds the provider's recorded exposure is a contradiction requiring review and blocks a proposed offer. It is not a proved violation or a missing-fact finding. An authorized denial remains available. The independent portfolio inventory and excluded portions remain separate evidence questions. [Lending-limit evidence limits](./issues/audit-llim-portfolio-boundaries.md).

#### AR-16 Flood (151–165) **[V]**

Determine coverage for the loan across the unique covered buildings and any separately identified pledged contents, not separately for each collateral link. Use one outstanding-principal cap against the combined documented insurable and applicable NFIP limits. Allocate coverage to each required building and to each proved pledged contents category. A policy's contents amount alone does not prove a pledge or its location. A positive total alone does not prove an allocation. This bounded reading uses the interagency flood Q&A and the evidence limits in [audit-fzd-transfer-boundaries](./issues/audit-fzd-transfer-boundaries.md). Building identity, documented scope and allocation are implementation controls **[P]**; unresolved property or policy scope remains review **[U]**.

1. If any collateral has a building or a mobile home on a permanent foundation, a completed SFHDF is required before the loan is made, increased, extended or renewed, wherever the property is.
2. `designated_loan` = structure in an SFHA and the community participates in the NFIP.
3. If designated and not exempt (state-owned property under approved self-insurance; original principal $5,000 or less with a term of one year or less; a non-residential detached structure that is part of a residential property), coverage must be in force for the term.
4. `required_coverage` uses the loan-level formula and allocation above (interagency flood Q&A Amount 6 and 7).
5. A private policy must be accepted if it meets the definition in § 614.4925; the compliance-aid statement in the policy is sufficient evidence.
6. Notice of special flood hazards goes to the borrower when the structure is in an SFHA, whether or not insurance is available.
7. Escrow of required flood insurance premiums and fees applies to designated loans secured by residential improved real estate or a mobile home, subject to the exceptions in § 614.4935(a)(2) and the small-lender exception in (c). Record a basis for each policy. A qualifying association policy can be excepted while a separate borrower policy required to make up inadequate coverage remains escrowed. Loss of an exception requires escrow as soon as reasonably practicable; apply the separate small-lender transition in (c)(2). Other multi-property combinations need review **[U]**. **[P: owner decision 2026-12-09; counsel to confirm]**

For each collateral, join its links and required policies: `true` if any requires escrow; otherwise unknown if any is indeterminate; otherwise `false`. The loan result joins the collateral results in the same order. An approved override preserves the actual rule result and its history; it does not turn unknown into false. Record every applicable exception basis per policy, not a single loan-wide reason. **[P: owner decision 2026-12-09; counsel to confirm]**


A private policy's acceptance is a separate documented staff assessment bound to its current relevant policy facts. The system does not automate the legal acceptance decision. A supported seller or lessor written assurance is limited to the identified request, physical building, purchaser or lessee and a same-day sale or lease; validate its timing against that transaction and the proposed closing. It is an alternative for the borrower notice only, not for servicer notice or FEMA identity evidence. Unknown original small-loan principal or term remains review where it can affect the exception. [Flood evidence limits](./issues/audit-fzd-transfer-boundaries.md).

#### AR-17 FCRA adverse action (062, 171–173) **[U]**

When adverse action is based in whole or part on a consumer report, the notice must identify the consumer reporting agency, state that the agency did not make the decision, give the right to a free report within 60 days and to dispute, and, if a credit score was used in taking the adverse action, disclose that score with its key factors, range, date and source (15 U.S.C. 1681m(a)). A report-based denial alone does not establish score use.

Reading of report use (revision 4). AR-17 reads both reports named by the latest decision and reports with `used_in_decision` true, as the owner decided on 2026-12-08 **[P: owner decision 2026-12-08; counsel to confirm]**. Scope each report to the decision and recipient. AR-18 reads the report named by current pricing terms when it is a borrower report; otherwise it reads pricing-use flags. Keep decision use separate from pricing use. A report flag alone does not prove that a particular score was used. Missing score-use evidence is `indeterminate`; do not disclose an unproven score as used. The bounded implementation requires explicit score-use evidence; ambiguous older records remain in review (s07-score-evidence-limits).


Decision-named and independently flagged used reports are considered together, scoped to the actual decision and consumer. A flagged report does not itself establish that a particular score was used. [FCRA evidence limits](./issues/s09-fcra-transfer-boundaries.md).

#### AR-18 Risk-based pricing (076, 174, 175) **[V in part]**

When a consumer report is used in connection with credit primarily for personal, family or household purposes, and the terms granted are materially less favorable than the most favorable terms available to a substantial proportion of consumers, give a risk-based pricing notice (§ 1022.72(a)) **[V]**, or use the credit-score-disclosure exception for credit secured by 1–4 unit residential real property (§ 1022.74) **[U]**. Does not apply to business or agricultural credit.

Choice between the two. **[P]** Adopted for the proof of concept; counsel to confirm: the institution uses the exception. The outcome is `score_disclosure_exception` whenever the facts prove that it is available: the collateral type can be residential real property, the unit count is 1 to 4, and `attached_to_real_property` is `Y`. A missing or `Unknown` fact gives `indeterminate`. Choose the eligible score-disclosure route from the known coverage and election facts before generating the notice. This choice does not establish that the exception is satisfied. The exception also requires actual delivery of the applicable disclosure within its required time; collateral facts alone do not establish satisfaction. If the institution does not use the exception, the outcome for residential real property credit must follow the terms test.


A supported no-score route needs positive qualification and recipient-specific evidence. An open-end first transaction, later adverse notice and any reversal are separate scoped events. A fictional preview or generic timestamp is not a delivered notice. [FCRA evidence limits](./issues/s09-fcra-transfer-boundaries.md).

#### AR-19 HVCRE (137–150) **[V]**

HVCRE exposure when all hold:

1. Loan made on or after 2025-01-01, originated for $500,000 or more, secured by land or improved real property.
2. It primarily finances or refinances acquisition, development or construction of real property, in order to acquire, develop or improve it into income-producing property.
3. Repayment depends on future income, sale proceeds or refinancing of that property.
4. No exclusion applies:
   - 1–4 family residential property where the dwelling is at least 50% of appraised collateral value (land-improvement-only loans do not qualify);
   - agricultural land or aquatic real estate for the agricultural needs of § 613.3000 borrowers (not farm property construction or land development loans);
   - acquisition, refinance or improvement of existing income-producing property whose cash flow supports debt service and expenses under permanent-financing criteria;
   - commercial real property project where LTV is within the Part 628 Appendix A limit, the borrower contributed at least 15% of "as completed" value (cash, unencumbered readily marketable assets, paid out-of-pocket development expenses, or contributed real property) before any non-nominal advance, and the contribution is contractually required to stay in the project until reclassification.

An HVCRE exposure gets a 150% risk weight. Reclassification of an existing HVCRE exposure is permitted when both the development or construction of the financed real property is substantially complete and the cash flow it generates is sufficient under the institution's permanent-financing underwriting criteria for the property's debt service and expenses. One condition alone does not establish eligibility. Eligibility does not itself change the class. **[V]** [12 CFR 628.2 and 628.32(j), final rule](https://www.govinfo.gov/content/pkg/FR-2024-04-10/pdf/2024-07060.pdf).

The authorized decision records EV-20 with both scoped findings and evidence. Run AR-19 again and keep the prior determination and any prior booked values. Missing, negative or out-of-scope evidence cannot support that decision. A valid change ends the HVCRE 150% basis. Assign the new weight only if the applicable post-reclassification exposure rule is supported. Do not assume a universal 100% weight or apply a preferential weight solely because a guarantee was recorded. Choices of authorized role and evidence controls are **[P: demo working choice; counsel to confirm]**. Modeling other capital treatments and uncovered exposure classes remains **[U]** (OI-11).


**Revision 5 implementation boundary.** A proved independent exclusion can decide the classification despite an unrelated missing definition fact. The bounded capital route requires a documented single-property category and lien amount, the applicable dated Appendix A regulatory limit and the linked relied-on as-completed appraisal. A bare LTV flag or wrong-basis value is not sufficient. A verified EV-20 with failed or contradictory conditions retains an operative indeterminate hold and identifies its sourced prior HVCRE determination; it does not establish the risk weight actually reported. G-06 requires re-evaluation of saved version-1 capital and agricultural exclusions before an advance. The regulatory 2025 date and FCA's permitted 2026 implementation are distinct; historical treatment remains open. [HVCRE evidence limits](./issues/t13-hvcre-evidence-boundaries.md).

#### AR-20 RESPA coverage (226) **[V in part]**

Determine independently for each credit request whether its transaction is a federally related mortgage loan and is covered, exempt, or indeterminate. For an ordinary secured loan, establish the first or subordinate lien and the residential real property in a State as defined by Regulation X. Establish an eligible one-to-four-family structure or manufactured home, or documented construction or placement with the loan proceeds. An individual condominium or cooperative unit may qualify. A qualifying funded installment sale, land contract or contract for deed has a separate basis. Missing collateral evidence is not proof there is no lien.

Record the supported federal connection separately. One basis is enough: federal regulation or insurance of the lender, federal making or assistance, specified intended secondary-market sale, a qualifying creditor above the annual residential real-estate loan volume threshold, a dealer or qualifying broker origination, or a qualifying reverse mortgage. The volume threshold is strictly more than $1 million. A broker's assignment and a reverse mortgage under the last two limbs must also have the specified qualifying funding party. The qualifying funded-contract route requires a source in the listed lender or funding categories. An unknown alternative alone does not establish that all bases fail. See the [definition in §1024.2](https://www.consumerfinance.gov/rules-policy/regulations/1024/2/).

A conclusive exception may decide without irrelevant facts. Do not use acreage as an exclusion. Use current AR-01 primary-purpose evidence for §1024.5(b)(2), not AR-03's separate non-natural-person exemption. An entity applicant alone proves no business purpose. [§1024.5](https://www.consumerfinance.gov/rules-policy/regulations/1024/5/) and [§1026.3(a)(1)](https://www.consumerfinance.gov/rules-policy/regulations/1026/3/).

Assess each exception on its own evidence: bridge/swing financing; temporary construction with the permanent-financing, first-user title-transfer, and applicable two-year nonbuilder conditions; vacant property with the construction or placement, proceeds and settlement-relative timing exceptions; assumption with approval rights and actual required approval; conversion consistent with original terms and no new note; and bona fide secondary transfers, without treating table funding or first dealer assignment as automatically secondary. Unknown decisive facts produce `indeterminate`, not an inferred exemption. §§1024.5(b)(3)–(7). The short construction example in the reference is not an exemption if it finances transfer of title to the first user. The 10-acre and 30-acre examples have the same result given the same other facts; §1024.5(b)(1) is reserved.

The §1024.5(d) integrated-disclosure or fully evidenced §1026.3(h) assistance route removes §§1024.6, .7, .8, .10 and .33(a), not the entire RESPA regime. Track the disclosure route separately from overall coverage. Do not infer §1026.3(h) from zero interest alone. GFE/HUD applicability outside those routes and the lender's exact assistance disclosure election require independent evidence **[U]**. The relationship between the lender GFE alternative in §1024.15 and an integrated Loan Estimate is not established. A Loan Estimate is not automatically an affiliated-business disclosure or a substitute for its delivery **[U]**.


RESPA coverage and each origination duty use separate request and documentary evidence. A covered, established voluntary escrow account uses the establishment-based operational date in 7.2, including when settlement is not recorded. A loan-condition account retains its actual-settlement clock. Unsupported lender-estimate, telephone, nonmonthly escrow and electronic-delivery alternatives remain in review. [RESPA evidence limits](./issues/audit-respa-transfer-boundaries.md).

#### AR-21 — Military Lending Act coverage and assessment (240–247)

For each request, decide consumer-credit scope, each obligated natural person's transaction-specific covered status, and separately whether an eligible and maintained §232.5 check satisfies a safe-harbor method and timing. Missing facts are indeterminate, not a negative status. The §232.5(b) safe-harbor path has an initiation/application or preceding-30-day branch, and a distinct firm-offer branch with a response within 60 days. DoD 2017 Q20 discusses checks during processing; retain exact event and timing proof rather than invent a blanket validity period. Retain exact source response and event links. Simulation cannot prove a real statutory safe harbor.

Consumer credit for this purpose is primarily personal, family or household credit with a finance charge or with a written agreement for more than four installments. Resolve the creditor and its affiliates' transaction standard for credit to covered borrowers, or a qualifying assignee, separately. Determine covered status when the person becomes obligated or opens the account. A later change in military or dependent status does not erase the origination assessment. [32 CFR 232.3](https://www.ecfr.gov/current/title-32/subtitle-A/chapter-I/subchapter-M/part-232/section-232.3).

The optional conclusive route uses documented Department database information obtained directly or indirectly, or the status indicator in a report from a nationwide consumer reporting agency or its qualifying reseller. The institution's own method is separate. Preserve the response, actor and matching consumer, request and timestamps. The product has no live Department or bureau connection. Do not obtain a historic Department result after obligation or account establishment. A response beyond the 60-day firm-offer window cannot reuse the first result and can serve as a new initiation or application. [32 CFR 232.5](https://www.ecfr.gov/current/title-32/subtitle-A/chapter-I/subchapter-M/part-232/section-232.5) and [DoD 2017 Q20](https://www.federalregister.gov/documents/2017/12/14/2017-26974/military-lending-act-limitations-on-terms-of-consumer-credit-extended-to-service-members-and).

The dwelling exception applies to a transaction secured by an interest in a dwelling, including a 1–4 unit cooperative or manufactured home whether attached to real property. Vehicle or personal-property purchase exceptions require the financed purchase and security in the very property purchased; an unrelated cash-out component defeats that purchase-only exception. Preserve uncertainty around ancillary products **[U]**. The Reg Z exemption branch must preserve §1026.29's express exception and the separate transaction-not-subject-to-Reg-Z-disclosure clause; a generic Reg Z flag alone does not decide coverage. A negative qualifying §232.5(b) determination has its own transaction-scoped exception and recordkeeping; a simulation does not establish it.

For covered extensions, compute MAPR using §232.4's charge set and applicable exclusions, not only Regulation Z finance charges. Apply an appropriate Regulation Z APR calculation method to supported cash flows; do not accept a displayed rounded rate as proof that the unrounded value is at most 36%. Unsupported cash-flow patterns require review **[P: owner decision 2026-12-09; counsel to confirm]**. Open-end cycles and no-balance participation fee treatment are distinct; do not represent an uncomputable rate as zero.

Include applicable credit-insurance premiums and charges, debt cancellation and suspension fees, credit-related ancillary product fees, finance charges, application fees and participation fees. A named charge is not excluded just because Regulation Z excludes it. The application-fee exception requires the specified institution and short-term small-amount loan, and no more than one such fee per consumer in a rolling 12-month period. The separate reasonable bona fide fee route is for specified non-home-secured open-end credit cards, not a generic loan-fee exemption. It cannot exclude a periodic rate, credit insurance, debt cancellation or suspension, or a credit-related ancillary product. With no open-end balance, do not impose a charge unless it is a qualifying participation fee at most $100 annually or the separate bona fide card participation exception is established. [32 CFR 232.4](https://www.ecfr.gov/current/title-32/subtitle-A/chapter-I/subchapter-M/part-232/section-232.4).

Assess each §232.8 term on concrete evidence, including legal-recourse waiver, mandatory arbitration and notice, account access, vehicle title, military allotment and prepayment. The same-creditor rollover and lender-class exceptions are conditional, not universal. Iowa ACA institutional characterization and application of its specific exceptions require counsel **[U]**.

Keep each paragraph separate. The rollover rule covers the specified class of payday creditors and a same-creditor transaction, subject to the prior noncovered renewal or refinance exception and the bank, savings association and credit-union exclusion. Test waiver of legal recourse, mandatory arbitration or onerous dispute notice, and unreasonable notice before legal action separately. Where the MAPR complies, an otherwise lawful repayment EFT, salary direct deposit condition, or security interest in later deposits may meet the account-access exception. Vehicle-title security has its own bank, savings association or credit-union exclusion. Required allotment has a distinct military welfare or service relief society exception. Both a prohibition on prepayment and any penalty on prepayment are prohibited. [32 CFR 232.8](https://www.ecfr.gov/current/title-32/subtitle-A/chapter-I/subchapter-M/part-232/section-232.8).

Actual written MAPR statement, applicable Regulation Z disclosures and payment obligation description, plus oral statement and payment description, are due before or at obligation or account establishment. The compliant toll-free provision is an oral method; it does not require a fabricated completed call. Match recipient, request and timing. Generated notice text alone proves no delivery.

The MAPR statement describes possible costs and need not give a numeric rate or amount. The covered borrower must be able to keep the written statement and payment description. The toll-free method places the number on the creditor-directed application or the required written disclosure and supports provision when the borrower contacts the creditor. It does not replace the written duties. Regulation Z keeps its own disclosure rules. For a renewal or refinance, a new MLA disclosure is required only when the transaction requires new Regulation Z disclosures. [32 CFR 232.6](https://www.ecfr.gov/current/title-32/subtitle-A/chapter-I/subchapter-M/part-232/section-232.6).


The supported assessment is scoped to the actual request and consumer. A documented exemption, covered-borrower result, MAPR and disclosure have separate evidence; no fictional indicator is a statutory safe harbor. Unproved exceptions and other product paths remain review. [MLA evidence limits](./issues/s15-mla-transfer-boundaries.md).

#### AR-22 Ability to repay and small-creditor portfolio QM **[V]**

Owner decision D-12 puts ability to repay and the debt-to-income ratio in scope. **[P: owner decision 2026-12-09; counsel to confirm]** Apply § 1026.43 to consumer credit secured by a one-to-four-unit dwelling, including attached real property. Business, commercial and agricultural purpose credit is outside this rule. HELOCs and timeshares are excluded. Reverse mortgages, qualifying temporary or bridge loans, the qualifying construction phase, and the listed agency or nonprofit programs are exempt from paragraphs (c) through (f). A temporary loan can qualify with an initial term of 12 months or less, including a qualifying renewal. Apply the construction exemption to its eligible phase, not to the permanent phase. Resolve missing scope facts before an offer or consummation.

For a covered transaction, an authorized underwriter makes and records a reasonable, good-faith ability-to-repay determination at or before consummation. Evidence, a ratio, or a QM result alone is not that conclusion. Consider: (1) current or reasonably expected income or assets relied on, excluding the securing dwelling; (2) current employment status if relying on employment income; (3) the covered payment; (4) a simultaneous loan known or reasonably expected to be made; (5) mortgage-related obligations; (6) current debt, alimony and child support; (7) monthly debt-to-income ratio or residual income; and (8) credit history. Include joint obligors, not guarantors. Consider known future changes. Verify information relied on using reasonably reliable consumer-specific third-party records. Verify relied-on income or assets. Employment can be verified orally if the information is recorded. A debt stated on the application but absent from the credit report need not be independently verified. A consumer may supply third-party records.

For the general ATR payment use the greater of the fully indexed or introductory rate and substantially equal monthly fully amortizing payments. Apply the special balloon, interest-only and negative-amortization calculations in § 1026.43(c)(5). Include known simultaneous loans under (c)(6). Mortgage-related obligations include required taxes, insurance, association fees and assessments, ground rent and leasehold payments, whether or not escrowed. Convert nonmonthly obligations to monthly amounts.

For requirement 038, total monthly debt is the covered payment, simultaneous-loan payments, mortgage-related obligations, current debt, alimony and child support. Total monthly income is current or reasonably expected income including income from assets. The ratio is total monthly debt divided by total monthly income; residual income is income less debt. Do not compute a valid ratio with missing or nonpositive income. The product shows both measures; no federal DTI maximum follows from § 1026.43(c) or (e)(5). For HMDA, report the ratio relied on in the credit decision where applicable. A withdrawal or incomplete file before decision reports not applicable even if a ratio was calculated. The filing code and format remain **[U]**.

The intended portfolio subtype is § 1026.43(e)(5), subject to its actual conditions. **[P: owner decision 2026-12-09; counsel to confirm]** It requires substantially equal periodic payments without negative amortization, deferred principal or balloon; a term no longer than 30 years; points and fees within the table below; and underwriting at the maximum rate in the first five years using substantially equal amortizing payments under (e)(2)(iv), plus mortgage-related obligations. Consider and verify relied-on income or assets and current debt, alimony and child support; consider DTI or residual income and verify the inputs. Use that QM payment, not the general ATR payment, in its ratio. General QM's (e)(2)(vi) price test does not apply to this subtype. The note infers that employment and credit history are general ATR factors rather than separate (e)(5) factors **[U]**; apply them for covered general ATR. Do not infer a general ATR determination from this test.

At consummation, the loan must not be subject to a forward acquisition commitment except to a person meeting the small-creditor test. The creditor and affiliates must have no more than 2,000 first-lien covered transactions sold, transferred or committed for acquisition in the applicable prior year; retained loans do not count. The creditor and affiliates that regularly extended first-lien covered transactions must have assets strictly below the applicable threshold. Use the preceding year or, for an application received before April 1, either of the two preceding years, for each applicable test. The 2026 asset threshold is $2,785,000,000; the 2025 threshold is $2,717,000,000. The 2027 asset threshold is unverified **[U]**: do not use an invented value. A 2027 consummation with application before April 1 can use the permitted 2026 lookback. A later transfer generally ends portfolio QM status unless a named § 1026.43(e)(5)(ii) exception applies; this does not claim servicing support.

Points and fees are those known at or before consummation under § 1026.32(b)(1), including applicable finance charges, originator compensation, real estate charges, insurance and prepayment penalties, subject to its exclusions. Select the tier by note principal; apply a percentage to the distinct total loan amount under § 1026.32(b)(4). These are annual parameters, not the small-creditor asset threshold. The 2027 table was published at 91 FR 80837, effective January 1, 2027. The transaction event selecting the year's table remains unverified **[U]**. Require review for a transaction crossing years; do not silently select a year.

| Tier | 2026 note principal | 2026 limit | 2027 note principal | 2027 limit |
|---|---|---|---|---|
| A | ≥ $137,958 | 3% of total loan amount | ≥ $143,215 | 3% of total loan amount |
| B | $82,775 to < $137,958 | $4,139 | $85,929 to < $143,215 | $4,296 |
| C | $27,592 to < $82,775 | 5% of total loan amount | $28,643 to < $85,929 | 5% of total loan amount |
| D | $17,245 to < $27,592 | $1,380 | $17,902 to < $28,643 | $1,432 |
| E | < $17,245 | 8% of total loan amount | < $17,902 | 8% of total loan amount |

For this portfolio QM, compare APR with comparable APOR on the last rate-set date before consummation. A spread of at least 3.5 percentage points is a higher-priced covered transaction, including for a first lien. A qualifying QM below that threshold has a safe harbor; one at or above it has a rebuttable presumption. This test is separate from HPML under AR-05. A non-QM covered loan has no QM presumption and still needs the general ATR determination.


General ability to repay and the portfolio QM result are distinct. An explicitly included value of the securing dwelling cannot be used as repayment income. For supported monthly balloon schedules, a stated maximum below the first payment is contradictory. The system does not infer a missing third-party source, all QM categories or nonmonthly conversion. [ATR evidence limits](./issues/t12-atr-transfer-boundaries.md).

### 6. Workflow

#### 6.1 Application states

```mermaid
stateDiagram-v2
    [*] --> Inquiry
    Inquiry --> Received : EV-01 application received
    Received --> Incomplete : missing items identified
    Incomplete --> Received : items supplied in time
    Incomplete --> ClosedIncomplete : notice period expired
    Received --> Complete : EV-04 application complete
    Complete --> Underwriting
    Underwriting --> Approved : EV-10 decision
    Underwriting --> CounterOffered : EV-10 decision
    Underwriting --> Denied : EV-10 decision
    CounterOffered --> Approved : applicant accepts
    CounterOffered --> Denied : expired or rejected
    Approved --> ClosingPrep : commitment accepted
    Approved --> ApprovedNotAccepted : not accepted
    ClosingPrep --> Consummated : all closing gates pass
    Consummated --> Funded : all funding gates pass
    Funded --> Booked : reconciliations pass
    Denied --> UnderReview : EV-13 review requested in time
    UnderReview --> Underwriting : committee reverses
    UnderReview --> Denied : committee upholds
    Booked --> [*]
    Denied --> [*]
    ClosedIncomplete --> [*]
    ApprovedNotAccepted --> [*]
```

`Withdrawn` is reachable from any non-terminal state on EV-12.

- **WF-1.** Every transition writes an event with actor and time. No state is set directly.
- **WF-2.** Entering `Denied`, `ClosedIncomplete`, `ApprovedNotAccepted`, `Withdrawn` or `Booked` sets `action_taken` exactly once. A later reversal after committee review creates a new decision record; it does not erase the first.
- **WF-3.** A reduced-amount approval is both an approval and, under § 617.7300 practice and Reg B counteroffer rules, an event that carries notice and review rights. Treat as `CounterOffered` unless the applicant requested the lower amount.

#### 6.2 Events that start or stop clocks

| Event | Definition | Starts | Stops |
|---|---|---|---|
| EV-01 | Application received under the institution's procedures (oral or written request for credit) | DL-09, DL-13 (if first lien on dwelling known) | |
| EV-02 | Each of the six TRID elements received: name, income, SSN, property address, estimated value, loan amount sought | | |
| EV-03 | Sixth TRID element received (derived from EV-02) | DL-01, DL-15 | |
| EV-04 | Application complete | DL-08 | DL-09 |
| EV-05 | Loan Estimate delivered or mailed | DL-02; presumed receipt | DL-01 |
| EV-06 | Intent to proceed communicated (date, method, who) | | Lifts fee restriction G-01 |
| EV-07 | Information sufficient to establish a changed circumstance received | DL-04 | |
| EV-08 | Valuation completed | DL-14 | |
| EV-09 | Rate set or locked | AR-05 evaluation | |
| EV-10 | Credit decision made. It does not stop DL-08 (revision 2) | DL-18; DL-10 if counteroffer | |
| EV-11 | Notice of action delivered; applicant receipt. Two EV-11 events can exist: one for the send (no `received_at`) and one for the receipt (`received_at` and `receipt_basis` in the payload). The send stops DL-08 and DL-18. DL-19 reads the EV-11 events that have `received_at` | DL-19 | DL-08, DL-18 |
| EV-12 | Applicant withdraws | | All open applicant clocks |
| EV-13 | Written request for credit review received | DL-20, DL-21 | |
| EV-14 | Closing Disclosure received by consumer | DL-05 | |
| EV-15 | Collateral determined to be a first lien on a dwelling after application | DL-13 | |
| EV-16 | Consummation: borrower becomes contractually obligated | DL-07 | |
| EV-17 | Funds disbursed | | |
| EV-18 | Loan booked | DL-31 (quarter of final action) | |
| EV-19 | Fact changed after a determination relied on it | Re-evaluation task (F-4) | |
| EV-20 | Authorized HVCRE reclassification | Rerun AR-19 for the facility using the two property-specific findings and their immutable evidence | Retain the actor, decision time, underwriting criterion, and prior determination. Eligibility alone does not record this event. **[P: demo working choice; counsel to confirm]** |

Event types without an EV ID (added in revision 1). The triggers of section 7.2 that were written in words have these names. The final action of DL-31 is EV-10. An event may carry a payload; the payload keys are named here.

| Event type | Trigger or stop for | Payload |
|---|---|---|
| `notice_of_incompleteness_sent` | DL-09a | |
| `counteroffer_notified`, `counteroffer_accepted` | DL-10 | |
| `statement_of_reasons_requested` | DL-11 | |
| `appraisal_notice_sent` | DL-13, DL-15. `send_appraisal_rights_notice` records it with the send of N-03 | |
| `appraisal_copy_delivered`, `appraisal_copy_waiver` | DL-14, DL-14a | |
| `will_not_consummate` | DL-14b | |
| `committee_meeting_scheduled` | DL-21 | `meeting_date` |
| `committee_notice_sent` | DL-20. A separate act, recorded by `record_committee_notice_sent` | |
| `committee_decision_made` | DL-21 (see 3.11) | |
| `independent_evaluation_requested`, `evaluator_list_provided`, `evaluator_list_received`, `evaluator_engaged`, `evaluation_contract_entered` | DL-22, DL-23 | Keep existing engagement evidence as history; selection alone does not prove contract. List receipt includes date and evidence; contract includes date and evidence |
| `credit_report_received` | Credit report receipt | Report ID, receipt date and source |
| `tolerance_refund_and_corrected_disclosure_completed`, `post_consummation_corrected_disclosure_delivered`, `statement_of_reasons_delivered`, `valuation_copies_delivered`, `register_row_recorded`, `annual_register_submitted` | DL-07a, DL-07b, DL-11, DL-14b and DL-16, DL-31, DL-32 respectively | Duty ID and relevant refund, disclosure, valuation, register row or filing year; date and evidence |
| `revised_le_received` | DL-04 receipt wait | `received_at` (optional) |
| `reporting_year_ended` | DL-32 | |
| `territory_requirement_met` | DL-33 | A concurrence received, or a notice (N-11) with the time to object passed. The act that records the notice only sets `territory_notice_sent_on` |
| `notice_sent:<id>`, `notice_received:<id>` | The send and the receipt of the notice `<id>` (for example `notice_sent:N-03`). The event in the column "Trigger" of a deadline must be the event that the send records. Where a notice has an event of its own (`appraisal_notice_sent` for N-03), the send records both | `received_at`, `receipt_basis` |

### 7. Deadlines

#### 7.1 Calendars

Three day-count methods are needed. Each deadline names one.

| Calendar | Definition | Source |
|---|---|---|
| **CD** | Calendar days | |
| **BD-G** | General business day: a day the institution's offices are open to the public for substantially all business functions. Uses `office_calendar` | § 1026.2(a)(6) **[V]** |
| **BD-P** | Precise business day: every calendar day except Sundays and the legal public holidays in 5 U.S.C. 6103(a). Saturdays count | § 1026.2(a)(6) **[V]** |

A legal holiday that falls on a weekend is observed on the nearest weekday. The observed day is closed for BD-G. It is not a holiday for BD-P: BD-P excludes only Sundays and the legal holiday dates themselves. Example: Christmas Day 2027 is a Saturday and is observed on Friday 2027-12-24. The Friday is a BD-P day and not a BD-G day. The Saturday is neither. The BD-G definition adopted for the proof of concept for Regulation B (OI-04) is: not Saturday, not Sunday, not an observed holiday, not an office closure.

- **CAL-1.** Counting starts the day after the trigger.
- **CAL-2.** Presumed receipt: a TRID disclosure not given in person is considered received 3 BD-P after it is delivered or placed in the mail, unless actual earlier receipt is evidenced (§ 1026.19(e)(1)(iv), (e)(4)(ii), (f)(1)(iii)) **[V]**.
- **CAL-3.** Reg B § 1002.14 says "business days" without defining the term in the section. Which calendar applies is OI-04; until settled, compute with BD-G and BD-P and use the more restrictive result.
- **CAL-4.** FCA Part 617 periods are stated in "days"; treat as CD.

#### 7.2 Deadline rules

| ID | Requirement | Trigger | Due | Class | Source | Part I |
|---|---|---|---|---|---|---|
| DL-01 | Deliver or mail Loan Estimate | EV-03 | 3 BD-G | M | § 1026.19(e)(1)(iii)(A) **[V]** | 057 |
| DL-02 | Earliest consummation after Loan Estimate | EV-05 | Not before the 7th BD-P after delivery or mailing | M | § 1026.19(e)(1)(iii)(B) **[V]** | 057 |
| DL-03 | Deliver or mail written list of settlement providers when shopping is permitted | EV-03 | Within 3 BD-G of application and no later than 7 BD-P before consummation, as applicable | M | § 1026.19(e)(1)(iii), (vi)(C) **[V]** | 057 |
| DL-04 | Revised Loan Estimate | EV-07 | 3 BD-G; and received at least 4 BD-P before consummation; none on or after the date the Closing Disclosure is provided | M | § 1026.19(e)(4) **[V]** | 068 |
| DL-05 | Closing Disclosure received | EV-14 | Consummation not before the 3rd BD-P after receipt | M | § 1026.19(f)(1)(ii)(A) **[V]** | 069 |
| DL-06 | Corrected Closing Disclosure, new waiting period | APR becomes inaccurate under § 1026.22; loan product changes; prepayment penalty added | New 3 BD-P after receipt of the corrected disclosure | M | § 1026.19(f)(2)(ii) **[V]** | 070 |
| DL-07a | Refund of tolerance excess and corrected disclosure | EV-16 | 60 CD | M | § 1026.19(f)(2)(v) **[V]** | 078 |
| DL-07b | Corrected disclosure for a post-consummation settlement event that changes an amount paid | Information received about an event within 30 CD after EV-16 | 30 CD after receiving the information | M | § 1026.19(f)(2)(iii) **[V]** | 078 |
| DL-08 | Notify applicant of action taken | EV-04 | 30 CD | M | § 1002.9(a)(1)(i) **[V]** | 061 |
| DL-09 | Incomplete application: notify of action taken or send written notice of incompleteness | EV-01 | 30 CD | M | § 1002.9(c)(1) **[V]** | 060 |
| DL-09a | Period for applicant to supply missing items | Notice of incompleteness sent | Reasonable period stated in the notice **[P]** | M | § 1002.9(c)(2) **[V]** | 060 |
| DL-10 | Adverse action notice if counteroffer not accepted or used | Counteroffer notified | 90 CD | M | § 1002.9(a)(1)(iv) **[V]** | 063 |
| DL-11 | Statement of reasons on request | Request, if made within 60 CD of notification | 30 CD | M | § 1002.9(a)(2)(ii) **[V]** | 062 |
| DL-12 | Regime C: notify of action | EV-10 | Reasonable time **[P]** | M | § 1002.9(a)(3)(ii) **[V]** | 061 |
| DL-13 | Notice of right to receive appraisal copies | EV-01 or EV-15 | 3rd business day (CAL-3) | M | § 1002.14(a)(2) **[V]** | 064 |
| DL-14 | Copy of each appraisal and written valuation | EV-08 | Promptly on completion, or 3 business days before consummation or account opening, whichever is earlier | M | § 1002.14(a)(1) **[V]** | 065 |
| DL-14a | Waiver of the DL-14 timing | Applicant election | Obtained at least 3 business days before consummation; copy then due at or before consummation | M | § 1002.14(a)(1) **[V]** | 065 |
| DL-14b | Copies when the loan will not close | Determination that consummation will not occur | 30 CD | M | § 1002.14(a)(1) **[V]** | 065 |
| DL-15 | HPML appraisal disclosure | EV-03 | 3rd business day; satisfied by the DL-13 notice | M | § 1026.35(c)(5) **[V]** | 066 |
| DL-16 | HPML appraisal copy | Appraisal performed | 3 business days before consummation; no waiver; if not consummated, 30 CD after that determination | M | § 1026.35(c)(6) **[V]** | 067 |
| DL-17 | HPML escrow account established | AR-05 escrow required | Before consummation | M | § 1026.35(b)(1) **[V]** | 075 |
| DL-18 | FCA written notice of decision | EV-10 | "Prompt" **[P]**; never later than DL-08 or DL-12 | M | § 617.7300 **[V]** | 062, 094 |
| DL-19 | Applicant's written request for review | Applicant **receives** the notice | 30 CD. System records receipt date and closes the window | M | § 617.7300(c) **[V]** | 079 |
| DL-20 | Tell applicant when the committee will meet | EV-13 | At least 15 CD before the meeting | M | § 617.7310(a) **[V]** | 079 |
| DL-21 | Committee decision | Committee meeting | 30 CD; then prompt written notice with reasons | M | § 617.7310(e) **[V]** | 079 |
| DL-22 | List of three approved independent evaluators | Applicant requests independent collateral evaluation | 30 CD | M | § 617.7310(d)(1) **[V]** | 079 |
| DL-23 | Applicant engages an evaluator | Applicant receives the list | 30 CD (applicant's obligation; tracked) | M | § 617.7310(d)(2) **[V]** | 079 |
| DL-24 | EIR disclosure | AR-09 required | No later than loan closing. Existing borrower: on or before a new note, a required additional stock purchase, or an additional origination charge | M | § 617.7105 **[V]** | 071 |
| DL-25 | Notice of right to request interest-rate review | Institution offers more than one rate | No later than loan closing | M | § 617.7200 **[V]** | 071 |
| DL-26 | Flood hazard determination on the standard form | Structure taken as collateral | Before making, increasing, extending or renewing | M | § 614.4940 **[V]** | 072 |
| DL-27 | Notice of special flood hazards to borrower | Structure in SFHA | Reasonable time before completion of the transaction **[P]** | M | § 614.4955(c) **[V]** | 073 |
| DL-28 | Flood insurance in force | Designated loan | Before the loan is made; for the term | M | § 614.4930(a) **[V]** | 074 |
| DL-29 | Flood escrow notice | Escrow required or may become required | With the DL-27 notice | M | § 614.4935(b) **[V]** | 164 |
| DL-30 | Risk-based pricing notice or score disclosure | AR-18 applies | Before consummation, and not before the approval decision is communicated | M | § 1022.73(c)(1) **[V]** | 076 |
| DL-31 | Record on the loan/application register | Final action | 30 CD after the end of the calendar quarter | M | § 1003.4(f) **[V]** | 080 |
| DL-32 | Annual register submission | Reporting year ends | March 1; next succeeding Monday if March 1 is Saturday or Sunday | M | § 1003.5(a)(1)(i), (iii) **[V]** | 081 |
| DL-33 | Territory notice or concurrence | AR-12 outcome | Before the extension of credit | M | § 614.4070 **[V]** | 090 |
| DL-34 | Lending limit check | Before any act that "makes a loan" | Before commitment | M | § 614.4353 **[V]** | 045 |
| DL-35 | Written counseling list | Application or sufficient information for the request | Within 3 business days under §1024.2; HELOC election separately evidenced | M | §1024.20(a)–(c) | 227 |
| DL-36 | X special information booklet, when applicable | Written purchase application received or prepared | Deliver or mail within 3 business days under §1024.2; apply the source's purchase, denial and HELOC conditions | M | §1024.6 | 228 |
| DL-37 | X good faith estimate, when applicable | Application | Within 3 business days under §1024.2; applicability and alternatives independently assessed **[U]** | M | §1024.7 | 228 |
| DL-38 | X HUD-1 settlement statement, when applicable | Settlement | At or before settlement; independently assess covered parties and exemptions **[U]** | M | §§1024.8, .10 | 228 |
| DL-39 | Affiliated-business disclosure | Each supported referral; lender-required-use timing separately assessed | At or before referral, with statutory application/GFE alternatives only where proven **[U]** | M | §1024.15(b)(1) | 229 |
| DL-41 | Written and oral MLA disclosures | Covered consumer and credit request, tracked before obligation or account establishment | At or before obligation or account establishment; each relevant recipient | M | 32 CFR 232.6 | 244 |
| DL-40 | Initial escrow statement | Covered account established | At settlement or within 45 calendar days of settlement for account established as a loan condition; otherwise within 45 calendar days of establishment | M | 12 U.S.C. § 2609(c)(1); 12 CFR § 1024.17(g) | 232 |

For DL-35, an applicable early denial or withdrawal before the end of the applicable period may remove the duty; a later denial or withdrawal does not erase a missed or completed occurrence. Keep exact occurrence, request and actual event ordering. The other duties apply their own conditions; no application-wide generic close completes a sibling duty. A `BD-G` date is valid only where the institution's actual offices-open schedule is established; otherwise the legal due date needs review. E-SIGN conditions are separate for electronic delivery. **[P: owner decision 2026-12-09; counsel to confirm]**

The DL-35 trigger is independent of the six Regulation Z application items used for the Loan Estimate. Record who received the application or sufficient information and when. For the lender-generated list method under §1024.20(a)(1)(ii), follow the Bureau's data instructions. Use the ten closest HUD-approved agencies, nearest first, from the applicant's current ZIP center by default. A more precise location or an applicant-selected location may be used, and the instructions address mailing addresses and missing ZIP codes. Include the prescribed available agency fields and information on where to find additional counseling. This method does not make fictional nearest-agency results or a generated document proof of provision. **[V: §1024.20(a); 80 FR 22091, 22092–93]**

- **DL-R1 (O).** Each M deadline with a fixed day count gets an internal warning at a configurable lead, and an escalation on the due date. These are class O and must be labelled so; they are never reported as the legal deadline.
- **DL-R2 (D).** `earliest_consummation_date` = the latest of the dates produced by DL-02, DL-04, DL-05, DL-06, DL-14, DL-16. Recomputed on every relevant event and shown on the closing task.
- **DL-R3 (M).** Waiting-period waivers (§ 1026.19(e)(1)(v), (f)(1)(iv)) require a dated, handwritten-or-typed statement by the consumer describing a bona fide personal financial emergency, signed by all consumers primarily liable. Pre-printed forms are prohibited; the system must not generate one. **[V]**

Readings that the engine uses (added in revision 1). Where the text left a choice, the more restrictive reading was taken.

- **Rule applies when no determination exists.** A deadline row that depends on a rule (for example `AR-04=covered`) applies while the rule has no determination, and while the outcome is `indeterminate` (DT-1). The row becomes `not_applicable` when a determination later says otherwise. One exception: DL-15 has no row until AR-05 has a determination of any outcome, because EV-03 comes before AR-05 can run. An `indeterminate` AR-05 outcome still gives the row.
- **DL-04 has two rows.** `DL-04` is the revised Loan Estimate due in 3 BD-G (a function). `DL-04 receipt` is a `not_before` row that appears once the event `revised_le_received` is on file. With no `received_at` in its payload, receipt is presumed under CAL-2: 3 BD-P after the event day. DL-06 is also a `not_before` row computed by a function. DL-R2 reads all `not_before` rows.
- **DL-14 and DL-16.** No consummation date is known when the copy is due. The institution policy target for the DL-14 copy is the completion date plus `valuation_copy_prompt_days` (see "Promptly" below); assess the legal promptness duty separately. Completion-day delivery for DL-16 is an internal control target, not the statutory deadline. Apply § 1026.35(c)(6) separately. The consummation wait is a separate `not_before` row (`DL-14 waiting`, `DL-16 waiting`): 3 Regulation B business days (the later of BD-G and BD-P) after the copy is delivered.
- **Waiver of DL-14 (DL-14a).** Check that an affirmative waiver was obtained at least three business days before consummation or account opening. A later waiver applies only to a revised copy when the earlier copy was provided at least three business days before that event and the revision is only clerical: it changes neither the estimate nor its calculation or method. The revision must be received by consummation or opening. A waiver does not remove the copy duty. For an appraisal subject to § 1026.35(c), the independent HPML copy timing cannot be waived; an exemption from that paragraph does not remove Regulation B duties. Use the earlier of proven receipt and the mailing presumption for delivery. The demo checks these conditions for supported evidence. Authoring a later revised appraisal remains deferred (a16-valuation-revision-authoring).

- **Clock of DL-19 (changed in revision 2).** The clock counts from `received_at`. A send alone does not start it: a mailed notice can arrive days later. An act that proves delivery to the applicant is recorded as a receipt event with its date and `receipt_basis`. There is no fallback to the send day. **[U: the proof of concept uses this reading]**
- **Stop of DL-08 (revision 2).** The decision (EV-10) does not stop DL-08. A decision can exist with no notice. The send of EV-11 stops DL-08. The later receipt is a separate event.
- **DL-20, DL-21, DL-22, DL-23.** The triggers are the events `committee_notice_sent`, `committee_meeting_scheduled`, `independent_evaluation_requested` and `evaluator_list_received` (section 6.2). Revision 2 adds these readings. The schedule gives the due date of DL-20, and the send of the notice stops it. A scheduled meeting does not prove that the meeting took place. The proof for DL-21 is a `committee_decision_made` event or a recorded meeting event; the system does not extend the decision date without it. `evaluator_list_provided` records the provision of the list. It is not a receipt. A separate receipt event `evaluator_list_received` is needed to start DL-23; the applicant has 30 days from receipt to enter a contract. A list send or a selection alone proves neither receipt nor contract. Record each separately; `evaluation_contract_entered` meets only the named duty with contract evidence. **[U]**
- **DL-07b (revision 2).** The event `post_consummation_event_info` carries the optional payload date `settlement_event_on`: the date of the settlement event. The time at which the creditor learns of the event is the event date. The two are kept apart. With no `settlement_event_on`, the duty stays open if the information arrived on or after consummation. The system does not use the information date to decide that the settlement event was outside the 30-day window.
- **DL-03 (revision 2).** The duty applies to a covered application unless a record rules out shopping. An empty fee list, or a fee list that is not complete at EV-03, is not such a record. The record that rules out shopping is a complete list of services, or a decision of the application, and it must exist by the Loan Estimate date. The list is separate from the Loan Estimate. Apply both limits in the DL-03 row as applicable. Delivery or mailing is the act; do not apply presumed receipt. This dated duty is not a new closing gate.
- **Clocks with no stop evidence (revision 2).** DL-07a, DL-07b, DL-11, DL-31 and DL-32 name outcomes (a refund with a corrected disclosure, a statement of reasons, the record on a register, the submission). Revision 3 gives stop evidence to DL-14b and to DL-16 when the loan does not close (see "Rows at consummation" below). The acts record the matching completion events of section 6.2, with the duty identity and evidence. DL-07a needs both refund and corrected disclosure; DL-07b and DL-11 need delivery; DL-14b and DL-16 need each completed valuation copy; DL-31 needs the register row and DL-32 the filing-year submission. An unrelated act does not meet a duty. Without evidence, the clock stays open. **[U]**
- **Risk-based pricing notice (DL-30, revision 2).** The notice is due before consummation and not before the approval is communicated. The proof of concept does not treat a credit decision record as proof of communication. The event that proves communication is the send of EV-11 for the approval. A `risk_based_pricing_notice_sent` event is accepted for DL-30 only after that event. The credit score disclosure has its own timing (see "Timing of the credit score disclosure" below). With more than one credit request on an application, each request has its own DL-30 row. G-05 checks DL-30 (7.3). **[U]**
- **Timing of the credit score disclosure (DL-30, revision 3).** The timing above is that of § 1022.73(c)(1), for the risk-based pricing notice. The credit score disclosure of § 1022.74(d) has its own timing: it goes out at the time of the disclosure of section 609(g) of the FCRA, and in any event at or before consummation (§ 1022.74(d)(3)) **[V]**. For DL-30, the score disclosure counts when it goes out at that time and at or before consummation. It counts also when it goes out before the approval is communicated. A disclosure later than § 1022.74(d)(3) permits does not count. The risk-based pricing notice keeps the rule above: it does not count before the approval is communicated. **[P: owner decision 2026-12-08; counsel to confirm]**
- **Promptly, for the copy of a valuation (DL-14, revision 3).** The word "promptly" in § 1002.14(a)(1) has no number of days in the regulation. The institution sets the number as the parameter `valuation_copy_prompt_days` (1.2). The default is 0, so the policy target is the completion date. The days never move the copy later than 3 business days before consummation or account opening. A delivery after that target produces a policy warning. It does not by itself establish a federal violation. Assess the legal promptness requirement separately from the policy target and the three-business-day requirement. The institution sets the number after a check of the official comments to § 1002.14(a)(1). **[P: owner decision 2026-12-08; counsel to confirm]**
- **Rows after a denial or a withdrawal (revision 3).** A denial or a withdrawal means that no loan closes. A "before closing" duty that needs a closing is then `not_applicable`. **[P: owner decision 2026-12-08; counsel to confirm]** The rows are:
    - DL-24, the effective interest rate disclosure, which is due no later than loan closing (§ 617.7105 **[V]**). **[P: owner decision 2026-12-08; counsel to confirm]**
    - DL-25, the notice of the right to request an interest-rate review, which is due no later than loan closing (§ 617.7200 **[V]**).
    - DL-30, when the adverse action notice under section 615(a) of the FCRA has been sent. A lender needs no risk-based pricing notice when it provides that notice (§ 1022.74(b)) **[V]**. Until that notice is sent, the DL-30 row keeps its status. Withdrawal without a grant is a separate case; do not treat it as this adverse-action exception. Determine the duty from its own trigger and evidence.

  The duties that stay due after a denial or a withdrawal keep their rows and their dates. They are the notices and copies that do not need a closing:
    - The copies of the valuations (DL-14, DL-14b, and DL-16 when it applies), and the notice of the right to receive them (DL-13, DL-15) when it is not yet sent.
    - After a denial: the notice of action taken, with the adverse action content and the reasons (DL-08, DL-12, DL-18; N-01; G-04), the notices that follow a counteroffer or a request for reasons (DL-10, DL-11) and the clocks of the review of the denial (DL-19 to DL-23).
    - After a withdrawal: the applicant clocks that EV-12 stops end (6.2). The copies above stay due.
    - The register duties of the final action (DL-31, DL-32).

  A due notice on a denied or withdrawn application shows on a work list. **[P: owner decision 2026-12-07; counsel to confirm]** A row that is `not_applicable` leaves the work list. The seven duties below use their own triggers and history. If a committee reverses a denial, the application goes back to underwriting and the rules run again; a `not_applicable` row can become `open` again (see "One row for a duty from a state"). **[U]**
- **Seven duties after final action.** **[P: owner decision 2026-12-09; counsel to confirm]** For denial or withdrawal with no resulting extension, the future duty is `not_applicable` only when its trigger no longer can occur. Keep an already `met` or `missed` occurrence and its evidence and date. A binding commitment, advance or existing loan is a separate fact; state change alone does not end its lending-limit duty. On reversal evaluate actual triggers, exemptions, elapsed dates and notice validity again. A new closing date does not reset every clock. If the transition is uncertain, keep the duty due **[U]**.

  | Duty and trigger | Denial, no extension | Withdrawal, no extension | Reversal |
  |---|---|---|---|
  | DL-17: HPML escrow before consummation | Future duty not applicable | Future duty not applicable | Reassess HPML and escrow exceptions before consummation |
  | DL-26: structure collateral before making, increasing, extending or renewing | Future duty not applicable | Future duty not applicable | Require a valid determination before the act. Reuse an existing form only when regulatory criteria are met, including no more than seven years old and no applicable revision |
  | DL-27: SFHA notice reasonable time before transaction | Future duty not applicable | Future duty not applicable | Reassess notice validity and reasonable lead time; servicer notice follows borrower notice promptly |
  | DL-28: designated loan insurance before making and for its term | Future duty not applicable | Future duty not applicable | Reassess coverage before making and for the term |
  | DL-29: escrow required or may become required, with flood notice | Future duty not applicable | Future duty not applicable | Reassess each policy and exception; escrow payments follow loan payments |
  | DL-33: territory requirement before extension of credit | Future duty not applicable | Future duty not applicable | Reassess concurrence or notice and objection period before extension |
  | DL-34: lending limit before commitment | Future duty not applicable absent commitment or loan | Future duty not applicable absent commitment or loan | Reassess before commitment; preserve any duty on an existing binding commitment or loan |

- **Flood notice (DL-27).** Due `flood_notice_lead_days` before `credit_request.expected_closing_date` (3.14). The date is the one in the latest event payload that carries it. With no date the row has no `due_at`. Rows DL-26 to DL-29 read AR-16 for each collateral link; a missing or `indeterminate` determination counts as applies. An application with no collateral link has no such row.
- **Act that meets a condition.** A condition needs the act and the evidence required for that occurrence. Generic condition events support the conditions that allow them; a note alone does not establish a scoped notice, receipt, appraisal, flood determination, insurance or other duty that has its own evidence route. Supported scoped routes compare the relevant request, subject, event, time and document. A recorded assertion does not independently authenticate its source. The system does not record a waiver of a waiting period (DL-R3). **[P: bounded proof-of-concept control; counsel to confirm]**
- **Condition state.** Whether a rule condition is met is read from the rule and its stop events, not from the rows. A new occurrence has its own identity and can open a new duty; a prior act meets only the duty it names.
- **Annual submission (DL-32).** The trigger is `reporting_year_ended`. The due date is March 1 of the next year, or the next succeeding Monday when March 1 is Saturday or Sunday. Do not apply a general holiday roll. Quarterly recording under DL-31 has its own 30-calendar-day rule and no such extension in its text.
- **Territory (DL-33).** The deadline waits for `territory_requirement_met`. A sent N-11 alone does not meet it.
- **One row for a duty from a state (revision 3).** Some rules start from a state and not from an act (for example "AR-05 escrow required" or "Structure taken as collateral"). A new run of the rules does not make a new duty by itself. Such a rule has one row for each deadline rule, subject and class. A later run updates an `open` or `not_applicable` row; a `not_applicable` row can become `open` again. A `met` or `waived` row does not become `open` again only because the rules ran again. A `missed` row stays `missed` with its due date. A withdrawal (EV-12) after the first trigger ends only the applicant clocks that EV-12 stops. A rule that starts from an act (for example EV-07 or EV-08) keeps one row for each act. A change that makes a duty new (for example a new structure that becomes collateral) must open a new duty, and only an act tied to that duty can meet it. Keep the prior duty and its evidence. The new occurrence has its own subject and duty identity; an earlier act cannot meet it. When an AR-18 or terms change creates a new notice duty, it requires the matching new disclosure, not an earlier send. A cosmetic or equivalent terms revision alone does not create a new duty. **[U]**
- **Rows at consummation (revision 3).** At EV-16:
    - A `not_before` row becomes `met` when consummation is on or after its date, and `missed` when it is before.
    - An open DL-30 row becomes `missed`.
    - An open DL-03 row with a due date before the consummation day becomes `missed`.
    - Assess DL-14a against the valid waiver and receipt conditions above; sending alone does not establish receipt or a valid waiver.

  DL-14b, and DL-16 when the loan does not close, are met only when the copy of each completed valuation went out. A late set of copies is `missed`. With no completed valuation on file, the row stays `open`. **[U]**
- **DL-03 is a dated duty (revision 3).** It is not a condition before closing. A list of conditions does not show it as one. Its legal deadline row stays visible with its status.


**Revision 5 operational evidence.** DL-25 needs the applicable institution rate-practice evidence and written N-05. An explicitly oral N-05 does not satisfy it; later supported written evidence may satisfy a live occurrence. Preserve terminal historical rows. A committee decision or send cannot predate the recorded meeting for the current review. For DL-40, the covered voluntary-account operational date is 45 calendar days after establishment under the statutory timing branch; § 1024.17(g)(1) and (g)(2) address the separately stated conditional-at-settlement and voluntary-after-settlement cases. The daily job rechecks supported unresolved RESPA occurrences before overdue promotion, using its requested date. Unknown scope is review, not a missed legal duty. [Borrower-rights limits](./issues/audit-brr-transfer-boundaries.md); [RESPA limits](./issues/audit-respa-transfer-boundaries.md).

#### 7.3 Gates

A gate is a hard stop. Passing it requires each listed item to be `met`, `not_applicable` by a determination, or overridden by an approved exception with authority.

| Gate | Before | Conditions |
|---|---|---|
| G-01 | Imposing any fee other than a bona fide credit report fee (TRID loans) | EV-05 received by consumer and EV-06 recorded |
| G-02 | Requiring verification documents from a consumer (TRID loans) | Loan Estimate provided (§ 1026.19(e)(2)(iii)) **[V]** |
| G-03 | Credit decision | Application complete; AR-10, AR-11, AR-12 resolved; AR-15 within limit; identity verified and alerts dispositioned; underwriting standards met or exceptions approved (CD-1); valuation meets AR-13 and AR-05; approver authority matches exposure |
| G-04 | Sending an adverse action notice | Reasons selected from the code set and reviewed against the file; AR-17 content attached when a consumer report was used; review-rights language attached |
| G-05 | Consummation | No `indeterminate` determinations; `earliest_consummation_date` reached; DL-13 to DL-17 met; DL-24 and DL-25 met; DL-26 to DL-29 met; DL-30 met; DL-33 and DL-34 met; stock purchase and at-risk disclosure complete; joint-intent and signing-authority evidence on file; approved terms equal document terms (201) |
| G-06 | Disbursement | Consummated; lien position confirmed; flood and hazard insurance in force; HVCRE contributed capital verified before any non-nominal advance; payee verified; authorizer and releaser are different users (203) |
| G-07 | Booking | Executed note equals booked loan on amount, rate, dates, accrual basis and payment terms (202); GL mapping, Call Report category, risk weight, CECL segment assigned; YBS flags assigned when AR-14 applies; origination snapshot written |
| G-08 | HMDA register lock for the quarter | Every final action in the quarter has a complete, validated register row or a documented exclusion |

Readings of the gates (added in revision 2).

- **G-03 and G-05 MLA origination checks.** Before an offer, resolve applicable MLA scope, the MAPR limit and prohibited terms. The offer condition does not block a denial or its notice. At consummation, check against the actual obligation terms and require timely written and oral evidence for each covered recipient. Recognize the independently proven applicable oral route without imposing a waiting period that §232.6 does not prescribe. A generic override does not establish evidence of provision. **[P: owner decision 2026-12-09; counsel to confirm]**.

- **G-03 and G-05 ATR.** Before an offer on a covered transaction, G-03 requires a recorded reasonable, good-faith conclusion that the consumer can repay, with supporting evidence. It does not block a denial or notice. G-05 requires that the conclusion and evidence still apply to the actual terms at or before consummation. Unresolved ATR scope or unsupported ability to repay blocks consummation. An unresolved QM classification does not by itself block a supported non-QM transaction. It cannot establish a QM appraisal exemption. **[P: owner decision 2026-12-09; counsel to confirm]**

- **G-03 for a denial.** A failed condition can be the reason for a denial. If every condition applied to a denial, the system would block the denial and its notice. The conditions that apply to every credit decision, offer or denial, are: the workflow state allows a decision; the approver has authority (IC-1); the duties are separate (IC-2); and, for a denial, the adverse reasons are selected (G-04 then controls the notice). The conditions that apply only to a decision to offer credit are: application complete; AR-10, AR-11 and AR-12 resolved; AR-15 within limit; identity verified; underwriting standards met or exceptions approved (CD-1); valuation meets AR-13 and AR-05. An authorized denial is recorded with no exposure approved. **[U]**
- **G-03 joint intent.** For an offer with two or more applicants, require evidence of joint intent at application. An application record that shows each applicant stated joint intent at application satisfies this condition. A joint financial statement or later note signatures do not prove it. Late capture of evidence of contemporaneous intent is distinct from a later statement of intent. An approved override is the only route past the demo G-03 exception for late intent evidence. It retains actor, reason and history; it does not establish the missing legal fact, represent legal compliance, cure a statutory defect or permit a prohibited signature. Do not block a denial or its notice on this offer condition. G-05 retains its independent check. **[P: owner decision 2026-12-09; counsel to confirm]**
- **G-03 organization and activity.** For an offer, require the originating institution and an originating office of that institution. For a business or agricultural request require a supported local activity class. Name the missing or inconsistent item. These checks do not block intake, an authorized denial or its notice. A generic exception is not evidence of an office or classification. **[P: demo working choice; counsel to confirm]**
- **G-08 fiduciary review.** A non-originated fiduciary final action requires review or a documented exclusion; a request-specific EV-16 and matching loan evidence support an origination. Annual reporting-year event treatment remains open. [HMDA evidence limits](./issues/audit-hmda-transfer-boundaries.md).
- **G-08 final action.** Use recorded final action and its action date, with consistent workflow state. Refuse the lock and identify the application and disagreement when state and action conflict. Refuse when AR-08 is missing or indeterminate; otherwise require a validated row or documented exclusion. For withdrawal, the action date can be the date of express withdrawal receipt or the date on the written notification. Approved but not accepted has its own reasonable date rule; origination has its own filing-year rule. These lock refusals are policy. **[P: owner decision 2026-12-09; counsel to confirm]**
- **G-05 and DL-30.** The list of G-05 includes DL-30. A DL-30 completion by a risk-based pricing notice is accepted only after the approval is communicated. A completion by a credit score disclosure follows the timing of § 1022.74(d)(3) (7.2).
- **G-05, DL-33 and DL-34 (revision 3).** DL-33 is due before the extension of credit and DL-34 before commitment. G-05 checks both. When the state of a listed condition is `open`, G-05 blocks, also when an older row passes.
- **G-06 and IC-2.** The authorizer and the releaser of one disbursement are always two different users. A compensating control cannot change that (section 10).


**Revision 5 evidence checks.** G-03 and G-05 read current applicable eligibility allocations; an authorized denial is not an offer. G-05 and G-06 check scoped flood coverage and documented private-policy assessment. G-06 requires a current evaluation for the affected legacy HVCRE exclusions and preserves separate non-nominal advance verification. These stops do not rewrite a booked snapshot or prove a historical violation.

#### 7.4 Roles of the acts (added in revision 2)

Section 7.2 says that a user with the role of the act records a condition. The specification did not say which role. This table is the working map of the proof of concept. A job title is not delegated authority: IC-1 and IC-2 still apply to each act. The institution must confirm the map. **[P: adopted for the proof of concept; counsel to confirm]**

| Act | Roles that may record it | Evidence | Independent approval |
|---|---|---|---|
| Plain condition event (DL-17, DL-26, DL-28, DL-34 and the other conditions of G-05) | `loan_officer` | A document reference or a note. The note is required | None |
| Waiver of a waiting period (DL-R3) | Its own act, not the plain condition path | The statement of the consumer | None |
| Override of a rule result | `approver`, `compliance` | Reason and authority (3.9) | A second user, not the one who asked |
| Refuse an override request (revision 3) | `approver`, `compliance` | The user, the time and the reason (3.9) | A second user, not the one who asked |
| Committee decision | `approver` with delegation | The event `committee_decision_made` | IC-1 |
| Notice delivery (send, receipt), also of the notice of action | `loan_officer`, `customer_service_rep`, `compliance` | The communication record | None |
| Compensating control (IC-2): approval | `compliance` | A control record | A second user. It never covers authorize versus release of one disbursement |
| Compensating control: request | Staff | The reason | The approval above |
| Fee flags that a rule derives | None: staff cannot key a derived flag | A determination | |
| Take an application, add a party, a credit request or collateral; record intent to proceed, incompleteness, supplied items or withdrawal; add a party relationship; request verification documents | `loan_officer`, `customer_service_rep` | The record | None |
| Mark an application complete; price a credit request; charge a fee | `loan_officer` | The record | None |
| Assign the loan officer or the representative | `loan_officer`, `customer_service_rep`, `compliance` | A reason for a change | None |
| Add other records of the application | `loan_officer`, `customer_service_rep`, `underwriter` | The record | None |
| Record or change a fact | `loan_officer`, `customer_service_rep`, `underwriter`, `compliance` | F-1, F-2. Not for facts that have an act of their own | None |
| Record a document or monitoring information (a write gives no read access, MI-2); record a review request, an evaluation request, the evaluator list or the engaged evaluator | `loan_officer`, `customer_service_rep`, `compliance` | The record | None |
| Request a credit report | `loan_officer`, `customer_service_rep` | The permissible purpose (3.6) | None |
| Record underwriting standards or an exception; record a credit decision | `underwriter`, `approver` | CD-1 | IC-1, IC-2 |
| Record the credit narrative | `underwriter` | The text | None |
| Confirm adverse reasons | `underwriter`, `approver`, `compliance` | G-04 | A user who is not in `decided_by` |
| Record the answer of the applicant to a counteroffer or a commitment | `loan_officer`, `customer_service_rep` | The record | None |
| Order a valuation | `loan_officer`, `customer_service_rep` | The order | IC-2: the user who orders does not decide |
| Complete a valuation | `appraiser` for the kinds `appraisal`, `valuation` and no kind (only the evaluator of the order); `loan_officer`, `customer_service_rep` for the other kinds | 3.5 | None |
| Choose the valuation that is relied on | `underwriter`, `approver` | The record | IC-2: choosing is part of the duty to order the valuation. The user who chooses does not decide without a compensating control. **[P: owner decision 2026-12-08; counsel to confirm]** |
| Schedule the credit review committee | `approver`, `compliance` | The event | None |
| Run determinations, request an override, close a task | Staff | The record | The approval of an override is above |
| Record executed terms, consummate, book a loan | `closer` | The record | G-05, G-07 |
| Authorize a disbursement, change a payee | `funding_authorizer` | The record | IC-2 |
| Release a disbursement | `funding_releaser` | The record | IC-2 and G-06 |
| Build, lock or document an exclusion of the HMDA register | `compliance` | The register | G-08 |
| Propose and approve parameters; set the demonstration clock; run the daily job; receive an interface batch | `administrator` | The record | IC-7 for parameters |

Staff means each role of this section but `appraiser` and `examiner`. **[P: adopted for the proof of concept; counsel to confirm]** (`docs/institution/decisions.md`, P-13). Each act that changes data names its roles. An act with no named role is refused.

Read access (added in revision 3). **[P: adopted for the proof of concept; counsel to confirm]**

- An institution can give read-only access for an audit or an examination (role `examiner`). A user with only read-only access changes no record of an application, a loan or a parameter. A comment on the product is not such a record, and each user can record one.
- Read-only access gives no read access to the monitoring information (MI-2). The examiner reads the log of access to it.
- A user whose only role is `appraiser` reads the orders to the evaluator party of that user and the property data of 3.5, and no other record of an application. The user of an appraiser is linked to the evaluator party for which the user works.
- A job role is not delegated authority.

Each condition event of 7.2 gets its own roles when the institution fills this table. Until then the role of the first row applies to all of them. **[U]**

#### 7.5 Compliance marks (added in revision 3)

A compliance mark is a summary for a reader. It is not a gate, a determination or a legal conclusion, and it replaces none of them. The marks and the regimes are institution policy **[P: adopted for the proof of concept; counsel to confirm]** (`docs/institution/decisions.md`, P-16).

A regime is a group of rules and deadlines of one regulation. Each application has one mark for each regime. The worst mark wins, for a regime and for its subjects. The outcome after an approved override counts.

| Mark | When |
|---|---|
| `out_of_compliance` | A legal deadline (class M) of the regime is `missed`, or the application went past the milestone of a gate while a condition of the regime was not met |
| `attention` | Not the mark above, and: a rule has no determination; or an outcome is `indeterminate`; or an open legal deadline is due within the warning lead; or an override waits for approval |
| `in_compliance` | The regime applies, and no mark above applies |
| `not_applicable` | The outcome of each rule of the regime says that the regime does not apply, and no mark above applies |

An `indeterminate` outcome is never `in_compliance` and never `not_applicable` (DT-1). Each mark shows its reasons, with the rule or the deadline and the citation. A person who cannot see color must be able to read the mark.

Each citation that the product shows links to an official public source of the text, for example the eCFR for a section of the Code of Federal Regulations. This holds for the reasons of a mark, for the rationale of a determination (3.9) and for each other place where the product shows a rule, a deadline or a citation. **[P: owner decision 2026-12-08; counsel to confirm]**

| Regime | Rules and deadlines | Regulator |
|---|---|---|
| `reg_z_trid` | AR-03, AR-04, AR-22; DL-01 to DL-07b | To verify |
| `hpml` | AR-05; DL-15 to DL-17 | To verify |
| `ecoa` | AR-06, AR-07; DL-08 to DL-14b | Farm Credit Administration |
| `hmda` | AR-08; DL-31, DL-32 | To verify |
| `fcra` | AR-17, AR-18; DL-30 | To verify |
| `flood` | AR-16; DL-26 to DL-29 | Farm Credit Administration |
| `fca_borrower_rights` | AR-09; DL-18 to DL-25 | Farm Credit Administration |
| `fca_eligibility` | AR-10, AR-11 | Farm Credit Administration |
| `territory` | AR-12; DL-33 | Farm Credit Administration |
| `collateral_evaluation` | AR-13 | Farm Credit Administration |
| `lending_limit` | AR-15; DL-34 | Farm Credit Administration |
| `ybs` | AR-14 | Farm Credit Administration |
| `hvcre` | AR-19 | Farm Credit Administration |
| `respa` | AR-20; DL-35 to DL-40 when independently applicable | To verify |

For `respa`, evaluate each request and each applicable duty separately. Unknown coverage or evidence remains attention. A qualifying early denial or withdrawal affects only the applicable list occurrence under its source rule; a later missed or completed duty stays visible with its due date and evidence. Do not make one request green from another request’s disclosure. **[P: owner decision 2026-12-09; counsel to confirm]**

AR-01 and AR-02 have no regime, because the other rules read them. The regulator of a Farm Credit Administration regime is a reading from the part of 12 CFR chapter VI that holds the rule, or from section 1.1. **[U]**

Readings of the proof of concept **[U]**: the milestones are an offer of credit (G-03), the notice of adverse action (G-04), consummation (G-05), a released disbursement (G-06) and booking (G-07). An `indeterminate` outcome after consummation is `out_of_compliance`, because G-05 permits none. An open `not_before` row alone gives no `attention`. A clock with no stop evidence (7.2) can show as missed although a person did the act.

Determine coverage for each Part 617 right independently. AR-09 and its EIR result do not decide Subpart D coverage. For covered decisions, § 617.7300 requires prompt written notice to all primary applicants; adverse decisions also require reasons and the review procedure. The 30-day review request period starts on receipt. The FCA examination manual excludes rural-home loans under § 613.3030 and farm-related service business loans under § 613.3020 from Subpart D decision notices. Do not extend that exclusion to all Part 617 rights or infer it from consumer purpose alone. Apply the limited waiver and secondary-market exceptions of §§ 617.7010 and 617.7015 separately. Missing coverage facts require attention **[U]**. A favorable review requires a new evaluation of closing duties; it does not prove closing.


The examiner evidence review described in 3.9 is separate from these regime marks. A missing configured determination or unsupported comparison is visible as not run; a same-source conflict identifies both recorded values without selecting a winner. The live LOS catalog and the sibling audit's regime list are separate inventories. [Cross-regime evidence limits](./issues/audit-cross-regime-evidence.md).

#### 7.5 MLA regime and gate evidence (240–247)

Regime `mla` is assessed per request and consumer. Unknown scope or needed proof is attention, not not-applicable. G-03 checks covered credit's MAPR and prohibited terms before offer where applicable; G-05 checks them again and verifies recipient-specific written/oral evidence by obligation. A no-coverage finding needs positive evidence. Preserve other regime assessments and historical records.

### 8. Notices and disclosures

Each template lists the content the rule requires. Templates are versioned; the rendered copy is stored (3.10).

| ID | Notice | Required content | Source |
|---|---|---|---|
| N-01 | Notice of action taken (combined ECOA, FCA, FCRA) | Statement of action; creditor name and address; ECOA anti-discrimination notice naming the Farm Credit Administration as the administering agency; specific principal reasons; statement that the applicant may request review; that a written request must be made within 30 days after receiving the notice; brief explanation of the review process, including the independent collateral evaluation process, whom to contact, and the right to appear in person before the credit review committee. If a consumer report was used: AR-17 content | § 1002.9(a)(2), (b) **[V]**; § 617.7300 **[V]**; 15 U.S.C. 1681m **[U]** |
| N-02 | Notice of incompleteness | Information needed; reasonable period to provide it; statement that failure to provide it will result in no further consideration | § 1002.9(c)(2) **[V]** |
| N-03 | Right to receive appraisal copies | Right to a copy of all written appraisals developed in connection with the application. For HPMLs the Reg Z statement is satisfied by this notice | § 1002.14(a)(2); § 1026.35(c)(5) **[V]** |
| N-04 | FCA initial disclosure | Interest rate; effective interest rate; amount of stock or participation certificates required and included in the EIR; all origination charges included; statement that required stock is at risk and may be retired only at the board's discretion; the loan options available with the terms and borrower rights for each. Adjustable rate: when and how much the rate can change, how often, limits, factors considered, and for an external index how to obtain index information and when written notice of changes will be given. Must not be combined with unrelated information | § 617.7120, § 617.7130 **[V]** |
| N-05 | Right to interest-rate review | That the borrower may request a review of the rate charged; on request the lender reviews, explains the basis in writing, and explains how credit status may be improved | § 617.7200 **[V]** |
| N-06 | Notice of special flood hazards | Warning that the structure is in an SFHA; description of purchase requirements; availability of NFIP and private coverage; encouragement to compare policies; whether federal disaster relief may be available. Record of borrower receipt retained | § 614.4955(b), (d) **[V]** |
| N-07 | Flood escrow notice | Substantially the model clause in Subpart S Appendix A | § 614.4935(b) **[V]** |
| N-08 | Loan Estimate, Closing Disclosure | Per §§ 1026.37 and 1026.38; data comes from 3.4, 3.7 and the fee history | **[U]** for content |
| N-09 | Committee decision | Decision and reasons, in writing, promptly after the decision | § 617.7310(e) **[V]** |
| N-10 | Monitoring information request | Statement that the information is requested by the federal government to monitor compliance, that furnishing it is voluntary, and that the lender must note ethnicity, race and sex by observation or surname if not furnished in person | § 1002.13(b), (c) **[V]** |
| N-11 | Territory notice to other FCS institutions | Borrower, operations location, credit type | § 614.4070(b) **[V]** |

- **N-R1.** N-01 is generated from the decision record. Reasons print in ranked order and may not be edited as free text.
- **N-R2.** For a covered decision under § 617.7300, send written notice to all primary applicants **[V]**. Each delivery is its own `COMMUNICATION`.
- **N-R3.** Electronic delivery to a consumer requires recorded E-SIGN consent before the first electronic disclosure **[U]**. For this rule, a party is a consumer when it is a natural person: `party_kind` is `individual`, or `party_kind` is not on file. This is the more restrictive reading.

Notices for risk-based pricing (added in revision 3). The table above does not list them, and they have no ID yet. The proof of concept calls them N-12 and N-13.

- **Risk-based pricing notice** (AR-18, `notice_required`). Content: § 1022.73(a)(1), which includes the credit score data when a score set the terms. Form: § 1022.73(b); it can be oral, written or electronic. Timing: DL-30. **[V]**
- **Credit score disclosure** (AR-18, `score_disclosure_exception`). Content: § 1022.74(d)(1)(ii), which includes the information of section 609(g) of the FCRA and the distribution of scores. Form: § 1022.74(d)(2); it is in writing, in a form that the consumer can keep. Timing: § 1022.74(d)(3); DL-30 counts the disclosure at that time, also before the approval is communicated (7.2). **[V for § 1022.74; U for the text of section 609(g)]**
- Track each required disclosure by request, consumer and act. Keep scores private. Under § 1022.75(c), give score disclosures separately to each consumer; a score-free risk-based pricing notice may be joint only for consumers at the same address. DL-30 needs evidence for each required recipient. The demo tracks supported request and consumer evidence. Application-level borrower membership and ambiguous older records remain limits (s06-score-duty-basis, s07-score-evidence-limits).
- A missing score alone does not establish the § 1022.74(f) exception. The creditor must regularly obtain scores and provide the applicable score disclosures, receive no score from its regular agency, obtain no score from another agency for the credit, and provide the prescribed notice. Apply the grant and timing conditions. Missing facts remain `indeterminate`.
- A distribution of scores that is not real is only for a demonstration, and the notice must say that the bureau is fictional.

Readings that the notice functions use (added in revision 1). **[U]** Counsel or compliance must read each wording against the regulation.

- **Notice N-01.** The creditor name and address come from the institution parameter `institution_address` (1.1). If it is not set, no N-01 is produced.
- **Notice N-04.** The rights of each loan option are two fixed sentences (an explanation on request; the right to decline and choose another option) and the prepayment terms. For an external index the text says that the borrower can ask the institution for the index information and that written notice comes before the new rate takes effect. It gives no number of days. When `rate_type` is not `fixed`, the facts of an adjustable rate are needed; a missing fact stops the notice. Compare the wording with §§ 617.7120 and 617.7130.
- **Notice N-06.** The text says that federal disaster relief "may be available" when the community takes part in the NFIP and "may not be available" when it does not. A missing or `Unknown` NFIP status stops the notice. Compare the wording with § 614.4955.
- **Notice N-07.** The template follows the model clause of Subpart S Appendix A in substance only. It explains that escrow may be required for flood insurance premiums and fees, that required escrow payments are collected with loan payments and held in an escrow account, and that the duty to keep the insurance in force stays. Provide N-07 with N-06 when escrow is required under § 614.4935(a)(1) or (c)(2), or may become required under (a)(3) during the loan term. A known current (a)(2) exception that can cease does not by itself stop the notice. Use conditional language: federal law may require escrow and, if the lender notifies the borrower that escrow is required, the borrower must pay the premiums and fees with loan payments. For genuinely unknown scope, keep DL-29 open and G-05 blocked pending the facts. **[P: owner decision 2026-12-09; counsel to confirm]** **A person must compare the template with the model clause.**
- **Notice N-08.** The proof of concept supports structured content for bounded transactions and also retains older summary sheets. A summary is not a complete disclosure. Unsupported products and missing settlement evidence remain in review. Generated content alone does not establish delivery of compliant forms. The project does not reproduce the official form layouts. **[P: owner decision 2026-12-09; counsel to confirm]**
- **Notice N-09.** The notice reads the event `committee_decision_made` (3.11). Its text is "Denial upheld" or "Denial reversed". For an upheld denial it prints the ranked reasons.

| ID | RESPA document | Required content | Source |
|---|---|---|---|
| N-14 | Homeownership counseling list | Written list for the applicant location from the CFPB site or CFPB/HUD data obtained no earlier than 30 days before provision; one primary-liability applicant may receive it; actual source, recipient and provision evidence | §1024.20 |
| N-15 | Special information booklet | Applicable official unaltered booklet and lawful provision | §1024.6 |
| N-16 | Good faith estimate | Applicable estimate and required information | §1024.7 |
| N-17 | HUD-1 settlement statement | Applicable settlement information | §§1024.8, .10 |
| N-18 | Affiliated-business disclosure | Separate disclosure to each referred person, relationship or financial interest and estimated charge or range | §1024.15(b)(1) |
| N-19 | Initial escrow account statement | Monthly payment and escrow share; itemized charges and dates; cushion and trial running balance | §1024.17(g)(1) |

A simulated list, booklet or disclosure is labeled fictional and is not evidence of actual legal delivery or current HUD approval. Preserve a distinct actual-authority source and content/version, recipient and provision record. Do not allow a fictional list or a summary to complete a real legal duty. **[P: owner decision 2026-12-09; counsel to confirm]**

For §1024.17, aggregate analysis precedes establishment; the cushion is no greater than one-sixth of estimated annual payments, subject to a lower contractual or state limit; monthly charges follow §1024.17(c). The initial statement and calculation are specified here and deferred to `t07-escrow-estimate`. Establishment of an account is a separate predicate; this section does not itself require one. §1024.12 prohibits the specified disclosure-preparation charges. A record of a referral, relationship and compensation can support review under §1024.14; it does not detect or determine a kickback. §1024.16 concerns a seller's required title insurer and is not a universal lender title-provider ban.

| N-20 | Military Lending Act disclosures | Retainable MAPR statement, applicable Regulation Z disclosures and payment-obligation description; separately prove oral method and actual timing for each consumer | 32 CFR 232.6 |


#### N-08 content and calculation evidence (050, 057, 068–070, 077–078, 119, 132)

The product shall build the content below as structured data and print each applicable item. These inventories describe content, not the official layout or evidence of compliance. Line limits below come from the source note; the official form layout and its section letters were not verified **[U]**. Keep inapplicable items blank; omit the adjustable tables when they do not apply. The source notes and the source check identify the limits of the review. Most commentary on sections 37 and 38(j) and (k) was not checked; those readings are **[U]** and require review under `t01-trid-unverified`. **[P: owner decision 2026-12-09; counsel to confirm]**

**Loan Estimate, § 1026.37.** Applicability and conditional details appear in each row.

| Paragraph | Item | Data, calculation and applicability |
|---|---|---|
| (a)(1), (a)(2) | Form title, form purpose | Constants; "Loan Estimate". "Save this Loan Estimate to compare with your Closing Disclosure." |
| (a)(3) | Creditor | Name and address |
| (a)(4) | Date Issued | Date the creditor mails or delivers the form |
| (a)(5) | Applicants | Name and mailing address of each consumer to whom the Loan Estimate will be delivered |
| (a)(6) | Property | Address with zip code. If no address, the location with zip code; A zip code is always required (comment 37(a)(6)-1). List all properties that secure the loan |
| (a)(7) | Sale Price, or Prop. Value | With a seller: contract sale price. Without a seller: estimated value; Use the creditor's own estimate or appraisal if it has one. If not, the consumer's estimate (comment 37(a)(7)-1) |
| (a)(8) | Loan Term | Term to maturity in months; Whole years: "N years". More than 24 months and not whole years: "15 yr. 5 mo." for 185 months. Less than 24 months and not whole years: "16 mo.". 12 months: "1 year" (comment 37(a)(8)-1) |
| (a)(9) | Purpose | Intended use; Test in order: "Purchase", "Refinance" (refinances an existing obligation secured by the same property), "Construction", "Home Equity Loan" |
| (a)(10)(i) | Product | Rate type; "Adjustable Rate" if the rate may increase and the future rates are not known at consummation. "Step Rate" if the changes are known. If not, "Fixed Rate" |
| (a)(10)(ii) to (iv) | Product feature and periods | Features, introductory period, first adjustment period; Show only the first feature that applies, before the product, in this order: Negative Amortization, Interest Only, Step Payment, Balloon Payment, Seasonal Payment. Examples (comment 37(a)(10)-1, -2): "5/3 Adjustable Rate", "0/3 Adjustable Rate", "5 Year Interest Only, Fixed Rate". A period of 31 months is "2.58". A period of 18 months is "18 mo." |
| (a)(11) | Loan Type | Guarantee or insurance; "Conventional", "FHA", "VA", or "Other" with a short description |
| (a)(12) | Loan ID # | Identifier; Unique for each transaction |
| (a)(13) | Rate Lock | Locked yes or no. If yes: date, time, time zone when the lock ends; Also the date, time and time zone "at which estimated closing costs expire". After the consumer indicates intent to proceed, this expiry is blank on revised estimates (comment 37(a)(13)-4) |
| (b)(1) | Loan Amount | "the face amount of the note"; Not rounded. Drop ".00" |
| (b)(2) | Interest Rate | Rate at consummation; Adjustable rate, rate not known: "the fully-indexed rate", the index value plus the margin. Percentage rule |
| (b)(3) | Principal & Interest | Initial periodic payment; Label starts with the unit-period ("Monthly"). Not rounded |
| (b)(4) | Prepayment Penalty | Yes or no. A charge for early repayment of principal is a prepayment penalty, except for the specified bona fide third-party charge waived by the creditor under § 1026.37(b)(4). |
| (b)(5) | Balloon Payment | Yes or no; "a payment that is more than two times a regular periodic payment." Includes loans with only one or two payments. A final payment that differs only by cent rounding is not a balloon (comment 37(b)(5)-1.iv) |
| (b)(6) | "Can this amount increase after closing?" | Yes or no for (b)(1), (b)(2), (b)(3); If yes, the next two rows. Whole dollar. Percentage rule. A plain fixed rate loan answers no three times. The loan amount detail, (b)(6)(i), applies only to negative amortization |
| (b)(6)(ii) | Interest rate detail | Adjustment frequency. Date of first adjustment. Maximum rate. First date at the maximum; Adjustable rate and step rate. Only the first frequency. Refers to the (j) table |
| (b)(6)(iii) | Payment detail | Adjustment frequency. Due date of first adjusted payment. Maximum payment. Date it can first occur. End of an interest only period; Refers to the (i) table if a change is not caused by the rate |
| (b)(7) | "Does the loan have these features?" | (i) Maximum prepayment penalty and when the penalty period ends. (ii) Maximum balloon payment and its due date; Whole dollar |
| (b)(8) | Timing | Dates are year numbers; (b)(6)(ii): count from the date interest for the first scheduled payment begins to accrue. (b)(6)(iii), (b)(7)(ii): from the due date of the initial payment. (b)(7)(i): from consummation. A change at the start of month 61 is "year 6" (comment 37(b)(8)-1) |
| (c)(1)(i) | Columns | The initial payment is the first column. A new column starts when: (A) the principal and interest payment may change, (B) a scheduled balloon payment occurs, (C) the creditor must automatically terminate mortgage insurance, (D) the anniversary after more than one payment change in one year. A plain fixed rate loan without mortgage insurance has one column |
| (c)(1)(ii) | Limit | Not more than four columns. Later events merge into one range. A final balloon payment always has its own column |
| (c)(1)(iii) | Ranges | Minimum and maximum of principal and interest and of the total. Required for adjustable rate columns after the first (comment 37(c)(1)(iii)(C)-1). Whole dollar |
| (c)(2)(i) | Principal & Interest | Add "only interest" if applicable. Adjustable rate maximum: the rate rises as fast as the caps allow. Minimum: the rate falls as fast as allowed. With no floor, "the minimum interest rate is equal to the margin" (comment 37(c)(2)(i)-1) |
| (c)(2)(ii) | Mortgage Insurance | Maximum premium, same unit-period. Whole dollar. "0" if not required. "-" after termination |
| (c)(2)(iii) | Escrow | Amount paid into escrow. Whole dollar. "0" if no escrow account |
| (c)(2)(iv) | Estimated Total Monthly Payment | Sum of (i) to (iii). Add exact principal and interest to the rounded other amounts, then round |
| (c)(3) | Subheadings | Each column states its years, in whole years from the due date of the initial payment. A mid-year change starts in the next year (comment 37(c)(3)(ii)-1). A final balloon: "Final Payment" |
| (c)(4) | Taxes, Insurance & Assessments | Monthly sum of the 1026.43(b)(8) charges, without mortgage insurance, "even if no escrow account" exists. Whole dollar. State which parts are included and whether each is in escrow |
| (c)(5) | Basis | Property taxes: taxable assessed value after consummation, with known improvements. Insurance: replacement cost in the first year |
| (d), (e) | Closing costs, cash to close and website | Closing costs and cash to close use the corresponding (g) and (h) totals; alternative cash to close applies only with the alternative table; include the specified website. |
| (f)(1) | Origination Charges | Each amount the consumer pays "to each creditor and loan originator for originating and extending the credit". Points are the first line, as a percentage and a dollar amount: "____% of Loan Amount (Points)". Blank if no points; up to 13 lines |
| (f)(2) | Services You Cannot Shop For | Required services from persons other than the creditor or mortgage broker, for which the consumer cannot shop; up to 13 lines |
| (f)(3) | Services You Can Shop For | Required services from other persons, for which the consumer can shop under 1026.19(e)(1)(vi)(A); up to 14 lines |
| (f)(4) | Total Loan Costs | Sum of the three subtotals. This is "D" |
| (g)(1) | Taxes and Other Government Fees | Line 1 "Recording Fees and Other Taxes": recording fees and other government fees and taxes. Line 2 "Transfer Taxes": transfer taxes the consumer pays; up to 2 lines |
| (g)(2) | Prepaids | "Homeowner's Insurance Premium ( ____ months)", "Mortgage Insurance Premium ( ____ months)", "Prepaid Interest ( ______ per day for ____ days @____ %)", "Property Taxes ( ____ months)". The rate is the (b)(2) rate; 4 named lines plus up to 3 others |
| (g)(3) | Initial Escrow Payment at Closing | Homeowner's insurance, mortgage insurance, property taxes: amount per month, number of months, total; 3 named lines plus up to 5 others |
| (g)(4) | Other | Other amounts the consumer is likely to pay at closing that the creditor knows. Separate insurance or warranty products end with "(optional)"; up to 5 lines |
| (g)(5) | Total Other Costs | Sum of the (g)(1) to (g)(4) subtotals. This is "I" |
| (g)(6) | Total Closing Costs | (i) "D + I". (ii) "Lender Credits" as a negative number, blank if none. Then the sum |
| (h)(1)(i) | Total Closing Costs | The (g)(6) amount |
| (h)(1)(ii) | Closing Costs Financed | Comment 37(h)(1)(ii)-1: loan amount minus the estimated total of payments to third parties not shown in (f) and (g). That total includes the sale price. Zero or negative result: $0. Positive result: a negative number, limited to the (g)(6) total |
| (h)(1)(iii) | Down Payment/Funds from Borrower | Purchase: sale price minus (loan amount plus existing loans assumed). Refinance, and purchase where that sum exceeds the sale price: the (h)(1)(v) calculation |
| (h)(1)(iv) | Deposit | Purchase: the earnest money, as a negative number. Other transactions: $0 |
| (h)(1)(v) | Funds for Borrower | Result = total existing debt satisfied minus (loan amount plus existing loans assumed, "excluding any closing costs financed"). Positive: show it in (iii), $0 here. Negative: show it here as a negative number, $0 in (iii) |
| (h)(1)(vi) | Seller Credits | Amount the seller pays toward loan costs and other costs, as a negative number |
| (h)(1)(vii) | Adjustments and Other Credits | Adjustments that need more funds are positive. Credits from persons other than the creditor and seller are negative |
| (h)(1)(viii) | Cash to Close | Sum of (i) to (vii). Positive: the consumer pays. Negative: the consumer receives |
| (h)(2) | Alternative table (optional, no seller) | Loan Amount. Total Closing Costs with the opposite sign. Total Payoffs and Payments. Cash to Close = sum of the three, "from" or "to". Closing Costs Financed = Loan Amount plus Payoffs and Payments, only if greater than zero, limited to the (g)(6) total |
| (i) | Adjustable Payment (AP) Table | Four yes or no questions (interest only, optional, step, seasonal payments) with periods. Then "First Change/Amount", "Subsequent Changes", "Maximum Payment". Whole dollar; Only if the principal and interest payment may change for a reason other than the rate, or the loan has seasonal payments. If not, "this table shall not appear" (comment 37(i)-1). Not for a plain fixed rate or plain adjustable rate loan |
| (j) | Adjustable Interest Rate (AIR) Table | "Index + Margin" (adjustable rate) or "Interest Rate Adjustments" (step rate only). "Initial Interest Rate". "Minimum/Maximum Interest Rate". Change Frequency: "First Change" (month, counted from the date interest for the first payment begins to accrue), "Subsequent Changes". Limits on Interest Rate Changes: "First Change", "Subsequent Changes" (the greatest later limit). Percentage rule; Only if the rate may increase after consummation. Not permitted for a fixed rate loan (comment 37(j)-1) |
| (k) | Contact information | Lender and mortgage broker: name, NMLS ID or license ID. Loan officer: name, NMLS ID or license ID, email, phone; All |
| (l)(1) | In 5 Years | (i) Sum of principal, interest, mortgage insurance and loan costs scheduled through the end of the 60th month after the first payment due date. Loan costs are the (f) costs. (ii) Principal paid in the same period. Use unrounded components, then round to the whole dollar; All |
| (l)(2) | Annual Percentage Rate (APR) | Percentage rule; calculate under Appendix J and § 1026.22; All |
| (l)(3) | Total Interest Percentage (TIP) | Total interest over the life of the loan as a percentage of the credit extended. Include prepaid interest (comment 37(l)(3)-1). Percentage rule; All |
| (m)(1) | Appraisal | Three statements about the appraisal and the copy; Transactions subject to 15 U.S.C. 1639h or 1691(e) |
| (m)(2), (4), (6) | Assumption, Late Payment, Servicing | Whether a later buyer may assume the loan. The late charge (amount or percentage) and the number of days late. Whether the creditor intends to service the loan; All |
| (m)(3) | Homeowner's Insurance | Statement; Creditor's option |
| (m)(5) | Refinance | Required statement that refinancing depends on future finances, property value and market conditions and may not be available.; All |
| (m)(7) | Liability after Foreclosure | Statement about loss of State law protections; Refinance purpose only. Not permitted on other loans (comment 37(m)(7)-1) |
| (m)(8) | Construction loans | Statement that the creditor may issue a revised disclosure "any time prior to 60 days before consummation"; Optional. New construction |
| (n) | Signature statement | With a signature line, confirm receipt and state that signature does not require acceptance. Without one, state that receipt or a signed application does not require acceptance.; All, one of the two |

**Closing Disclosure, § 1026.38.** Actual terms and settlement costs govern. Estimates are used only where the actual amount is unknown. Each cost identifies the payer and timing.

| Paragraph | Item | Data, calculation and applicability |
|---|---|---|
| (a)(1), (2) | Form title; purpose statement | Fixed text; Always |
| (a)(3)(i), (ii) | Date Issued; Closing Date | Date the Closing Disclosure is delivered or mailed; date of consummation. Receipt and its presumption are separate from Date Issued; Always |
| (a)(3)(iii) | Disbursement Date | Purchase: date the cash to close or cash to seller is expected to be paid. Other: date some or all of the loan amount is expected to be paid to the consumer or a third party other than a settlement agent; Always |
| (a)(3)(iv) to (vi) | Settlement Agent; File #; Property | Agent name; agent file number; property address; Always |
| (a)(3)(vii) | Sale Price, or Appraised Prop. Value | Contract sale price (seller). Appraised value (no seller). Label "Estimated Prop. Value" if no appraisal (comment 38(a)(3)(vii)-1); Always |
| (a)(4) | Borrower; Seller; Lender | Names; mailing address of borrower and seller; Seller where applicable |
| (a)(5)(i) to (v) | Loan Term; Purpose; Product; Loan Type; Loan ID # | As 1026.37(a)(8) to (12). Purpose: Purchase, Refinance, Construction, Home Equity Loan. Product: Adjustable Rate, Step Rate or Fixed Rate, preceded by the first applicable feature (Negative Amortization, Interest Only, Step Payment, Balloon Payment, Seasonal Payment). Loan Type: Conventional, FHA, VA, Other; Always |
| (a)(5)(vi) | MIC # | Case number of any mortgage insurance policy; "if required by the creditor" |
| (b) | Loan Terms | As 1026.37(b): loan amount, interest rate, periodic principal and interest, prepayment penalty (yes/no, maximum amount, year the penalty period ends), balloon payment (yes/no, maximum amount, due year); for the first three, "Can this amount increase after closing?" with details; Loan amount unrounded; no decimals if whole ((t)(4)(iii)). Rate: (t)(4)(ii). Principal and interest shows cents. Amounts under 1026.37(b)(6) and (7) round to the nearest dollar; Always |
| (c) | Projected Payments | As 1026.37(c)(1) to (4), except (c)(4)(vi): up to four payment periods, each with principal and interest, mortgage insurance, escrow and total; then taxes, insurance and assessments; a reference to (l)(7); Escrow amount: from the Regulation X escrow analysis (12 CFR 1024.17) if the loan is subject to RESPA; otherwise that analysis or the 1026.37(c)(5) method. Rounding as on the LE; Always |
| (d)(1) | Costs at Closing | Closing Costs with Loan Costs, Other Costs, Lender Credits; Cash to Close; Closing Costs = (f)(4) + (g)(5) + (h)(3). Cash to Close = (i)(9)(ii); Standard table |
| (d)(2) | Cash to Close, alternative | Amount from (e)(5)(ii); from or to the consumer; Alternative table |
| (e) | Alternative Calculating Cash to Close | Loan amount, total closing costs, costs paid before closing, total payoffs and payments, cash to close, and closing costs financed; use § 1026.38(e) and the comparison rules below; Alternative table |
| (f)(1) | Origination Charges | Each charge in 1026.37(f)(1); points as a percentage of the loan amount and a dollar amount; creditor-paid compensation to a third-party loan originator, with the originator's name; Total = sum of items borrower-paid at or before closing; Always |
| (f)(2) | Services Borrower Did Not Shop For | Each required service the consumer did not shop for; payee name; Total borrower-paid. Includes a shoppable service when the consumer chose a provider on the creditor's written list; Always |
| (f)(3) | Services Borrower Did Shop For | Each required service the consumer shopped for; payee name; Total borrower-paid. Includes a shoppable service when the consumer chose a provider not on the list; Always |
| (f)(5), (f)(4) | Loan Costs Subtotals; Total Loan Costs (Borrower-Paid) | (f)(5) = (f)(1) + (f)(2) + (f)(3), borrower-paid at or before closing. (f)(4) = sum of the borrower-paid amounts in (f)(5); Always |
| (g)(1) | Taxes and Other Government Fees | Recording fees (deed and security instrument amounts shown separately); each transfer tax with the government entity; Total borrower-paid; Always |
| (g)(2) | Prepaids | As 1026.37(g)(2): homeowner's insurance premium (months), mortgage insurance premium (months), prepaid interest (amount per day, days, rate), property taxes (months); payee; Prepaid interest uses the rate in (b). A negative result is disclosed as negative. Disclose $0.00 if none (comments 38(g)(2)-2 to -4); Always |
| (g)(3) | Initial Escrow Payment at Closing | Itemize monthly charges, number of months and amounts; show aggregate adjustment last and total borrower-paid; Escrow account |
| (g)(4) | Other | Other charges for services required or obtained in the real estate closing; payee; Title insurance items start with "Title -". Separate insurance, warranty, guarantee or event-coverage premiums end with "(optional)"; Always |
| (g)(6), (g)(5) | Other Costs Subtotals; Total Other Costs (Borrower-Paid) | (g)(6) = (g)(1) to (g)(4), borrower-paid at or before closing. (g)(5) = sum of the borrower-paid amounts in (g)(6); Always |
| (h)(2) | Closing Costs Subtotals | (f)(5) + (g)(6) for borrower-paid; also totals of the seller-paid and paid-by-others columns; Always |
| (h)(3) | Lender Credits | General credit from the creditor; amount of any tolerance refund in it; "as a negative number", borrower-paid at closing. A credit for a specific charge goes in the paid-by-others column of that charge instead (comment 38(h)(3)-1); Always |
| (h)(1) | Total Closing Costs (Borrower-Paid) | Borrower-paid (h)(2) + (h)(3); Always |
| (h)(4) | Labels and order | LE label and LE order of each cost; Same terminology and sequence as the LE; Always |
| (i) | Calculating Cash to Close | Total closing costs, costs paid before closing, financed closing costs, down payment, deposit, funds for borrower, seller credits, adjustments and cash to close; use § 1026.38(i) and the comparison rules below; Standard table |
| (j) | Summary of borrower's transaction | (j)(1): amounts due from borrower (sale price, personal property, closing costs paid at closing, adjustments). (j)(2): amounts already paid (deposit, loan amount, loans assumed, seller credit, other credits, adjustments); Cash to Close = (j)(1)(i) minus (j)(2)(i). Positive: due from the consumer. Negative: due to the consumer (comment 38(j)(3)(iii)-2). Items marked "P.O.C." stay out of the totals; Standard table |
| (k) | Summary of seller's transaction | Amounts due to and due from the seller; Cash = (k)(1)(i) minus (k)(2)(i); Seller |
| (l)(1) to (6) | Assumption; Demand Feature; Late Payment; Negative Amortization; Partial Payments; Security Interest | Yes/no facts from the legal obligation; late charge and days; partial payment policy; property address with zip code; Always |
| (l)(7) | Escrow Account | Whether an account exists; if it does, first-year escrowed and non-escrowed property costs, initial and monthly payments; otherwise first-year property costs, waiver fee and reason; include future statements; Always |
| (m) | Adjustable Payment (AP) Table | As 1026.37(i); Dollar amounts round to the nearest dollar; Only if principal and interest may change for a reason other than a rate change, or the product is Seasonal Payment. Otherwise "this table is not permitted" (comment 38(m)-3) |
| (n) | Adjustable Interest Rate (AIR) Table | As 1026.37(j): index and margin, initial rate, minimum and maximum rate, change frequency, limits on changes; Percentages: (t)(4)(ii); Only if the rate may change after consummation (comment 38(n)-3) |
| (o) | Loan Calculations | Total of payments, finance charge, amount financed, APR and total interest percentage; apply § 1026.38(o); Always |
| (p) | Other Disclosures | Appraisal; Contract Details; Liability after Foreclosure (State law); Refinance; Tax Deductions; Fixed statements; Appraisal only if 15 U.S.C. 1639h or 1691(e) applies |
| (q), (r), (s) | Questions notice; Contact Information; signature statement | For lender, mortgage broker, real estate brokers and settlement agent: name, address, NMLS ID or State license ID, contact person, contact ID, email, phone; Each party that takes part |
| (t) | Form and rounding | (t)(1): only the required information, in the form's order. (t)(3): form H-25 is mandatory for a federally related mortgage loan; otherwise "substantially similar"; See below; Always |

Keep exact calculation evidence, the amounts printed under each applicable rounding rule, and the actual non-rounded estimate for later comparison as distinct values. Under § 1026.37(o)(4), sum rounded components when that rule calls for it; other totals use unrounded components before rounding, including the (l) amounts. The Closing Disclosure compares the actual non-rounded estimate with the final amount, even when its displayed Loan Estimate column is rounded. An equal amount is not a change; a one-cent difference is a change even if both display alike. Apply the standard and the alternative cash-to-close tables separately. Do not add a change narrative to a row that does not require one. **[V]**

**Cash-to-close comparisons.** Use the most recent provided Loan Estimate. Print the Loan Estimate column to the nearest dollar and the final column to cents. Where a change statement is required, compare the actual non-rounded estimate, not the printed value. If equal, say no and add no change narrative. If different for a reason other than display rounding, say yes and give the applicable row statement below. The direction of a change to a negative amount is an author inference: comparing the size of the payment or credit is **[U]** (`t01-trid-unverified`).

For the standard table (§ 1026.38(i)), the estimate column takes the corresponding § 1026.37(h)(1) row except as stated. The final column and change statement are:

| Paragraph and row | Final amount | Statement when changed |
|---|---|---|
| (i)(1) Total Closing Costs | § 1026.38(h)(1), positive | Use the total-closing-cost statement below. |
| (i)(2) Closing Costs Paid Before Closing | Borrower-paid before-closing part of (h)(2), negative; the estimate is zero | State that the consumer paid the amount before consummation. |
| (i)(3) Closing Costs Financed | Loan amount less payments to third parties not otherwise in (f) or (g), including sale price, construction costs and debt payoffs. If the result is nonpositive, use zero. If positive, show it as negative, capped in absolute value at (h)(1). | State that the consumer included closing costs in the loan amount, increasing that amount. |
| (i)(4) Down Payment/Funds from Borrower | For a simple purchase, sale price less loan amount and assumed loans. For other transactions use the split calculation below. | State whether the payment increased or decreased and refer to the details in (j)(1) or (j)(2). |
| (i)(5) Deposit | (j)(2)(ii), negative | State whether it increased or decreased and refer to (j)(2)(ii). |
| (i)(6) Funds for Borrower | Zero for a simple purchase; otherwise use the split calculation below. | State whether the amount increased or decreased. |
| (i)(7) Seller Credits | (j)(2)(v), negative | Refer to (j)(2)(v), the seller-paid column, or both, as applicable. |
| (i)(8) Adjustments and Other Credits | Add (j)(1)(iii) and (v) amounts not already used in (i)(4) or (i)(6), and (j)(1)(vi) through (x); subtract (j)(2)(vi) through (xi). | Refer to the details in (j)(1) and (j)(2). |
| (i)(9) Cash to Close | Sum (i)(1) through (i)(8); it equals (j)(3)(iii). Show a negative result as negative. | No narrative is required. |

For a refinance, a purchase with simultaneous subordinate financing or improvements, or a purchase where the loan plus assumed loans exceeds the price, calculate X as existing debt satisfied under (j)(1)(ii), (iii) and (v), less the loan amount plus assumed loans, excluding financed closing costs. If X is positive, put X in (i)(4) and zero in (i)(6); if negative, put zero in (i)(4) and X in (i)(6); if zero, both are zero. The note reads the exclusion as subtracting the absolute financed closing costs from the loan amount. That interpretation is **[U]** (`t01-trid-unverified`).

For the alternative table (§ 1026.38(e)), use it only without a seller or for simultaneous subordinate financing, and use it when the Loan Estimate used § 1026.37(h)(2). It accompanies the alternative costs-at-closing and payoffs-and-payments tables. The estimate and final columns and change statements are:

| Paragraph and row | Estimate and final amounts | Statement when changed |
|---|---|---|
| (e)(1) Loan Amount | Estimate: § 1026.37(b)(1). Final: § 1026.38(b) loan amount. | State whether the amount increased or decreased. |
| (e)(2) Total Closing Costs | Estimate: § 1026.37(h)(2)(ii). Final: (h)(1) with its sign reversed. | Use the total-closing-cost statement below. |
| (e)(3) Closing Costs Paid Before Closing | Estimate: zero. Final: borrower-paid before-closing part of (h)(2), positive. | State that the consumer paid the amount before consummation. |
| (e)(4) Total Payoffs and Payments | Estimate: § 1026.37(h)(2)(iii). Final: payoffs-and-payments table total with its sign reversed. | Refer to the payoffs-and-payments table. |
| (e)(5) Cash to Close | Estimate: § 1026.37(h)(2)(iv), with from or to. Final: sum (e)(1) through (e)(4), displayed positive with from or to the consumer. | No narrative is required. |
| (e)(6) Closing Costs Financed | No estimate column. If (e)(1)(ii) plus (e)(4)(ii) is not positive, report no financed costs. Otherwise show the positive amount, capped at (h)(1) less borrower-paid costs before closing. | No narrative is required. |

The note infers that a positive sum in (e)(5) is cash to the consumer and a negative sum is cash from the consumer. This sign reading is **[U]** (`t01-trid-unverified`).

For a changed Total Closing Costs amount in either table, state that it changed and refer only to the affected loan-cost subtotal (f)(4), other-cost subtotal (g)(5), or both. When the increase exceeds the applicable limits, state the total excess. If a refund is given, refer to lender credits (h)(3) or the applicable principal reduction: (j)(1)(v) for the standard table or (t)(5)(vii)(B) for the alternative table. Sum the separate excess categories and exclude an estimated service not obtained. **[V]**

For good faith, classify each charge from the service, payee and affiliate relationship, whether the service is required, shopping permission, list delivery, actual provider selection and the estimate basis. Apply the no-limit exceptions before the payee rule. An estimate must use the best information reasonably available. Missing list delivery can create both a ten-percent group charge and a separate DL-03 violation. Compare final consumer-paid or imposed amounts at consummation or settlement, whichever is later, to the applicable unrounded baseline. Test each zero-tolerance charge, and test the ten-percent group as an aggregate. Exclude from the group baseline services not obtained. Treat reduced lender credits as increased charges. **[V]** The reading that a decrease in one zero-tolerance charge cannot offset another increase and the treatment of both sides of an off-list service are **[U]**; see issue `t01-trid-unverified`.

The original estimate is the baseline unless an authorized, timely revision applies. Record its reason, date and effect on each charge. A valid initial or corrected Closing Disclosure can establish a revised baseline. Only reset affected charges. A changed circumstance for the ten-percent group must meet the group threshold; qualifying changes can accumulate. Consumer requests, rate lock, expiry and qualifying construction delay also have their own conditions. A revised Loan Estimate is due within 3 BD-G of sufficient information, must be received at least 4 BD-P before consummation, and cannot be provided on or after the Closing Disclosure. **[V]**

Sum positive zero-tolerance excesses, credit shortfalls and the amount by which the group exceeds 110% of its baseline. Separate estimated excess from any remaining cure after qualifying credit or reimbursement. EV-16 is actual consummation. DL-07a is met only with evidence of both a qualifying refund and delivery or mailing of a corrected disclosure showing it within 60 calendar days after consummation. **[V]**

Compute APR with Appendix J actuarial cash flows, including odd periods, irregular payments and multiple advances. Use a linear factor for fractional unit periods. An odd first period or first or final payment alone does not make a transaction irregular for § 1026.22: its general accuracy tolerance is 1/8 percentage point; qualifying irregular transactions use 1/4 point. These are disclosure accuracy limits, not solver precision. Apply the additional mortgage accuracy rules where relevant. For an initial variable rate outside the later index formula, apply the actual initial period, then the indexed or formula rate and applicable cap. Classify finance charges under § 1026.4 from the facts; amount financed is principal plus other financed non-finance-charge amounts less prepaid finance charges. Total of payments and total interest percentage follow § 1026.38(o). **[V]** Construction estimates under Appendix D and the unread APR table figures remain **[U]**; see `t01-trid-unverified`.

DL-06 starts a new wait when the disclosed APR becomes inaccurate under § 1026.22, the product changes, or a prepayment penalty is added. A fee change can make APR inaccurate. Apply the mortgage-specific accuracy rules as well as the general tolerance; do not restart solely because a numeric difference crosses a fixed threshold. Other pre-consummation inaccuracies need correction at or before consummation. **[V]**

For escrow, estimate taxes on the assessed value after consummation and insurance on replacement cost as applicable. When Regulation X applies, use § 1024.17 aggregate analysis: schedule annual disbursements and payments, bring the lowest projected balance to zero, and add a cushion no greater than one-sixth of annual disbursements or a lower applicable limit. Dates determine the initial deposit. Show the aggregate adjustment on the Closing Disclosure, not the Loan Estimate. Tie this analysis to DL-17 and DL-40 when applicable. **[V]**

For HMDA, use the corrected Closing Disclosure when the applicable reporting rule calls for it: total loan costs from § 1026.38(f)(4), borrower-paid origination charges from (f)(1), discount points from the points line, lender credits from (h)(3) as a positive magnitude, and interest rate from the applicable disclosed rate. The actual prepayment penalty term is in months, not the displayed ending year. Keep blank, not applicable and eligible partial-exemption values distinct. A denied application may have no applicable rate; an approved but not accepted application can have a rate without a Closing Disclosure. Do not infer the full exclusion rules from this mapping. **[V in part]**


**Revision 5 evidence boundary.** Supported electronic delivery is scoped to the application, recipient and disclosure. Required statements and consent precede the send; a material change needs the revised statement and renewed confirmation. A send is not proof of actual receipt. A supported rate-lock tolerance revision uses the exact retained disclosure values, including a decrease in points or increase in lender credits; other change bases remain review. [Electronic delivery limits](./issues/audit-esign-delivery-evidence.md); [TRID limits](./issues/s18-trid-transfer-boundaries.md).

### 9. Record retention (082)

The period for a record is the longest that applies to it. A legal hold suspends disposal.

The optional MLA safe-harbor method requires timely creation and subsequent maintenance of the transaction-specific information obtained. Section 232.5(b)(3) does not give a numeric retention term. Preserve the response and event links without assigning a disposal date from that provision. [32 CFR 232.5](https://www.ecfr.gov/current/title-32/subtitle-A/chapter-I/subchapter-M/part-232/section-232.5).

| Record | Minimum period | Runs from | Source |
|---|---|---|---|
| Application, monitoring information, evaluation records, notice of action, statement of reasons (consumer credit) | 25 months | Date of notification of action or incompleteness | § 1002.12(b)(1) **[V]** |
| Same, business credit | 12 months | Same | § 1002.12(b)(1) **[V]** |
| Same, business with revenue over $1 million | 60 days; 12 months if the applicant asks in writing within that time for the reasons or for retention | Notification of action taken | § 1002.12(b)(5) **[V]** |
| Any of the above under investigation or enforcement notice | Until final disposition | | § 1002.12(b)(4) **[V]** |
| Evidence of compliance with Loan Estimate and Closing Disclosure rules | 3 years | Later of consummation, date disclosure was due, or date action was required | § 1026.25(c)(1)(i) **[V]** |
| Closing Disclosure and related documents | 5 years | Consummation | § 1026.25(c)(1)(ii) **[V]** |
| Ability-to-repay and QM compliance evidence | 3 years | Consummation | § 1026.25(c)(3) **[V]** |
| Other Regulation Z compliance evidence | 2 years | Date disclosure was due or action was required | § 1026.25(a) **[V]** |
| Annual loan/application register | 3 years | Submission | § 1003.5(a)(1)(i) **[V]** |
| Standard Flood Hazard Determination Form | While the institution owns the loan | | § 614.4940(b) **[V]** |
| Record of receipt of flood notice | While the institution owns the loan | | § 614.4955(d) **[V]** |
| Credit review committee file: requests, minutes, dispositions | Complete file maintained; period **[P]** | | § 617.7315 **[V]** |
| Appraisal exemption documentation; underwriting-standard compliance or compensating factors | Life of loan plus institution policy **[P]** | | § 614.4260(c), § 614.4150(i) **[V]** |
| Origination snapshot, YBS evidence, CECL inputs | Life of loan plus institution policy **[P]** | | Supports 103, 197 |

- **RR-1.** Each `DOCUMENT` and `COMMUNICATION` carries a `retention_class`; the disposal date is computed, not typed.
- **RR-2.** Withdrawn, denied and incomplete applications are retained on the same schedule as originated ones. Disposal of declined applications must not run ahead of DL-19 and any open review.

Readings that the build uses (added in revision 1). Counsel sets the final periods (OI-14).

- The minimum periods of the table apply to application and decision records. The institution default of 7 years (OI-14) is not applied. Counsel must say if the default replaces the minimum.
- For appraisal records the longer period applies: the parameter `retention_policy_years_after_payoff` (7 years) and not "life of loan plus 3 years".
- The loan classes (flood form, flood notice receipt, appraisal exemption, origination snapshot) apply only after EV-16. A record of an application that never became a loan keeps its ECOA class only.
- The `DOCUMENT` entity has no application attribute. The application of a document is the application of the first event that cites it in `evidence_document_ids`. A document that no event cites has no application and is kept (no disposal date).
- A record that no class of the table holds, for example a disclosure under 12 CFR part 615, 617 or 626, is kept and has no disposal date until the institution sets a class and a period (revision 3). **[P: owner decision 2026-12-08; counsel to confirm]**


A supported seller or lessor written flood assurance uses the existing while-owned class. This does not establish another record's period or the completion of later servicing duties. [Flood evidence limits](./issues/audit-fzd-transfer-boundaries.md).

### 10. Control requirements (198–215)

| ID | Requirement | Test |
|---|---|---|
| IC-1 | Every decision references a delegation row valid for the approver, exposure, risk rating and exception status at the decision time | Query decisions without a decider and matching delegation: zero rows, including seeded decisions. Load the decision event and record a decider and valid delegation for the seeded decision **[P: owner decision 2026-12-09; counsel to confirm]** |
| IC-2 | Incompatible duties are enforced by the system: enter facts versus approve; order valuation versus decide; authorize versus release disbursement; change payee versus release | Attempt each pair with one user: blocked, or a compensating-control record is required. Exception: a compensating control never lets one user both authorize and release the same disbursement (G-06); that pair is always blocked |
| IC-3 | Three-way term reconciliation: approved terms, executed documents, booked loan. Differences block G-05 or G-07 | Seed a one-basis-point rate difference: booking blocked |
| IC-4 | Every attribute on a regulatory report traces to fact versions through a determination | Pick any register or YBS value: lineage resolves to source documents. Reading (revision 2): a direct copy of a fact shows the fact version, with no synthetic determination. A calculated field stores all its inputs. A locked register row keeps the fact, parameter and determination version IDs that built it; a lookup of current facts can give a different answer. YBS reads the booking snapshot. **[P: owner decision 2026-12-09; counsel to confirm]** |
| IC-5 | Interfaces carry record counts and control totals; mismatches hold the batch | Drop one record in transit: batch held |
| IC-6 | Overrides and exceptions are reported to the board at the frequency policy sets (§ 614.4150(e)) | Report reproduces from records |
| IC-7 | Parameter changes (Section 1) are dual-approved, effective-dated and logged | Change a threshold: prior determinations keep their original parameter version |

### 11. Acceptance tests

Dates assume offices open Monday to Friday and no federal holiday in the window. 2027-03-01 is a Monday.

| ID | Given | When | Then |
|---|---|---|---|
| AT-01 | Consumer rural home loan; five TRID elements on file | The sixth is received Mon 2027-03-01 | DL-01 due Thu 2027-03-04 |
| AT-02 | Loan Estimate mailed Thu 2027-03-04 | Dates are computed | Presumed received Mon 2027-03-08 (Fri, Sat, Mon). Earliest consummation under DL-02 is Fri 2027-03-12 |
| AT-03 | Closing Disclosure hand-delivered Tue 2027-03-09 | Closing is scheduled | Earliest consummation under DL-05 is Fri 2027-03-12. Mailed the same day instead: presumed received Fri 2027-03-12, earliest consummation Tue 2027-03-16 |
| AT-04 | Closing Disclosure received; APR later becomes inaccurate under § 1026.22 | Corrected disclosure is received Thu 2027-03-11 | Earliest consummation moves to Mon 2027-03-15 (Fri, Sat, Mon) |
| AT-05 | Application complete 2027-03-01 | No decision recorded | DL-08 due 2027-03-31; warning raised at the configured lead |
| AT-06 | Agricultural operating loan to an LLC | AR-03 and AR-09 run | Reg Z exempt; EIR disclosure required; no Loan Estimate tasks exist; G-05 requires N-04 |
| AT-07 | Agricultural real estate loan with a first lien that includes the farmhouse | AR-07 runs | Appraisal-copy rule applies; N-03 due on the third business day; monitoring information is not requested unless the credit is primarily to purchase or refinance that dwelling as a principal residence |
| AT-08 | First-lien, conforming, principal-dwelling consumer loan; APOR 6.550 on the rate-set date | APR is 8.050 | `rate_spread` 1.500: HPML. At APR 8.049: not HPML |
| AT-09 | HPML purchase; seller acquired 85 days before the consumer's contract for $200,000 | Contract price is $220,001 | Second appraisal required. At $220,000: not required |
| AT-10 | Individual signer born 1991-06-15 | Loan transaction date 2027-06-14 | Young = true (age 35). On 2027-06-15: false (age 36) |
| AT-11 | Two primary obligors with gross cash farm income of $200,000 and $160,000; guarantor with $900,000 | AR-14 runs | Small = false ($360,000). Guarantor ignored |
| AT-12 | Lending limit base $200,000,000; borrower total including attributed loans $27,500,000 | New commitment of $3,000,000 requested | Blocked: $30,500,000 exceeds $30,000,000. A $2,500,000 commitment passes |
| AT-13 | Borrower A owns 30% of voting stock of B and A's employee is B's chief financial officer | AR-15 runs for A | B's loans are attributed to A |
| AT-14 | Real estate transaction value $250,000 | AR-13 runs | Valuation suffices. At $250,000.01: licensed or certified appraiser. At $1,000,000.01: certified. The thresholds hold when the loan depends on the rental of real estate, or when no business-loan exemption applies; a business loan of $1,000,000 or less that does not depend on real estate is exempt (AR-13) |
| AT-15 | Building in an SFHA; community participates; loan $400,000; NFIP maximum for the property type from the parameter table | AR-16 runs | Designated loan; coverage at least the lesser of $400,000 and the NFIP maximum; G-05 blocked until the policy and N-06 receipt are on file |
| AT-16 | Denial notice received by applicant 2027-04-05 | Written review request arrives 2027-05-05 | Timely. On 2027-05-06: out of time; logged; no committee task |
| AT-17 | Committee meets 2027-06-01 | Schedules are computed | Meeting notice due by 2027-05-17; decision due by 2027-07-01 |
| AT-18 | Construction loan of $450,000 for a commercial facility, made 2026 | AR-19 runs | Not HVCRE (under $500,000). At $2,000,000 with "as completed" value $4,000,000 and $500,000 contributed: HVCRE, 150%. With $600,000 contributed before first advance, LTV within limit and retention clause: excluded |
| AT-19 | Final action on a reportable application on 2027-02-10 | Quarter closes | Register row due 2027-04-30 |
| AT-20 | A purpose allocation with an existing analysis changes so that consumer use is now primary | F-4 fires | AR-01 is indeterminate and a named person gets a task. After valid affirmation or replacement, downstream rules rerun; an applicable DL-01 uses the original EV-03 time |
| AT-21 | TRID loan; Loan Estimate not yet received by the consumer | A user tries to charge an appraisal fee | Blocked by G-01. A credit report fee is allowed |
| AT-22 | An underwriter opens the decision screen | The application has monitoring information | None of it is visible or retrievable; the access attempt by a non-compliance role is logged |
| AT-23 | HPML purchase, known spread, missing seller facts | AR-05 runs | HPML shown; second appraisal pending; escrow and first appraisal separately decided; G-05 blocked |
| AT-24 | HPML exempt from § 1026.35(c), or a refinance | AR-05 runs | Appraisal exemption does not change HPML; refinance does not wait for seller facts; Regulation B remains separate |
| AT-25 | Two applicants, only later statement of intent | Offer is attempted | G-03 blocks; approved exception preserves history but does not establish contemporaneous intent or cure a statutory defect |
| AT-26 | Recorded denial in quarter conflicts with inquiry state; another final action has no AR-08 | Lock requested | Refuse and identify each conflict and missing determination |
| AT-27 | Consumer home loan, no business exemption asserted, no repayment source | AR-13 runs | Evaluation type does not wait for that source; other independent requirements apply |
| AT-28 | Existing purpose analysis followed by allocation edit | AR-01 runs | Indeterminate and named task until valid affirmation or replacement |
| AT-29 | Denied application, no extension, with DL-28 missed before denial and no commitment | Deadlines run | Preserve missed history; future extension duties are not applicable; reversal reassesses triggers and dates |
| AT-30 | Association policy excepted but inadequate; separate required borrower policy | AR-16 runs | Escrow the borrower policy; do not turn off the loan escrow result |
| AT-31 | Current exception under § 614.4935(a)(2) may cease during the loan term | N-06 is provided | N-07 is due with N-06 using conditional language under § 614.4935(b) |
| AT-32 | Consumer rural-home loan to verified non-farmer; another consumer loan to a possible eligible farmer | AR-14 runs | First is not applicable; second is not excluded by purpose and remains indeterminate until classified |
| AT-33 | Seeded decision without a decider or matching delegation | IC-1 runs | Control fails; a valid decider and delegation are required |
| AT-34 | List sent but no receipt; then receipt and selection but no contract | DL-23 runs | Send does not start the clock; receipt starts it; selection does not meet it; evidenced contract does |
| AT-35 | Two simultaneous loans with principal weights 1:3 share eligible stock of 1,000 and charges of 500; a third loan closes separately | AR-09 runs | Record policy and group; shares reconcile to 1,000 and 500 and follow OI-06; third loan is not grouped |
| AT-36 | A met DL-26 for one structure; a new structure becomes collateral | Duties run and prior act is presented | New duty opens and prior act does not meet it; an act naming the new duty can meet it |
| AT-37 | A locked HMDA row was built from identified fact, parameter and determination versions | Current facts later change | Locked row retains the original version IDs |
| AT-38 | Each of DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-31 and DL-32 has a matching duty | Matching completion act with evidence is recorded | Only that duty is met; DL-07a requires refund and corrected disclosure, and valuation duties require every completed copy |
| AT-39 | Key-factor denial reason, analyst narrative and received credit report | Decision evidence is recorded | Reason has HMDA code and sample wording; narrative source is its author; report receipt event identifies the report |
| AT-40 | Securing dwelling on real property with unknown primary agricultural use; FCA agricultural_land is true | AR-08 runs | The HMDA use fact remains unknown; the HVCRE fact does not establish it |
| AT-41 | Qualifying individual and a required spouse guarantee. Separate examples with an applicant-offered additional party, a lawful security-only signature, and a qualifying business with a permitted officer guarantee. | Assess the signature basis | Refuse the impermissible requirement. Preserve the independently supported permitted actions. A security-only signature is not personal liability and a business guarantor does not make a spouse a required guarantor. |
| AT-42 | A guarantees $500,000 of B's $2,000,000 exposure. Separate cases have documented same-terms underwriting, an independent control basis, or incomplete exception proof. | Evaluate A's lending limit | Attribute $500,000 when only the confirmed guarantee links the exposures. Without that basis, attribute only when a separate basis is established. Missing proof does not prove an exception. Evaluate a documented qualifying federal exclusion and a failed exclusion separately. |
| AT-43 | A previously classified $2 million commercial HVCRE facility, with completion and property income evidence under dated permanent-financing criteria. Separate cases omit one finding, use another property's evidence or omit approval. | Run AR-19 before and after the authorized act | No reclassification on eligibility alone or insufficient evidence. Both proven findings and authorized action record EV-20 and retain the original 150% result. The new class ends that risk-weight basis. Compute the new weight only with a supported exposure rule. Verify the initial 2025-01-01 and $500,000 inclusive boundaries separately. |
| AT-44 | The same request has an assigned officer and two actual originators. Evidence establishes a primary originator on the final action date. Separate cases omit the office or prove no ID assignment and no requirement. | Attempt an offer, then construct the covered register row | Missing or inconsistent office blocks only the offer. The row holds the primary originator's actual ID after reassignment. Documented lack of ID and obligation supports `NA`; missing proof does not. A purely clerical participant is not substituted. |
| AT-45 | Booked principal of $100,000 and $200,000 in separate documented classes and $50,000 with no supported class. A new business request lacks activity. | Read the class report and attempt the new offer | Report $350,000 total with the two class amounts and $50,000 unclassified. Block the incomplete business offer by name, but not intake or authorized denial. Do not invent an industry or commodity. |
| AT-46 | A scoped borrower and facility assessment, authority through grade 11, independent UCS evidence that differs from the nominal map, and no established LGD tier. | Record decision grades and review the evidence | Grades 9 to 14 give the stated nominal classes. Grade 11 is within the grade limit, grade 12 exceeds it, and grade 15 is not a value. Actual supported UCS remains distinct. LGD stays unknown and no numeric historical rating is translated. The scope, author and evidence remain traceable. |

| AT-47 | Same consumer purchase with 10 and 30 acres; separate mixed-purpose entity applicant and stale purpose analysis | Run AR-20 | Acreage alone changes nothing; current purpose, not entity form, controls; stale material analysis is indeterminate. |
| AT-48 | First-user title transfer financed by a 12-month construction loan; separate bridge, construction with unknown builder, and cooperative-unit cases | Run AR-20 | First-user exception is assessed even without conversion; bridge and cooperative unit use their own proof; unresolved facts do not become exemption. |
| AT-49 | Integrated-disclosure loan and separately fully supported §1026.3(h) loan; third loan missing one assistance criterion | Assess coverage and routes | The first two retain other RESPA duties while named X provisions do not apply; the third does not obtain an assumed partial exemption. |
| AT-50 | Monday sufficient information, correct recipient/source; Friday case; denial before vs after list deadline | Project DL-35 | Under a proven Monday–Friday open-office policy, Thursday and Wednesday due dates; early denial can excuse, later denial retains missed history; a fictional list cannot prove legal delivery. |
| AT-51 | Two distinct referrals and persons; separate required-use and GFE-alternative evidence | Assess N-18/DL-39 | Each referral needs its own supported disclosure and timing; a Loan Estimate alone is not a substitute. |
| AT-52 | $2,400 tax and $1,200 insurance annual disbursements, conditional escrow established at settlement | Assess §1024.17 and N-19 | Monthly estimated payments $300 before cushion; cushion no greater than $600 subject to lower limit; initial statement at settlement or within 45 calendar days; actual content and delivery need proof. |
| AT-53 | Same collateral in two requests, one missing an actual lien or lender source; separate assumption, conversion, secondary transfer and vacant-build scenarios | Run AR-20 | Scope and timing evidence remain request-specific; unknown is review; no assumption or exemption is fabricated from a missing fact. |

| AT-54 | Two consumers, one covered; unknown and later status change | Assess AR-21 | Scope and historical results remain request/person specific; unknown is review. |
| AT-55 | Qualifying check 30 vs 31 days before application; firm offer response 60 vs 61 days; later processing | Assess check | Evaluate the actual timing route and retained source; no blanket validity period or fabricated safe harbor. |
| AT-56 | Purchased car secured by itself, different car, and unrelated cash-out; secured cooperative | Assess AR-21 | Only supported same-property purchase exemption applies; covered dwelling exception does not depend on real-property attachment. |
| AT-57 | Supported closed-end MAPR 36.000 vs 36.001 percent; unrounded 36.0004 displayed as 36.000 | Assess MAPR | Equality passes, higher values fail; display rounding does not create a pass. |
| AT-58 | Arbitration, prepayment and account access; qualifying direct debit versus unauthorized access | Assess terms | Each restriction and exception has its own evidence; unknown is review. |
| AT-59 | Written and oral before/equal/after obligation; compliant toll-free number, no call, distinct recipients | Assess N-20 | Retainable delivery and valid oral route must be timely and recipient-specific; toll-free route does not require a completed call. |
| AT-60 | No-balance open-end cycle and participation fees $100/$100.01 annually | Assess applicable cycle rule | No synthetic zero MAPR; apply the statutory participation-fee test and its separate card exception. |

| AT-61 | Zero-tolerance excesses $30, $25, $25, $15; group baseline $1,000 and actual $1,190 | Compute excess at settlement | Zero excess $95, group excess $90, total $185. DL-07a remains open until both qualifying refund and corrected disclosure delivery or mailing evidence exist. |
| AT-62 | Group baseline $1,000 includes $100 for a service not obtained; actual $1,000 | Compare group | Baseline $900, limit $990, excess $10. A separate group at $1,100 against $1,000 has no excess; $1,100.01 has $0.01 excess. |
| AT-63 | Two qualifying changed circumstances increase the group by 5% then 6%; separate unrelated fee | Assess timely revision | The combined 11% can authorize a group reset; the unrelated fee retains its baseline. |
| AT-64 | Principal and interest $2,000.49; mortgage insurance $164.49; no escrow | Print projected payment | Insurance prints $164; add $2,000.49 and $164 and print total $2,164. Keep exact evidence and the non-rounded estimate separately. |
| AT-65 | Non-rounded estimate $12,500.35; final $12,500.35, then $12,500.36 | Compare standard and alternative tables | Equal is NO; the one-cent difference is YES even if rounded displays match. Use only narratives required for each row. |
| AT-66 | $5,000 advance, 24 monthly payments total: 23 of $230 and a final payment of $280 | Calculate APR | Appendix J example APR 10.50%; an odd final payment alone retains the 1/8 point accuracy tolerance. |
| AT-67 | Advances of $20,000 on 1979-04-10, 1979-06-12 and 1979-09-18; 240 monthly payments of $612.36 from 1979-12-10 | Calculate Appendix J APR | 10.25%; use linear fractional-period factors. |
| AT-68 | 30-year $100,000 loan with no prepaid finance charge, 9% for year one, annual adjustments and 12% for the remaining 29 years; second case has a two-point periodic cap | Calculate variable rate disclosures | Without cap APR 11.63% and finance charge $266,463.32; with cap APR 11.53% and finance charge $265,234.76. |
| AT-69 | Appendix E schedule: $1,560 annual disbursements, $130 monthly, lowest trial balance -$780, one-sixth cushion | Calculate escrow | Base deposit $780, cushion $260 and aggregate deposit $1,040. A lower permitted cushion reduces the deposit. |
| AT-70 | A fee change makes the disclosed APR inaccurate under § 1026.22; separate mortgage case remains accurate under a special rule | Assess DL-06 | First case requires corrected disclosure and new wait; second does not restart solely on the numerical difference. |
| AT-71 | Written list applies; application on Monday, offices open Monday to Friday | Assess DL-03 | Delivery or mailing due Thursday and no later than seven specific business days before consummation as applicable; list is separate and is not a closing gate. |
| AT-72 | Principal $2,500 and $40 prepaid finance charge paid at closing; separate $2,540 note includes that $40 | Compute amount financed | $2,460 for the first and $2,500 for the second; do not treat closing odd-days interest as a first payment. |

| AT-73 | Purchase: price $300,000, loan $240,000, borrower closing costs $9,950 including $450 paid before closing, lender credit $250, deposit $10,000, seller credit $2,000 and borrower tax adjustment $300 | Calculate standard cash to close | Total costs $9,700, costs paid before closing -$450, down payment $60,000 and cash to close $57,550 from borrower. |
| AT-74 | Refinance: loan $200,000, costs $6,000 including $400 paid before closing, payoffs $180,000 | Calculate alternative cash to close | Cash to close is $14,400 to the consumer and financed costs are $5,600. The alternative table uses positive amounts for money to the consumer. Other unchecked disclosure readings remain in `t01-trid-unverified`. |
| AT-75 | Regular loan with disclosed APR 7.00%; actual APR 7.125%, then 7.15%; separate mortgage case with a $75 omitted finance charge | Assess accuracy and DL-06 | The first is within the 1/8-point boundary; the second is outside it subject to applicable mortgage rules. The $75 omission can leave the APR accurate under the mortgage finance-charge rule even outside 1/8 point. |

| AT-76 | Estimated lender credits $750; actual credits $500. Separate case: $750 credit for an appraisal falls to $700 when its fee falls by $50 | Test credit shortfall | Increased charge and excess $250 in the first case; excess $50 in the second. Credit amounts and derived excess follow comment 19(e)(3)(i)-5. |
| AT-77 | Shopping permitted for unaffiliated required service; consumer chooses a provider off the delivered written list. Separate cases: no list, and a creditor or affiliate provider. | Classify tolerance | Off-list consumer selection is no-limit subject to a bona fide estimate on the best information reasonably available. Missing list makes the unaffiliated charge a ten-percent group charge and separately violates DL-03; creditor or affiliate charge is zero-tolerance unless a no-limit exception applies. The inferred removal of both estimate and actual from the group is **[U]**. |
| AT-78 | Recording fee $100 paid at consummation; actual recording fee $70 and $30 refunded after recording. Separate group estimate $1,000 includes $300 settlement agent; actual agent $380 and other group charges $700. | Determine consumer-paid amount and group excess | Recording charge paid is $70. The separate group actual is $1,080 against a $1,100 limit, so excess is zero. The combined amounts are derived from comments 19(e)(3)(i)-2 and 19(e)(3)(ii)-2.i. |
| AT-79 | Affiliate appraisal estimated $200; qualifying changed circumstance increases it to $400, actual $400. Sufficient information arrives Monday, offices open Monday to Friday; the revised estimate is timely in one case and late in another. | Set baseline and compare | Timely authorized revision resets the affected baseline to $400 and excess is zero. Late revision does not reset it; baseline $200 and excess $200. The revised estimate is due Thursday, subject also to the receipt and Closing Disclosure cutoffs. |
| AT-80 | Group title fee estimated $400, actual $500; a changed circumstance raises the whole group by only 5%, and a revision shows $500 | Determine baseline | The group threshold is not met; compare $500 with $400 within the original group aggregate. Do not treat this individual increase as a group excess by itself. |

| AT-81 | Fixed $180,000, 30 years, 6.5%; annual tax $2,400 and insurance $1,200; monthly car $350, student debt $150, income $6,000; no simultaneous loan | Calculate ATR measures | P&I $1,137.72; obligations $300; debt $1,937.72; DTI 32.30%; residual $4,062.28. These do not decide ability. |
| AT-82 | $200,000, 30 years, 6% for five years, then index 4.5% plus 3% | Calculate general ATR payment | Fully indexed rate 7.5%; payment $1,398, not $1,199. |
| AT-83 | 2026 note $137,958, total loan amount $135,000, fees $4,100 | Test QM fees | Tier A limit $4,050; fails. At note $137,957, tier B limit $4,139; passes. |
| AT-84 | Note $140,000; applicable year established as 2027 | Test QM fees | Tier B limit $4,296; use review if year selection is unresolved. |
| AT-85 | First-lien portfolio QM, APOR 6.50%, APR 9.99% then 10.00% | Determine presumption | Spread 3.49 gives safe harbor; 3.50 gives rebuttable presumption. HPML is separate. |
| AT-86 | Creditor assets $2.6 billion on 2024-12-31 and $2.9 billion on 2025-12-31; 2026 consummation; application March 15 then April 1 | Test assets | March uses permitted 2024 lookback and passes; April uses 2025 assets and fails. |
| AT-87 | 2,000 then 2,001 qualifying transferred or committed first liens in applicable year | Test creditor count | 2,000 passes; 2,001 fails. Retained loans are excluded. |
| AT-88 | Balloon, 31-year or interest-only portfolio loan | Test QM product | Each fails (e)(5); assess general ATR separately. |
| AT-89 | Withdrawal before credit decision after DTI calculation | Map HMDA DTI | Not applicable. |
| AT-90 | ATR-exempt transaction without an independently supported QM finding | Assess HPML appraisal exemption | ATR exemption alone does not establish QM exemption; review unmodeled criteria. |
| AT-91 | Employment income relied on, oral verification documented; application debt absent from report | Verify ATR factors | Recorded oral verification is permitted; the stated debt need not be independently verified. Underwriter must still make the conclusion. |
| AT-92 | $200,000 over 30 years. Initial rate 5% for three years. Annual adjustment cap: two percentage points. Lifetime maximum rate: 9%. | Determine portfolio QM payment | Maximum rate in the first five years after the first regular payment due date is 9%. Monthly principal and interest rounds to $1,609 over the full term, or $1,564 on the $188,218 balance over the remaining 312 months when the maximum rate first applies. Retain the actual calculation and add mortgage-related obligations. |
| AT-93 | An otherwise eligible loan has a forward acquisition commitment at consummation to an investor that does not meet the small-creditor test. | Determine portfolio QM | The loan is not a portfolio QM under (e)(5). Assess general ATR independently. |
| AT-94 | A construction phase starts with a 12-month term, renewable for another 12 months. A separate agricultural-purpose loan is secured by a farmhouse. | Determine ATR scope | The qualifying construction phase is exempt from (c) through (f). Determine scope again for permanent financing. The agricultural-purpose loan is out of scope. |

### 12. Traceability

| Part I IDs | Defined in | Rules | Deadlines and gates |
|---|---|---|---|
| 001–007 | 3.1, 3.2, 3.3 | AR-10, AR-15 | G-03 |
| 008–011 | 3.4 | AR-01, AR-03, AR-08, AR-19 | |
| 012–016 | 3.5 | AR-02, AR-13, AR-16 | DL-13, DL-14 |
| 017–020 | 3.6 | AR-06, AR-11, AR-14, AR-17 | |
| 021–023 | 3.3, 3.10, 3.11, 6 | AR-06 | DL-08 to DL-12, G-04 |
| 024–027 | 3.4, 3.7 | AR-05, AR-09 | DL-24 |
| 028–030 | 3.9, 3.10, 3.11, 0.4 | All | IC-1, IC-4 |
| 031–055 | 3.4 to 3.7, 3.11 | AR-01 to AR-05, AR-13, AR-15 | G-03, G-05 |
| 056–070 | 6.2, 7 | AR-04, AR-05, AR-07 | DL-01 to DL-17 |
| 071, 091–094 | 3.7, 8 | AR-09 | DL-18 to DL-25 |
| 072–075 | 3.12 | AR-16, AR-05 | DL-17, DL-26 to DL-29 |
| 076 | 3.6 | AR-18 | DL-30 |
| 077–078 | 3.7 (`tolerance_bucket`, `estimate_history`) | | DL-07a, DL-07b |
| 079 | 6.1 (`UnderReview`), 8 | | DL-19 to DL-23 |
| 080–082 | 9 | AR-08 | DL-31, DL-32, G-08 |
| 083–090 | 3.1, 3.2, 3.6 | AR-10, AR-11, AR-12 | DL-33 |
| 095–104 | 3.1, 3.2, 3.3, 3.6 | AR-14 | G-07 |
| 105–127 | 3.8, 3.3, 3.5 | AR-07, AR-08 | DL-31, G-08 |
| 128–136 | 3.5, 3.7 | AR-05 | DL-15 to DL-17 |
| 137–150 | 3.4, 3.5, 3.6 | AR-19 | G-06 |
| 151–165 | 3.12 | AR-16 | DL-26 to DL-29 |
| 166–175 | 3.1, 3.6 | AR-17, AR-18 | G-03, DL-30 |
| 176–182 | 3.1 (`tax_classification`) | Not specified (see Part I's FATCA caveat) | |
| 183–197 | 3.13 | OI-11 | G-07 |
| 198–215 | 3.11, 3.13, 10 | | G-03, G-06, G-07, IC-1 to IC-7 |
| 216–225 | 3.13 | AR-19, OI-11 | G-07 |
| 226–232 | 3.4, 5, 7.2, 7.5, 8 | AR-20 | DL-35 to DL-40; N-14 to N-19 |

## Part III: Questions for counsel and compliance

Reading the regulations settles most of the design. It does not settle these. Each is a question only the institution's counsel or compliance officer can answer, either because the rule turns on the institution's own facts, because the rule hands the choice to the institution, or because this draft did not check the text.

Until a question is answered, the specification uses the stated working assumption, chosen to be the more restrictive reading. The **Blocks** column says what cannot be built or signed off without the answer.

Regulation X remains in force in the source note. Origination and the Military Lending Act are in scope for bounded demonstration paths **[P: owner decision 2026-12-09; counsel to confirm]**. Servicing remains outside this origination step: §1024.30(b) provides a qualified-lender exemption from §§1024.38–.41 subject to the stated exception; do not extend it to all RESPA provisions. Reverse-mortgage-only servicing disclosures and Regulation Z booklet duties are not new X deadlines in this step.

### Questions of legal interpretation

| ID | Question for counsel | Why it matters | Working assumption | Blocks |
|---|---|---|---|---|
| OI-01 | Is this institution a "financial institution" under Regulation C § 1003.2(g), and for which credit forms? It is not a bank, savings association or credit union, so the answer turns on the "for-profit mortgage-lending institution" test and the 25-loan and 200-line volume thresholds | Turns the entire HMDA branch on or off: requirements 105–120, rule AR-08, deadlines DL-31 and DL-32, gate G-08 | Build the HMDA data and register; switch on by configuration | HMDA go-live scope |
| OI-04 | Which business-day definition governs the 3-business-day periods in Regulation B § 1002.14 and Regulation Z § 1026.35(c)? | Changes computed dates for appraisal notices and copies whenever a Saturday or an office closure falls in the window | Compute both ways and use the stricter date (CAL-3) | Sign-off of DL-13 to DL-16 |
| OI-07 | What analysis establishes the "primary purpose" of a mixed-use loan (for example, a farm purchase that includes the family home), and who signs it? | Rule AR-01 feeds Regulation Z coverage, TRID, HPML, HMDA, the FCA disclosure and the Regulation B notice regime. One wrong answer misclassifies the loan under all of them | Majority of proceeds, with a named person recording the conclusion and reasons | Sign-off of AR-01 |
| OI-08 | Confirm the institution underwriting policy, evidence and applicable QM criteria under § 1026.43. | ATR and QM require transaction-specific evidence; AR-05 reads the supported QM result. | Apply AR-22 and require review for unsupported criteria. | Consumer mortgage underwriting sign-off |
| OI-12 | Is an approval for less than the amount requested an "adverse credit decision" carrying notice and review rights under § 617.7300, and a counteroffer under Regulation B? | Decides whether reduced approvals generate notice N-01 and open the 30-day review window | Yes, unless the applicant asked for the lower amount (WF-3) | Notice generation rules |
| OI-05 | Is required flood coverage capped at the insurable value of the structure, and how is coverage allocated when one loan is secured by several structures? | The interagency Q&A addresses the cap and several buildings; allocation evidence and policy need review | Apply the loan-level cap and each building limit and insurable value | Sign-off of AR-16 |

Working answers adopted for the proof of concept (revision 1). Each is the answer of `docs/institution/decisions.md`, which gives the basis and the sources. No lawyer made them: adopted for the proof of concept; counsel to confirm. The "Working assumption" column above stays as the default of this specification. The question stays open.

- Answer to OI-01: the institution reports closed-end loans under HMDA. It does not report open-end lines.
- Answer to OI-04: the general business day (Monday to Friday, without observed federal holidays and office closures). Saturday does not count. This is the BD-G of section 7.1.
- Answer to OI-05: required flood coverage is capped at insurable value. With several buildings, compute each, add, and cap the total at the loan balance. Count each building once across links and assess each allocation.
- Answer to OI-07: record the four factors of Regulation Z comment 3(a)-3, the written statement of purpose and the homestead share of value.
- Answer to OI-08: the institution intends to hold qualifying consumer loans as small-creditor portfolio qualified mortgages. Assess each transaction under AR-22; use documented non-QM ATR where applicable. **[P: owner decision 2026-12-09; counsel to confirm]**
- Answer to OI-12: yes on both: a reduced approval is an adverse credit decision and a counteroffer. One combined notice.

### Facts about the institution

| ID | Question for compliance | Why it matters | Working assumption | Blocks |
|---|---|---|---|---|
| OI-02 | Does the institution qualify, in a given year, for the small-creditor exemption from HPML escrow accounts in § 1026.35(b)(2)(iii)? | Decides whether first-lien HPMLs need an escrow account before consummation | Not exempt: escrow required | Escrow build scope |
| OI-13 | Is the Farm Credit Administration the correct agency to name in the ECOA notice for this institution's charter type? Regulation B Appendix A names FCA for Federal Land Banks, Federal Land Bank Associations, Federal Intermediate Credit Banks and Production Credit Associations; it does not list agricultural credit associations by name | The agency name and address print on every adverse action notice | Name FCA at the Appendix A address | Notice template N-01 |

Working answers adopted for the proof of concept (revision 1). No lawyer made them: adopted for the proof of concept; counsel and the compliance officer to confirm. The question stays open.

- Answer to OI-02: the fictional institution is exempt for 2026. It meets the four conditions of § 1026.35(b)(2)(iii). The 2027 asset threshold was not published on 2026-12-04; add it when the CFPB publishes it. Compliance must confirm rural or underserved status and that no escrow accounts are kept. This is not the default of the table.
- Answer to OI-13: the notice names the Farm Credit Administration at the Appendix A address. Two real System institutions publish the same block.

### Choices the regulations leave to the institution

These need a number or a method adopted by policy. The system cannot compute a deadline from the word "prompt."

| ID | Decision needed | Source of the discretion | Blocks |
|---|---|---|---|
| OI-03a | How many days is "prompt" written notice of a credit decision? | § 617.7300 | DL-18 |
| OI-03b | How many days before closing is a "reasonable time" for the flood hazard notice? | § 614.4955(c) | DL-27 |
| OI-03c | How many days is a "reasonable time" to notify a business applicant with revenue over $1 million? | § 1002.9(a)(3)(ii) | DL-12 |
| OI-03d | How long does an applicant get to supply missing information after a notice of incompleteness? | § 1002.9(c)(2) | DL-09a |
| OI-06 | How are the cost of borrower stock and loan origination charges allocated among several loans a borrower closes at the same time? | § 617.7125(c) requires a documented policy | Every effective interest rate calculation (AR-09) |
| OI-14 | How long are the credit review committee file, appraisal-exemption documentation, underwriting-standard documentation and the origination snapshot kept? | §§ 617.7315, 614.4260(c), 614.4150(i) state the duty, not a period | Retention schedule, section 9 |

Working answers adopted for the proof of concept (revision 1). Counsel and the compliance officer must set the final values.

- Answer to OI-03a: 30 CD after the application is complete.
- Answer to OI-03b: 10 CD. A shorter period needs a documented reason.
- Answer to OI-03c: 30 CD after the application is complete. One written notice path for all applicants.
- Answer to OI-03d: 30 CD from the date of the notice. The notice states a calendar date. No agency gives a number; counsel must set it.
- Answer to OI-06: pro rata by principal. A charge of one loan goes to that loan. No published example was found.
- Answer to OI-14: committee file 7 years after final disposition. Application and decision records: the floor of section 9, with a system default of 7 years. Appraisal records: life of loan plus 3 years. Origination snapshot: life of loan plus 7 years. Counsel must set the numbers; no published example was found for the 7-year figures.

### Items this draft did not check against the text

| ID | Item | What to do |
|---|---|---|
| OI-09 | Everything marked **[U]** in Part II: FCRA adverse action content (15 U.S.C. 1681m), the credit-score-disclosure exception in § 1022.74, HMDA numeric code values, the annually adjusted thresholds (conforming loan limit, HPML appraisal exemption amount, NFIP coverage limits), Loan Estimate and Closing Disclosure content, E-SIGN consent, the lending limit base definition in § 614.4351, and the exact wording of the YBS age and experience tests | Compliance confirms each against the current source before the related rule is signed off |
| OI-10 | Regimes this document set aside: OFAC screening, full SAFE Act registration and ongoing compliance, RESPA servicing (except the specified origination-related provisions), SCRA and state law | Counsel confirms which apply. Recording an assigned NMLSR identifier for a supported use (114) is not registration or external registry verification. |
| OI-11 | CECL (requirements 183–197) and Call Report (216–225) data dictionaries | Listed as attributes only. Needs the funding bank's and FCA's reporting specifications |

Working answers adopted for the proof of concept (revision 1) for OI-09, OI-10 and OI-11: the proof of concept builds the text of this specification as it is, with the annual figures of `docs/institution/decisions.md`. It builds none of the set-aside regimes (OI-10) and no CECL or Call Report report (OI-11). No research was done for these three. Later work adds bounded FIG mappings and irregular-period APR calculations. It does not cover every filing edit or cash-flow pattern. Unsupported cases remain in review. A draft register is not ready to file solely because it has mapped values.

Working answer added in revision 3 (`plans/archive/role-pilot/reference/decisions.md`, D-8; adopted for the proof of concept; counsel to confirm). The questions stay open.

- Historical answer to OI-10 (superseded in scope by owner decision D-17): the earlier pilot left out OFAC screening, SAFE Act and NMLS registration, RESPA, the Military Lending Act, the Servicemembers Civil Relief Act and state law. D-17 brings RESPA origination and the Military Lending Act into planned scope; it does not claim they are built.
- Answer to OI-11: it builds no CECL data, no Call Report and no loan servicing or general ledger function.

Working answer added on 2026-12-08 (owner decision, `docs/spec/issues/e05-hmda-lar-file.md`; adopted for the proof of concept; counsel to confirm). The question stays open.

- Answer to OI-09, for the HMDA register: the register keeps each field of the Filing Instructions Guide, with its code lists, and compliance checks the lists against the current guide (section 4). Until then the file is not ready to file.

## Scope limitations

I have deliberately not included state-specific lending laws, institution-specific policies, historical MRAs, funding-bank reporting specifications, or every other potentially applicable federal regime. I also have not exhaustively decomposed the FCA accounts-and-exposures data dictionary or the HMDA Filing Instructions Guide.

**Historical first-release scope (revision 2).** The table records the earlier scope choice. Later work builds bounded parts of several listed requirements, including 027, 028, 038, 041, 114, 119, 132 and 150. It does not establish all branches. The current list of deferred Part I IDs and reasons is `docs/spec/deferred.csv`. Issue files record narrower gaps within requirements that have some implementation.

| Group | Part I IDs | What a real system needs |
|---|---|---|
| Subledger-to-general-ledger reconciliation, Call Report and capital reporting | 215, 216, 218, 221, 223, 224, 225 | A general ledger feed and a Call Report extract. The feed carries record counts and control totals (IC-5, 213), the loan, balance and exposure attributes of 3.13, the Call Report category and the risk weight |
| CECL measurement, FATCA classification, HVCRE reclassification, borrower stock accounting | 150, 181, 182, 189, 191, 192, 193, 194, 209 | Loss models and segment ledgers (CECL); an external classification of account holders (FATCA); evidence of substantial completion and cash flow (HVCRE); a stock ledger |
| HMDA fields other than those of AR-08, and other origination fields | 027, 028, 038, 041, 106, 107, 110, 111, 113, 114, 116, 117, 118, 119, 120, 132 | Credit enhancements, branch and officer, debt-to-income ratio, classifications, the other HMDA fields and the escrow estimate |

Owner decision 2026-12-08: the HMDA register keeps each field of the Filing Instructions Guide (section 4). The HMDA fields of the row above are thus out of scope only for a first release that files no register. A register file is not ready to file until the fields are kept.

For lenders outside the Farm Credit System, an additional regime worth considering is ECOA Section 1071 small-business lending reporting. The CFPB's [May 1, 2026, final rule](https://www.consumerfinance.gov/rules-policy/final-rules/small-business-lending-under-the-equal-credit-opportunity-act-regulation-b-2026/) revised its requirements, excluded Farm Credit System lenders, and extended the initial compliance date to January 1, 2028. See the [CFPB rulemaking page](https://www.consumerfinance.gov/1071-rule/) for updates.

The ordering is architectural judgment, not a regulator-prescribed priority. The deadlines combine statutory deadlines and derived operational milestones; those would need to be explicitly distinguished in a production requirements specification. Lower priority in this list means less cross-regime reuse, not optional compliance.

---

**The result: 240 numbered requirements (001–232 and 240–247), 22 applicability rules, 45 named deadline IDs, 8 gates and 94 acceptance cases. The catalog has 38 entities. Notices N-01 to N-20 include two score notice descriptions outside the main notice table. The specification includes a retention schedule. Trace markers do not establish that every branch is implemented or legally verified.**

It still isn't exhaustive. The consumer-compliance, borrower-rights, eligibility, lending-limit, flood and HVCRE branches are specified from the regulation text. FCRA is partly checked. CECL, Call Report and FATCA remain at inventory level, and Part III lists what a lawyer has to decide. But it is a logical data model, a rules catalogue, a workflow design and a regression test suite a team could start building against.

And we still haven't had the project kickoff meeting.
