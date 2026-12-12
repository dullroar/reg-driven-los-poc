# Owner and counsel decisions for revision 4

Date: 2026-12-12. These are unresolved questions and implementation boundaries in the loan origination proof of concept. The sources and policy need review before real use. The options below are candidates, not legal conclusions. The second option keeps the present boundary; it does not authorize bypass of a duty. The issue IDs identify the evidence record. Some items need implementation work as well as a decision. Each issue and initial behavior preserves its original context. The disposition after the options records later work and controls where the history differs.

## a01-duty-transitions

**Issue and effect (as first recorded).** The sources do not define software statuses for every transition or establish that all earlier notices remain valid on reversal.

**Initial working behavior.** Keep an uncertain duty due. Preserve met and missed history and reassess actual triggers and evidence after reversal.

**Option 1: resolve and extend.** Owner and counsel should decide uncertain transitions and notice validity for each duty and case.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working reading and limits above. The owner and counsel must resolve the proposed change before extending the supported path.

## a01-fca-and-flood-scope

**Issue and effect (as first recorded).** Classification where the FCA business category is uncertain, other multi-property escrow combinations, and the independent property-income documentation duty need review. Effective regulation text also depends on the actual case date.

**Initial working behavior.** Do not grant an uncertain business exemption. Preserve each required policy basis and keep an uncertain escrow duty open. The source audit identifies the checked editions.

**Option 1: resolve and extend.** Counsel should resolve classification, documentation and multi-property cases and verify effective text for each case date.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working reading and limits above. The owner and counsel must resolve the proposed change before extending the supported path.

## a02-completion-and-recurrence

**Issue and effect (as first recorded).** The implementation does not yet establish the identity and evidence of each occurrence and completion. The precise evidence and recurrence rules need owner and counsel review.

**Initial working behavior.** Keep a duty open without matching evidence. A prior act cannot meet a new duty. Receipt and contract are distinct from a list send or selection.

**Option 1: resolve and extend.** Confirm the evidence and occurrence rules for each duty. Steps a12 and a14 implement the specified controls.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working reading and limits above. The owner and counsel must resolve the proposed change before extending the supported path.

## a02-ybs-classification

**Issue and effect (as first recorded).** The source audit does not establish every current filing-year exclusion or classification of a possible eligible farmer loan.

**Initial working behavior.** The verified non-farm rural-home demo case is not applicable. Unknown or possible eligible farmer cases remain indeterminate until resolved.

**Option 1: resolve and extend.** The owner and counsel should confirm classifications and the instructions for each filing year.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working reading and limits above. The owner and counsel must resolve the proposed change before extending the supported path.

## a03-prior-flood-proof

**Issue and effect (as first recorded).** The condition event can hold a note or document ID, but it does not identify
the credit request, property and transaction it proves. The flood record does
not separately verify the basis on the SFHDF and later applicable map changes.
The N-06 snapshot holds a property description, not a transaction identity.
The current record cannot establish all the conditions for prior-act reuse.

**Initial working behavior.** The prior occurrence stays in history. The new occurrence remains open for
review when the prior record cannot prove the current duty. A fresh act uses
the normal evidence path. The code does not treat a recent date, address or
plain event as proof of the missing facts.

**Option 1: resolve and extend.** Define typed, scoped evidence for the original SFHDF and its basis, the
applicable map update check, the transaction and the lender, and for the
borrower notice and receipt. Define how staff verify reuse for each kind of
transaction. Review against 42 USC 4104b(e), the interagency SFHDF Q&A 4,
and 12 CFR 614.4955.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. The checked SFHDF note supports the stated reuse conditions, but the current record cannot prove them for each transaction. Keep the new occurrence open when scoped proof is missing. Counsel must confirm the separate notice and receipt evidence before a reuse workflow is specified.

## a16-hmda-reporting-year-event-production

**Issue and effect (as first recorded).** The demo can assess the annual deadline from an existing event and record evidence of an external submission for its exact reporting year. No public operation or daily job currently creates the year-end trigger. Recording an external submission does not itself say that a DL-32 row was created, and does not send a filing.

**Initial working behavior.** The checkpoint tests recorded submission evidence over ordinary and weekend deadlines without modeling a live filing or assigning a year-end event to an arbitrary application.

**Option 1: resolve and extend.** Choose the institution-year source of the annual filing obligation and the role or scheduled job that records it once. Make the occurrence independent of the application chosen to view it. Preserve the ability to reconcile existing external evidence against the matching date and year.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. The controlled deadline and evidence tests exercise a known `reporting_year_ended` trigger. The live HTTP case verifies weekday and both weekend boundaries, recorded proof by year and idempotence without inventing a trigger or making a regulatory submission.

## a16-valuation-revision-authoring

**Issue and effect (as first recorded).** The product can record delivery against two exact EV-08 valuation versions and assess the narrow exception. A second real HTTP completion of the same valuation with a later time is refused because changing `valuation.completed_at` needs a reason. `valuations.complete` does not accept a revision or a change reason. Sending the same unchanged completion twice does not establish different actual appraisals and cannot be used to construct the missing evidence.

**Initial working behavior.** The checkpoint separates the live HTTP availability check from the legal-timing fixtures. It does not extend valuation completion to accept an unaudited revision.

**Option 1: resolve and extend.** Define how the assigned evaluator records a truly revised appraisal, its document, the recorded and effective times, the prior version and the revision basis. Keep the previously completed version and any decision or copy that relied on it. A clerical assertion cannot clear a changed estimate, calculation or method. Agree on where a material revision requires new evaluation or underwriting evidence before implementing the API.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Cycle 4 uses live HTTP to check the ordinary waiver boundary and the independent HPML copy obligation. The controlled valuation-copy tests supply actual distinct event versions and verify the clerical evidence requirements separately. This does not prove that the current API can author and deliver a later revised appraisal from start to finish. No permission or evidence check is relaxed.

## b01-guarantee-attribution

**Issue and effect (as first recorded).** The executable historical rule assumes full related-loan exposure for the guarantee basis. Its protected test asserts that result. That does not establish partial liability or the separate exception and exclusion criteria. Some guarantee capital treatments and actual program-specific coverage remain unverified.

**Initial working behavior.** B01 defined the corrected lending-limit reading and independent acceptance examples. It did not change the executable rule or its existing assertion. No generic government guarantee is presumed to meet the federal exclusion.

**Option 1: resolve and extend.** B02 implements documented applicable terms and writes explicit liability, independent-basis and refusal tests. Any change to an existing protected expectation needs separately authorized disposition. Keep capital treatment and unverified program eligibility outside the demo.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred pending the B02 implementation and exact test review. Preserve the existing gate and do not call the former executable assumption evidence of the revised specification.

B02 later added scoped guarantee liability and evidence checks. Independent verification, overlap and interdependence limits remain in `b02-guarantee-verification-limits`. The earlier full-exposure implementation statement above is historical; do not use it to describe every current guarantee path.

## b01-hvcre-other-risk-weights

**Issue and effect (as first recorded).** The HVCRE rule does not provide a universal weight after reclassification. The demo does not model all capital classes, guarantee-based capital treatment or an institution's criteria for all projects.

**Initial working behavior.** B01 specified the applicable findings, decision evidence, historical result and rerun. It did not assert a standard unsupported weight or invent a permanent-financing criterion.

**Option 1: resolve and extend.** Use an independently supported applicable rule and criterion in each demonstrated case. Leave any uncovered classification weight unresolved. Verify additional capital classes separately.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

The reclassification record demonstrates an authorized, request-scoped act with a substantial-completion
attestation and an observed property cash-flow period assessed against a named version of the permanent-financing
criterion. It retains the recorded document metadata versions and the original booking. It does not independently
authenticate the document, recompute property cash flow or reconcile the current exposure to a servicing ledger.

The supported example uses a documented ordinary corporate exposure when no other treatment applies.
Other capital treatments remain deferred. If their applicability is not established, keep the new HVCRE
classification separate from the unresolved weight. [12 CFR 628.32](https://www.ecfr.gov/current/title-12/section-628.32).

## b01-lgd-calibration

**Issue and effect (as first recorded).** Public sources establish a six-tier facility LGD dimension but do not establish the thresholds and full calibration criteria for this institution. Systemwide disclosures group tiers. They do not supply the criteria of each individual tier. The old local grades 1–5 have no verified conversion to those tiers.

**Initial working behavior.** B01 defined a separate facility field with six explicitly uncalibrated local labels. Missing proof remains under review, without any estimate, official grade, filing value or automatic conversion. It also kept separate actual exposure-class evidence.

**Option 1: resolve and extend.** Obtain the applicable Combined System Risk Rating Guidance and institutional calibration. Confirm labels, loss breakpoints, guarantee treatment and classification of different portions with the institution before implementing or interpreting any of them.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. State the absence of calibration in the demo. The policy 14-grade nominal map does not close the gap.

## b01-specialized-classification

**Issue and effect (as first recorded).** The consulted rules do not supply this demo's lists. They do not establish all reporting and coding obligations that could apply to a real institution or a specialized filing. A local origination total is not evidence of the current regulatory exposure amount.

**Initial working behavior.** B01 separated the local offer and reporting choices from binding concentration duties and did not make a universal federal code assignment from a Call Report schedule.

**Option 1: resolve and extend.** Verify institution-specific concentration measures and filing dictionaries before translating any local classification into regulatory data.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Do not expose a local code as an official classification or claim comprehensive schedule coverage.

## b02-guarantee-verification-limits

**Issue and effect (as first recorded).** This demonstration has no connection to authoritative loan servicing, government-guarantee records or a document verification service. A stored document identifier is not proof of the document's contents. A party's aggregate existing exposure is not an itemized obligation ledger. The older relationship model also lacks a full evidentiary assessment of material financial interdependence.

**Initial working behavior.** The guarantee operation records staff-attested sources and separately checks the request, parties, liability and exact exposure fact version. It preserves previous facts after change and end. An authenticated underwriter may attest a same-terms or federal-exclusion assessment tied to supporting evidence. These acts do not verify an agency guarantee or guarantee enforceability as an outside fact. A documented guarantee does not automatically establish the lending-limit exclusion, actual government program eligibility or capital treatment.

**Option 1: resolve and extend.** For real use, reconcile underlying exposure and overlap against an authoritative ledger. Establish permitted document reviewers, obtain and verify actual agreements and terms-compliance evidence, and capture the substantive interdependence findings that apply to each related borrower. Independently verify program and capital rules.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred outside the bounded demonstration. Use synthetic, reviewed evidence only. Do not use the absence of external proof, a status code or the mere existence of a document record as an established legal finding.

## b03-originator-evidence-correction

**Issue and effect (as first recorded).** The demo records stated sources and authorized staff assessments. It does not independently verify an external registry or model the full set of exceptions for purchased loans and partial exemptions. It also does not express the supersession of incorrect originator evidence on an open register. Competing primary assessments require review and do not produce an identifier.

**Initial working behavior.** B03 separated applicant assignment, a staff profile, and involvement on an exact request at the action date. The demo can show documented numeric identifiers and the supported `NA` route. A completed lock keeps its stored value and the IDs of its relied-on facts. No update claims outside verification or permission to submit.

**Option 1: resolve and extend.** Define the reviewer, authority reference and correction act for superseding incorrect involvement without erasing originals. Keep separate handling for an open register and a locked register. Confirm the applicable policy, any purchased-loan rules and exemption eligibility before using them.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Do not substitute a current staff assignment, guess an identifier or use an unproved exemption to clear a gap.

## c01-respa-evidence-and-scope

**Issue and effect (as first recorded).** The source notes do not establish a universal GFE/HUD scope or a Loan Estimate substitute for the §1024.15 lender GFE alternative. Actual office-open days, counseling list source and recency, exact settlement-relative construction timing and the full §1026.3(h) evidence need further implementation-specific verification. The note did not independently verify all appendices or applicable state escrow law.

**Initial working behavior.** C01 retained the distinctions and marked unresolved interpretations. It did not implement a legal-content source or represent a fictional demonstration delivery as an actual disclosure.

**Option 1: resolve and extend.** Verify official material, permitted channels and operational calendars for each distinct duty before asserting completion. Confirm the assistance criteria, GFE/HUD population, affiliated-referral alternatives and any applicable state escrow limit with counsel. Model institution and transaction scope without borrowing another regime's exception.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep unsupported coverage, delivery and timing in review; do not declare a simulated act legally complete.

## c02-respa-coverage-evidence

**Issue and effect (as first recorded).** A recorded document's identifier does not independently establish a charter,
security interest, actual funding, or disclosure delivery.

**Initial working behavior.** The system records the staff attestation, actual request, referenced document,
date and saved fact version. It does not authenticate a charter, funding
agreement, title document, or documentary disclosure. An existing document
identifier alone does not establish any predicate. A reviewed linked property
becomes out of date when a material property or lien fact changes. A changed
loan term or loan amount can also reopen the relevant construction or
assistance basis.

The test and demonstration documents are fictional. They cannot prove legal
delivery. The documented complete negative paths are limited. Unknown lender
limbs, exceptional property arrangements, unresolved geography, uncertain
annual periods and a missing or uncertain legal route stay in review.

**Option 1: resolve and extend.** Confirm the appropriate annual date and scope of the annual creditor volume
evidence for additional lender patterns before applying them. A loan contract
with unclear structure, assignment or situs needs independent review. Duties,
content, delivery and escrow are separate work. Keep the consummation control and
do not clear it by a generic unsupported RESPA claim.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep unresolved predicates in review. Independent duty evidence
and document verification are not part of the coverage determination.

## c03-respa-origination-proof

**Issue and effect (as first recorded).** An office calendar or a government URL alone does not prove an
application, a valid list, or an actual provision. The system does not
independently authenticate the content of documents that staff record.
The lender's option to provide an affiliated disclosure with a specified
GFE or permitted statement is not a general Loan Estimate substitute.

The HUD delivery path must account for each required party. A waiver or
nonattendance changes timing and does not erase the remaining delivery
duty. Review records whose party or settlement basis is unresolved.
The official rules also have different retention anchors. The period for
the affiliated documents is five years after execution. The period for
HUD-1 or HUD-1A and related documents is five years after settlement,
subject to the specified transfer of records. Delivery dates alone do not
establish either anchor.

**Initial working behavior.** The supported documentary paths keep the exact credit request, source,
staff role, trigger, recipient and provision. Keep fictional output
separate from actual evidence. In the case of an unsupported timing or
scope alternative, leave the duty for review.

The public notice preview is fictional. It never sends or records a
communication. Staff use the documented provision operations for an
already-performed act. The HELOC timing anchor records a proposed
alternative for review and does not itself prove a section 1026.40
election or provision.

The fee operation can refuse the supported documented preparation
charge before it creates a fee. Its lender path checks the current
originating institution and the documented maker of the loan. A fee
without the optional, typed proposal is not classified as a RESPA
preparation charge. Servicer and manufactured-home-only scope need
independent evidence before the product can decide.

**Option 1: resolve and extend.** Verify electronic provision requirements, the live counseling-list
sources, the approved material and the applicable Regulation X timing and
document-retention anchors before using this proof of concept with real
documents. For a charge, identify the specified statement, charged
person, charging party and basis. A generic fee label does not establish
whether the fee was charged for document preparation or distribution.
Record evidence about an affiliated arrangement without asserting that
the product can detect a kickback.

Primary sources are [the counseling-list rule](https://www.consumerfinance.gov/rules-policy/regulations/1024/20/),
[the home-equity timing rule](https://www.consumerfinance.gov/rules-policy/regulations/1026/40/),
[HUD delivery and recordkeeping](https://www.consumerfinance.gov/rules-policy/regulations/1024/10/),
[affiliated disclosure and recordkeeping](https://www.consumerfinance.gov/rules-policy/regulations/1024/15/),
and [the specified preparation-charge prohibition](https://www.consumerfinance.gov/rules-policy/regulations/1024/12/).

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred for unsupported proof and timing alternatives. No outside
notice is sent. Do not use a fictional summary or a generic timestamp as
the legal delivery or the basis for disposal.

The escrow requirements 231 and 232, DL-40, N-19, and AT-52 remain
assigned to `t07-escrow-estimate`.

## c04-mla-counsel

**Issue and effect (as first recorded).** Iowa ACA status and its effect on distinct lender-specific exceptions require counsel review. Mixed secured-purchase ancillary products remain uncertain after withdrawal of the 2017 amended Q2. Supported MAPR calculations need sufficient precision.

**Initial working behavior.** The draft requires evidence and review; no exemption is inferred from the ACA label or unsupported calculation.

**Option 1: resolve and extend.** Obtain counsel guidance and validate any additional cash-flow solver before enabling these paths.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working reading and limits above. The owner and counsel must resolve the proposed change before extending the supported path.

## c05-mla-proof-boundaries

**Issue and effect (as first recorded).** The demo document registry records metadata, not independent authentication of actual source content. No real DMDC or nationwide CRA MLA query is implemented. The current preliminary APR solver rounds, and proof of all eligibility and legal notice content and delivery requires additional work. Regulation Z's annual-limit branch and all supported-obligor membership freshness are not fully modeled.

**Initial working behavior.** Fictional bureau and manual source acts carry request/person and source provenance without claiming a statutory safe harbor. A documented staff review of a narrow active-duty order is labeled as staff-attested, not independently authenticated. Simulation stays indeterminate. This draft does not establish legal disclosure compliance.

**Option 1: resolve and extend.** Complete source authentication and exact transaction/account timestamps; revisit applicant roster, evidence freshness and annual threshold scope. Implement the full disclosure, MAPR and prohibited-term evidence in the later scoped step and seek counsel review of institution-specific exceptions.

The preliminary unsecured personal-credit path supports a documented monthly written agreement with more than four installments and current matching terms. A finance-charge-only path remains review until current, scoped pricing or contract evidence proves the charge. Unsupported payment schedules also remain review.

The mixed tractor and cash path verifies the current allocation and lien from recorded facts. The documentary source is staff-attested, not independently authenticated. An ordinary cash advance secured by one already-owned motor vehicle is supported when exact ownership, title, lien and current written terms are documented. Other secured structures remain review. C06 must assess any prohibited security separately.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working reading and limits above. The owner and counsel must resolve the proposed change before extending the supported path.

## c06-mla-evidence-and-calculation-limits

**Issue and effect (as first recorded).** The product supports a documented regular closed-end one-month workflow. Pure calculations cover broader schedules; the product does not establish those schedules or an open-end billing cycle. The no-balance and card-fee examples are pure policy tests, not a current-cycle adapter. Missing fee, creditor or evidence classification requires review.

The closing check supports a same-day scheduled advance. A different planned advance date needs review. This does not prove when funds moved. Regulation Z Appendix J(b)(2) describes when the calculation term begins: https://www.consumerfinance.gov/rules-policy/regulations/1026/j/. The recurring electronic repayment exception also requires evidence that other applicable law permits the arrangement. See DoD Q16, 81 FR 58844–45: https://www.govinfo.gov/content/pkg/FR-2016-08-26/html/2016-20486.htm, and 12 CFR 1005.10(e).

Recorded Regulation Z evidence identifies a staff-attested source document and hash. The document registry does not authenticate the bytes or establish that the content is an official or complete disclosure. The N-20 preview is a fictional summary. It is not a delivery or proof of one. The product does not send the disclosure to an external recipient.

**Initial working behavior.** The demo records scoped staff reviews and previews the modeled disclosure. Unsupported cases stay in review.

**Option 1: resolve and extend.** Add independently verifiable source and delivery evidence, supported pricing schedules and open-end cycle data before relying on those paths. Validate disclosure content and institution-specific exceptions with counsel. Do not infer a statutory safe harbor from staff or simulated evidence.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working reading and limits above. The owner and counsel must resolve the proposed change before extending the supported path.

## c10-notices-rest-n07-model-clause-compare

**Issue and effect (as first recorded).** The author of this template did not have the text of the model clause when the template was written. The template follows the model clause in substance only. It says that federal law requires an escrow of the premiums and fees for flood insurance, that the amounts are collected with the loan payments, that they are held in an escrow account and paid when due, and that the duty to keep the insurance in force stays.

**Initial working behavior.** The template `N-07.txt.j2` is the best reading. The data function stops with a `ControlError` when AR-16 does not set `escrow_required`.

**Option 1: resolve and extend.** None to the specification. The check is a task for a person.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred for a compliance officer or counsel to compare the finished notice with the model clause. The automated comparison on 2026-12-10 used [12 CFR 614.4935(a) and (b) and Subpart S Appendix A](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S). The demo template now says when and for how long the premiums and fees are collected, and who is paid from the escrow account. This applies both when escrow is required and when the lender may require it later. The text does not promise a separate account dedicated to flood insurance. Template version 3 applies to new notices and does not change previously sent texts or the N-06 delivery pairing. The source comparison and automated tests do not complete the deferred human review.

## c14-reports-hmda-codes

**Issue and effect (as first recorded).** The register row (`src/los/reports/hmda.py`, `build_row`) keeps the internal codes. The action taken also has its external code from the code set `ActionTaken`. These fields still need the official mapping before a real filing: `loan_purpose`, `occupancy`, `lien_status`, `business_purpose_flag`, `action_taken_external`, every monitoring field (the FIG uses numeric codes and the categories of Regulation C Appendix B), and the fields that the step does not build (loan type, HOEPA status, purchaser type, credit score, AUS, NMLS ID, channel, reverse mortgage, the cost fields: requirements 106, 107, 109 to 119).

**Initial working behavior.** Readings on the restrictive side:

- ULI: the LEI is the parameter `hmda_lei`. The loan ID is the credit request ID in capitals and digits. When that text has more than 23 characters, the loan ID is the first 23 hex digits of its SHA-256 hash. The check digits use ISO 7064 MOD 97-10. The test uses a round trip, not the worked example of Regulation C Appendix C.
- Income: the sum of `income_relied_on` of the newest statement of each applicant, divided by 1,000, rounded half up. With no figure the row is not valid.
- Occupancy, lien status and census tract come from the first collateral that AR-02 calls a Regulation C dwelling, else the first collateral.
- A row is valid only when each required field is present and the monitoring information of each applicant is not empty.
- A locked quarter does not take a new build.

**Option 1: resolve and extend.** Add the FIG mapping to section E, with its source. The operator decides.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. The mapping needs the current FIG and a compliance review. This project does not do it. The note after the table of OI-09 to OI-11 in Part III now says that the register keeps internal codes. The compliance officer must supply and confirm the mapping before a real filing.

Step `e05-hmda-lar-file` of plan role-pilot added `data/reference/hmda_fig_codes.csv` for the register file. The mapping is not complete for the built fields, so this issue stays deferred. The values with no code are: loan purpose `refinancing`, occupancy `not_a_dwelling`, sex `not_provided`, ethnicity and race. No compliance officer confirmed the other codes. See the issue `e05-hmda-lar-file.md`.

Later work added dated FIG layouts, mappings and bounded local edits. The draft remains subject to unresolved edits, evidence gaps and compliance review. See the FIG review in `s01-spec-revision-3-code-followups`; the earlier statement that the register only keeps internal codes is historical.

## c20-spec-revision-1-notice-facts-and-events

**Issue and effect (as first recorded).** - The catalog has no attribute or parameter for the borrower rights of a loan option, the source of an external index, or the time of the written notice of a rate change. N-04 uses fixed sentences.
- `notices.csv` records `notice_sent:N-03` on the send. The deadlines DL-13 and DL-15 wait for `appraisal_notice_sent`. The send function records both, but the data file does not say so.

**Initial working behavior.** The specification states the readings. This step may not change data or code.

**Option 1: resolve and extend.** Add the attributes or parameters for the option rights, the index source and the notice time. Make the `notices.csv` send event equal to the event of its deadline, or list both.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. The operator or a later step owns the data. A person must also read the wording of N-04 and N-06 against 12 CFR 617.7120, 617.7130 and 614.4955. Raised by the issues `c10-notices-rest-n04-n06-readings` and `c17-services-review-deadline-events`.

## g01-spec-revision-2-code-followups

**Issue and effect (as first recorded).** The specification and the code differ in these places. The code keeps the more restrictive reading in each.

**Initial working behavior.** It wrote the targets in the specification and made no code change.

**Option 1: resolve and extend.** Follow-ups for code, one line each:

- AR-14: give `not_applicable` when AR-01 is `consumer`. Remove the AR-14 lines from the `expected.csv` files of the consumer scenarios (e01-seed-consumer-ar14-consumer-loan).
- IC-1: let the seed loader load EV-10. Give `s07-dec-1` a decider and a delegation (e07-controls-seed-decision-has-no-delegation).
- AR-09: record closing groups, shared costs and per-loan shares. Add a test with two loans that close together and one that does not (f01-review-rules-consumer-eir-shared-costs).
- AR-17 and AR-18: tie report use and scores to the decision and to the version of the terms (f01-review-rules-consumer-report-use).
- G-05 and DL-30: check DL-30 at the closing gate, and accept the notice only after the approval is communicated (f01-review-rules-consumer-risk-pricing-gate).
- AR-16: give each structure its own unit count and flood determination; allocate the loan-level cap (f02-review-rules-fca-flood-building-data).
- DL-23: add the event `evaluator_list_received` (f03-review-deadlines-review-events).
- DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-31, DL-32: add completion events and acts (f03-review-deadlines-completion-evidence).
- IC-4: store the version IDs with each locked HMDA register row (f05-review-data-controls-report-lineage).

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. These items are for the operator to plan as code steps. No code changes in revision 2.

## s01-spec-corrections

**Issue and effect (as first recorded).** The implementation cannot yet prove property use, timely waivers, per-consumer notices, independent borrower-rights coverage or allocation across collateral links. The source record names the cases and limits. Promptness has no fixed federal day count. Facts about the case and the applicable edition can be missing.

**Initial working behavior.** Revision 4 states the checked requirements. Missing decisive facts remain indeterminate or require attention. A policy target is not a legal finding. Do not infer score use from report use. Count each building once. Do not infer a closing from a favorable review. The code is not changed in this step.

**Option 1: resolve and extend.** Keep these corrections. Later steps must build and verify them, resolve allocation evidence and coverage questions with the owner or counsel, and close this issue only when the implementation and evidence agree.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred in part. Revision 4 applies the source corrections. The later steps implement bounded paths, but the related flood allocation, score provenance and request authority issues retain separate review limits. Their completion is not inferred from this issue alone.

## s01-spec-revision-3-code-followups

**Issue and effect (as first recorded).** The specification and the code differ in these places.

**Initial working behavior.** It wrote the targets in the specification. It changed no code.

**Option 1: resolve and extend.** Follow-ups for code, one item each:

1. DL-26 and the other duties from a state: open a new duty when a change makes the duty new (for example a new structure as collateral). Tie the act that meets it to that duty. When AR-18 changes between the notice and the score disclosure, do not let an earlier send meet the new row (b02-deadline-rows-once).
2. DL-30: make one row for each credit request. The rows now have the application as the subject (7.2, revision 2).
3. DL-30 and AR-18: give each consumer of the transaction the notice, and meet DL-30 only when each one has it. Support an application with two or more credit requests. First check § 1022.75(c) (d06-score-notices).
4. AR-18: build the notice of § 1022.74(f) for a report with no score (d06-score-notices).
5. N-12 and N-13: add `implements` and `pytest.mark.spec` markers. Then a later revision can add the two IDs to section 8 (d06-score-notices).
6. `DenialReason`: give each key-factor code its HMDA code and its sample form words (d04-scorecard).
7. `credit_narrative` before the decision: record the person who wrote it as the source, not `system_derived` (d04-scorecard).
8. Credit report: add an event type for its receipt (d01-bureau).
9. HMDA register: keep which party is the applicant, and keep the transmittal sheet data as institution data (e05-hmda-lar-file).

Items 10 to 17 come from the owner decisions of 2026-12-08. Each one is a target of the specification that the code does not meet yet.

10. AR-17 and the notice of action: include each report that the latest decision names and each report of any party with `used_in_decision` true. Use the record and the flags together. The code reads only the named reports when the decision names any (`src/los/rules/ar17_fcra_adverse_action.py`, the function that reads `credit_reports_used`; `src/los/notices/render.py`) (d03-report-use).
11. Mark an application complete: refuse the mark unless the application has at least one party and one credit request, and say which one is missing. `mark_complete` in `src/los/services/intake.py` checks only the status now (k01-walk-findings-complete-application).
12. HMDA register file: keep each field of the Filing Instructions Guide. Add the field and code lists after a check against the current guide (`plans/archive/role-pilot/reference/hmda-lar-fields.md`). Until the lists are added and checked, the file stays not ready to file. This extends item 9 (e05-hmda-lar-file).
13. Override: add an act that refuses a request (roles `approver` and `compliance`, a second user who is not the requester). Keep the user, the time and the reason, and keep the request in the history. A refused request has no effect. `determinations.request_override` and `determinations.approve_override` exist now; no refusal does (k01-walk-findings-override-refusal).
14. DL-14: add the parameter `valuation_copy_prompt_days` (default 0). A copy delivered after the completion date plus that number of days is `missed`. The code gives `met` to a late delivery now. Show the due date and the reason on the page (k01-walk-findings-late-copy-status).
15. Rows after a denial or a withdrawal: set DL-25 to `not_applicable`, and DL-30 to `not_applicable` once the adverse action notice under section 615(a) of the FCRA is sent (§ 1022.74(b)). Keep the other rows that 7.2 names as due. A due notice stays on the work list; a `not_applicable` row leaves it. Also stop the open task for AR-18 in that case. A reversed denial reopens the rows (k01-walk-findings-denied-closing-duties).
16. Citations: link each citation that the product shows (marks, rationales, the trace page) to an official public source, for example the eCFR for a CFR section. The product shows plain text now (k01-walk-findings-regulation-text).
17. DL-30 and the credit score disclosure: count a score disclosure that goes out at the time of the section 609(g) disclosure and at or before consummation, also before the approval is communicated. Keep the rule of 7.2 for the risk-based pricing notice (d06-score-notices).
18. Deadlines after a denial or a withdrawal: set DL-24 to `not_applicable` with DL-25 (section 7.2, owner decision 2026-12-08).
19. Compliance marks: the regime `fca_borrower_rights` applies to each application. Its mark is never `not_applicable` only because AR-09 says `not_required`; it reads the rows of DL-18 to DL-25 that apply (section 7.5, owner decision 2026-12-08).

No code follow-up is needed for two decisions: the choice of the relied-on valuation already falls under IC-2 (k01-walk-findings-valuation-order-duty), and a record with no retention class already has no disposal date (k01-walk-findings-fca-retention).

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. These items are for the operator to plan as code steps. No code changes in revision 3. Items 10 to 17 were added on 2026-12-08, after the owner decided the ten deferred issues. Items 18 and 19 were added later the same day.

Item 13 is implemented by `s13-override`. The reviewer must be a different user with the Approver or Compliance Specialist role. Approval and refusal are mutually exclusive. A refused request remains in the review history and reports, with the reason, reviewer and time. It no longer counts as pending review and does not resolve the rule itself.

## s06-score-duty-basis

**Issue and effect (as first recorded).** The data model links parties to applications, not to individual requests. The specification does not list which offer changes count as material or give a way to recover a pricing version from older delivery records.

**Initial working behavior.** For each applicable request, the demonstration tracks every known individual borrower on the application. It leaves the overall duty open when the assessment is missing. A new basis includes a change in applicable notice type, effective amount, term, payment schedule, material pricing or score values, or the collateral relevant to the residential exception. Changing only the pricing row ID, date, spelling of an address or decimal representation does not create a duty. The old duty and evidence stay on file.

An older communication can meet the duty only when the request, recipient, notice and applicable basis are clear from the record. Other older evidence remains available for review and cannot clear the closing condition.

**Option 1: resolve and extend.** Record this demonstration boundary and confirm the set of material terms. Add request-specific consumer membership before using one application for credit requests with different borrowers.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. The demonstration uses the material changes and evidence limits described above. The owner and counsel must confirm the material-term set and request-specific membership before extending this model.

## s07-score-evidence-limits

**Issue and effect (as first recorded).** Older decision records filled score IDs from the report. Older pricing records can also fill the sole score ID automatically. Neither field proves actual use. An older send does not say which disclosure route and evidence the text used. Reports are stored on a party, with no request link. The demonstration's distribution figures are not market data.

**Initial working behavior.** It requires explicit score-use evidence. A scored decision records the scores actually selected by the scorecard. The pricing notice uses a recorded basis for the intended consumer and request. An unclear past record stays visible for review. A contradictory later score from another agency sends the unavailable-score route to review because its request cannot always be proved. The demonstration does not treat simulated comparisons as real distributions.

**Option 1: resolve and extend.** Describe the evidentiary boundaries and the separate delivery rules. Specify how compliance can record missing evidence for a decision already on file without changing the decision, and how future report records can link to a request. Confirm a real score-comparison source before using these disclosures outside the demonstration.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Require explicit score-use evidence and retain unclear historical records for review. The owner must decide how to add historical evidence without changing the decision and how to link reports to requests; counsel must review a real comparison source.

## s08-part617-authority

**Issue and effect (as first recorded).** AR-10 is an application-level eligibility result. It does not identify the
authority for each request. The application can have more than one request.
The specification does not identify a request-level source for that authority.

**Initial working behavior.** The working model records the authority on each request. It uses a producer
authority and a positive producer eligibility result for a covered ACA request.
It uses the two named authorities for the Subpart D exclusions. Missing evidence
requires review. It does not apply those exclusions to other subparts.

**Option 1: resolve and extend.** Define the evidence for each request's lending authority and the treatment of
mixed borrowers, qualified lender types and the limited exceptions in sections
617.7010 and 617.7015. Obtain a review of the coverage mapping.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. The request-level authority is the bounded working model above. Counsel must review mixed borrowers, qualified lender types and the stated exceptions before the coverage mapping is extended.

## systest-s02-flood-coverage

**Issue and effect (as first recorded).** - The specification does not say that DL-28, G-05 or G-06 compares the amount of the policy with `required_coverage`. DL-28 is a plain event. A user can record it with a policy that is too small on file.
- It does not say how to add the amounts of more than one policy.
- It does not say how to share one policy between two loans or two collateral links on one collateral.
- It does not say on which day a policy must be in force for G-05.

**Initial working behavior.** - G-05 and G-06 compare the amounts. DL-28 stays a plain event.
- For each collateral link whose AR-16 result is `designated_loan`, the system adds the `building_coverage` of the flood policies on the collateral that are in force. It compares the sum with the `required_coverage` of the current AR-16 determination. A short sum gives the blocker `G05_FLOOD_COVERAGE_SHORT` or `G06_FLOOD_COVERAGE_SHORT`.
- G-05 uses the consummation date. G-06 uses the date of the release.
- A policy counts only when it has an effective date and an expiry date, and the day is between them. A policy with no building coverage counts as zero.
- A designated loan with no required amount blocks. An approved override of AR-16 can give this case.

At that stage these points stayed open:

- Each link is compared alone. Two links on one collateral can rely on the same policy amount.
- The system adds all policy records. A policy that a user enters two times counts two times.
- The system does not check the acceptance of a private policy (`private_policy_basis`, requirement 162).
- G-06 compares with the amount of AR-16, which uses the loan amount and not the outstanding principal balance.

**Option 1: resolve and extend.** State in section 7.3 that G-05 and G-06 need flood building coverage of at least `required_coverage`. State the day on which the policy must be in force. State how to treat more than one policy, a replaced policy and more than one loan on one collateral.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. The owner decides. The code now blocks G-05 and G-06 when the flood building coverage in force is less than the required coverage, as the working assumption above says. The record of DL-28 does not compare the amounts.

Revision 4 and `s09-flood` supersede the per-link implementation above. G-05 and G-06 check the credit request's minimum and the active policy evidence for each required building. They credit no more than the building's applicable NFIP and insurable-value cap. No fixed share of the total is assumed. A multi-building policy needs supported allocations, while a single-building policy can still use its ordinary building coverage amount when the scope is unambiguous. An event under DL-28 does not provide this amount or building evidence.

The code distinguishes a recorded outstanding principal balance from an origination estimate based on the note, commitment, approval, or request. It holds a known other live credit exposure on the same identified building for review. It does not monitor repayments and advances throughout servicing or validate private-policy acceptance. Policy replacement and combined balances or interests across distinct loans still need institution and counsel review. See [12 CFR 614.4930](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S/section-614.4930) and [the Interagency Flood Insurance Q&A, Amount Q5–Q7 and Other Security Interests Q3–Q4](https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm).

## t01-trid-unverified

**Issue and effect (as first recorded).** The form layouts and model wording, most commentary on sections 37 and 38(j) and (k), construction estimates under Appendix D, APR table figures, and certain details of the Appendix J images remain unchecked. The note's readings of zero-tolerance offsets, off-list group removal, signs and refinance cash-to-close also need confirmation. The source check confirmed the specific variable-rate examples, but not all variable-rate cases. The HMDA mapping is not the full set of exclusions.

**Initial working behavior.** Mark these readings **[U]**. Keep the current summaries labeled as demonstrations. Preserve exact evidence and require review when a required calculation or source is unsupported. Do not claim official form compliance.

**Option 1: resolve and extend.** Have counsel verify the unchecked readings and the applicable form requirements before using the content for actual disclosures. Confirm the full HMDA reporting conditions separately.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred to owner and counsel review. The existing summaries remain demonstrations. Later code steps must not turn an unsupported reading into evidence of compliance.

## t02-atr-unverified

**Issue and effect (as first recorded).** The event that selects the points-and-fees year and the 2027 small-creditor asset threshold remain unverified. The HMDA filing code and format for DTI were not checked. The reference note infers the distinction between general ATR employment and credit history and the portfolio QM factors. The product does not model all agency or ATR-exempt QM criteria for the appraisal exemption.

**Initial working behavior.** Mark these boundaries **[U]**. Require review for unresolved year selection, a missing asset threshold, and unmodeled exemption criteria. Do not infer a QM appraisal exemption from ATR exemption. Apply the general ATR factors when covered.

**Option 1: resolve and extend.** Have counsel verify the annual selection event, current asset threshold, filing format and the portfolio factor reading. Verify other QM criteria before automating their appraisal exemption.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred to owner and counsel review. Later implementation must preserve review for unsupported criteria and must not invent a threshold or filing value.

## t04-tolerance-review-boundaries

**Issue and effect (as first recorded).** The prototype's current fee model stores cents and cannot represent the unrounded estimate disclosed for a charge. An amount printed on the summary is evidence of that amount, not proof that settlement is final. A structured settlement evidence record must cover the full charge set, credits and any independently documented previous refund. A recorded finality assertion cannot establish facts not yet available about a later settlement. Later settlement changes need a separately designed update to the locked consummation result and duty; do not treat a preliminary zero as proof that no later excess exists.

**Initial working behavior.** The prototype evaluates documented changed-settlement, changed-eligibility and consumer-requested revisions. It also evaluates expiration only with the original estimate, the full documented offer period, and the first qualifying intent event; it evaluates rate-lock points only with an original estimate showing no rate lock, a separately documented lock and rate-dependent origination charges. Current summaries do not disclose the original construction-delay reservation or specific and general lender credits, so construction-delay and rate-dependent credit baseline resets cannot be established from them and need review. A revised Loan Estimate or Closing Disclosure requires charge-specific cause, authorized reason, actual delivery and receipt dates, relevant business calendars, and the threshold for the ten-percent group. An arbitrary latest disclosure or a staff assertion that a revision is valid is not sufficient. The 5 percent plus 6 percent cumulative case uses the information date at which the threshold is crossed. Histories without corresponding request-scoped causal evidence and authenticated disclosures are held for review.

The 10 percent calculation can produce a fractional-cent excess. The rule text does not specify a payable-cent rounding policy. A fractional-cent remaining cure is held for review rather than rounded or passed to the cents-only refund API.

**Option 1: resolve and extend.** Capture the original construction reservation and lender-credit fields on future disclosures, and implement later settlement adjustments; decide and document any payable-cent policy before calculating a fractional-cent cure. Preserve the original locked consummation evidence and the provenance of each adjustment.

The construction calculation accepts authenticated `original_on`, `expected_settlement_on`, `initial_construction`, `original_reservation`, and `permit_issued_on` evidence. The revision service binds those facts to the actual original communication and a separate construction/permit record; the current summary does not print them, and the prototype does not create or infer a reservation retrospectively. The credit revision service accepts original and revised request-scoped communication IDs and their disclosed `specific` and `general` credit amounts, plus documented lock and cause evidence. T08/T09 would need to capture the two credit fields on each actual disclosure before the product can apply a credit baseline reset. Current nonzero estimated credits without matching original disclosure fields remain under review.

A fully documented prior refund that reduces the remaining amount to zero is held for review until corrected-disclosure evidence is established. It does not suppress the duty or create a new monetary amount.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t06-calculation-scope

**Issue and effect (as first recorded).** The pricing record does not yet model all payment allocations or conditional adjustable-rate projections. A scheduled component record must not stand in for evidence of rate changes, fees paid by others or credits.

**Initial working behavior.** The initial calculation record accepts a complete fixed-rate monthly schedule and complete borrower-paid fee allocations. It records the input fact versions. It accepts fees included in the note face and fixed-rate mortgage insurance with explicit evidence. It accepts a specific credit against a cash-paid non-finance fee. It refuses credits against finance charges or financed fees and adjustable projections with mortgage insurance. It refuses nonprepaid finance fees. Signed prepaid interest requires a matching one-advance dated APR schedule. Combined dated evidence with mortgage insurance or multiple advances needs review. The adjustable-rate path requires a sourced index and contract caps. Its conditional bounds support one periodic cap and a lifetime ceiling and floor. Other cap and payment structures need review.

**Option 1: resolve and extend.** Define the evidence and allocation rules for each unsupported case. Verify the calculated results and projected ranges against the governing disclosures.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t06-finance-charge-evidence-limits

**Issue and effect (as first recorded).** The existing fee facts do not identify all evidence needed for each exclusion or for the timing of a charge. Existing fixtures use a payee-based flag. That flag is not proof of a Regulation Z classification. The evidence model does not yet cover every special exclusion or every shared payment.

**Initial working behavior.** The partial implementation marks legacy decisions unverified. A new evidence-based decision reports missing proof. It keeps a supported included amount and the timing of that amount separate from the FCA effective-interest-rate flag. It does not establish that a legacy result is a valid finance charge.

**Option 1: resolve and extend.** Define the required evidence, payer allocations and supported special exclusions for each fee type. Require review when the facts do not support a decision.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t07-escrow-payment-evidence

**Issue and effect (as first recorded).** The specification does not define a cents allocation policy for a total that does not divide exactly by twelve. It also does not say whether the payment amount in a recorded term set includes escrow. That amount may differ from the full monthly mortgage payment on the statement.

**Initial working behavior.** The analysis asks for review when division would need rounding. It does not invent cents. When terms exist, staff identify whether the recorded term payment is the full mortgage payment or principal and interest. They provide a source document. The analysis reconciles the stated amount and asks for review on a conflict. For a loan-condition account, a first payment date that conflicts with current request facts or terms is refused. A later optional account uses its own first escrow payment date. Staff confirm that the statement document contains the previewed details and record separate delivery evidence.

**Option 1: resolve and extend.** Define the cents allocation method and the relationship between the term-set payment and the monthly mortgage payment. Define how to resolve an evidence conflict without erasing the earlier account record.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t08-credit-revision-row

**Issue and effect (as first recorded).** The tolerance credit revision check requires separate exact component labels in
the sent text. The structured Loan Estimate prints one rounded aggregate line.
That line does not print the exact specific and general component amounts.

**Initial working behavior.** The notice prints the rounded aggregate and retains documented exact components
in its immutable snapshot. The existing tolerance revision check is unchanged.
A credit revision that lacks its required exact text evidence stays in review.
A revised notice alone does not reset the baseline.

**Option 1: resolve and extend.** Define whether a verified aggregate row, an immutable component snapshot and
supporting allocation documents can establish the exact component amounts for
a credit revision. Update the evaluator and its tests only after that decision.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t08-historical-offer-boundary

**Issue and effect (as first recorded).** A historical summary may not state the original cost offer expiry. An
application-level intent event may not identify one of multiple requests.
These records do not establish which offer an intent accepted.

**Initial working behavior.** The revision requires the original sent notice to contain the cost offer
expiry. It does not infer or add one to a historical notice. A new
request-scoped notice after an unscoped historical notice carries a baseline
review flag and does not claim to revise that record. An unscoped intent
can apply only when the application has one request. With several requests,
the intent must identify the request before it removes the offer expiry.

**Option 1: resolve and extend.** Confirm the evidence and review process for a historical notice that lacks
original offer terms, and for an intent event on a multi-request application.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t09-closing-disclosure-evidence-limits

**Issue and effect (as first recorded).** - The structured purchase version requires a conventional fixed-rate note, one dated advance, monthly payments, and a documented simple purchase. It supports an evidenced unescrowed transaction or a sourced aggregate escrow analysis for its supported property costs.
- Full adjustable-rate, alternative-table, mortgage insurance, loan feature and complex settlement content needs more actual obligation evidence. The calculation supports the alternative comparison on documented amounts. An older summary or partial settlement comparison still has the demonstration summary heading.
- A corresponding APR needs a reconciled payment and fee schedule. A possible change with unresolved fee allocations or finance charge correspondence needs review.
- A documented tolerance refund can be shown as part of the general lender credit. An external corrected disclosure can supply separate evidence for other refund methods.

**Initial working behavior.** The two home purchases use executed fixed-rate terms, dated loan calculations, documented settlement charges and the latest delivered Loan Estimate for the request. The stored text presents the applicable content for these transactions. The receipt of a verified correction starts DL-06 only when the calculation requires a new wait. The standard purchase and alternative cash-to-close comparisons retain exact amounts and the displayed estimate.

**Option 1: resolve and extend.** Add the executed note and settlement inputs for the remaining products and fee allocations before enabling structured content for those transactions. Use the form required by § 1026.38(t) for delivery outside the demonstration.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t09-closing-disclosure-settlement-evidence

**Issue and effect (as first recorded).** The current data model does not establish the full settlement transaction
balance or the allocation of every charge among the borrower, seller and other
payers. The Loan Estimate is an estimate. It does not establish these actual
amounts. A change in a fee does not by itself establish the APR for the actual
payment schedule or the rate that corresponds to the disclosed finance charge.

**Initial working behavior.** Do not infer final settlement balances, payer allocations or an APR tolerance
result from estimates alone. Review missing evidence before a complete Closing
Disclosure or a corrected disclosure decision is represented as established.
The existing summary remains a summary until the settlement evidence and the
complete disclosure are connected.

**Option 1: resolve and extend.** Define the source, validation and versioning of settlement balances, payer
allocations, finance charges and the related payment schedule. Define how a
corrected disclosure links its evidence to the same credit request and to the
previous disclosure.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t10-hmda-cost-evidence-limits

**Issue and effect (as first recorded).** A historical summary does not establish a complete delivered Closing Disclosure. An absent local disclosure leaves the costs for review unless a documented coverage decision makes them inapplicable. An approved but not accepted rate needs a term version tied to the approval decision. A non-TRID originated rate uses a separately documented coverage result and executed term. An unknown prepayment penalty term needs review.

The supported structured purchase disclosure records the ATR scope, borrower-paid loan costs and origination charges, discount points, general lender credits, interest rate, and penalty term. Other loan types need a structured disclosure and source evidence for their applicable amounts. A valid partial exemption needs separate institution evidence.

**Initial working behavior.** The register uses a verified original communication for the request and reporting cutoff. It retains the communication and send-event evidence in quarter lineage. The annual export returns the source and cutoff selected for each disclosed cost row. A locked quarter stays unchanged. The annual export selects the disclosure issued by the annual cutoff.

**Option 1: resolve and extend.** Add the missing applicability and term evidence for other transactions. Add structured disclosure content for the other loan types before reporting their cost values.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t11-dti-evidence-limits

**Issue and effect (as first recorded).** The payment worksheet accepts documented inputs for the maximum scheduled balloon payment and each simultaneous loan payment. A complete independent reconstruction of their schedules needs more source data. The worksheet records the supporting documents and the staff verification, including the reviewed-report evidence for the application-disclosed debt exception. A reviewer establishes the reliability of that evidence.

**Initial working behavior.** The request calculation retains its supporting documents and source versions. It shows any excluded income and unresolved debt. The credit decision records the calculation version it used. Subsequent changes leave that decision evidence and a locked register row intact. The result gives a ratio and residual income for the underwriter's consideration.

**Option 1: resolve and extend.** Use the separately reviewed ability-to-repay determination before using the worksheet to establish a closing control. Add a structured schedule for the unsupported loan cases and verify each affected input when the proposal changes.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.

## t12-atr-qm-evidence-limits

**Issue and effect (as first recorded).** The underwriting record needs the inputs, their source documents, and the act that approved or consummated the same terms. An unresolved point-and-fee year or an unsupported portfolio input can prevent automatic qualification.

**Initial working behavior.** The underwriter selects a current DTI evidence version, identifies the borrowers and reviewed documents, and signs a conclusion against the terms under review. The offer and consummation events link the evidence versions used. The linked document records carry the three-year minimum retention period from consummation.

The portfolio test applies the published 2026 and 2027 points-and-fees tiers to documented points and fees and the separate total loan amount. It reads the latest comparable APR and APOR and supports fixed-rate and documented regular monthly ARM calculations using the full principal and term. The rule leaves cross-year tier selection and a missing asset limit in review. A documented qualifying prior-year asset measure can support an eligible application received before April 1.

Add AR-22 to the Regulation Z regime list when the specification next changes. The Regulation Z mark uses the supported ATR conclusion for covered credit. A borrower can qualify for a supported non-QM offer while portfolio status needs review.

**Option 1: resolve and extend.** The documentary records show what an authorized staff member reviewed. The proof of concept holds document references and source versions. The lender remains responsible for authenticating documents, reproducing their contents, and checking that the points-and-fees classification, assets and count cover the right amounts and affiliates. Step rates and contract schedules without a supported capped monthly rate path require review for portfolio qualification.

Other qualified mortgage categories and automatic monitoring of post-consummation transfers are outside this implementation. An ATR exclusion alone does not establish the HPML qualified mortgage appraisal exemption.

**Option 2: retain the current boundary.** Keep the current boundary in the disposition below. Unsupported cases still need review.

Use the current-data gate checks for the implemented scope. Review unsupported cases and the open year-selection and asset-threshold questions before relying on a portfolio finding. [Ability-to-repay requirements and interpretations](https://www.consumerfinance.gov/rules-policy/regulations/1026/43/) · [Retention requirements](https://www.consumerfinance.gov/rules-policy/regulations/1026/25/)
