# Changelog of the specification

Newest first. Each line names the issue files (in `issues/`) that caused the change.

## Revision 5 (2026-12-12)

- Reconcile the 346 source findings across 18 sibling regimes and the auditor with the LOS's 15-regime catalog; retain open evidence and policy boundaries and all existing requirement IDs. (audit-cross-regime-evidence)
- Describe request-scoped eligibility, valuations, borrower rights, flood coverage and notices, and their distinct documentary limits. (audit-elig-transfer-boundaries, audit-cev-transfer-boundaries, audit-brr-transfer-boundaries, audit-fzd-transfer-boundaries)
- Describe HMDA lock and FIG review, restricted monitoring, YBS dates and reporting, HVCRE evidence, RESPA timing, E-SIGN delivery and examiner comparisons at their implemented boundaries. (audit-hmda-transfer-boundaries, audit-vmi-transfer-boundaries, audit-ybs-classification-evidence, audit-respa-transfer-boundaries, audit-esign-delivery-evidence, audit-cross-regime-evidence)

## Revision 4 (2026-12-09)

- Close the revision review with 240 numbered requirements, 22 rules, 45 deadline IDs, 8 gates and 94 acceptance cases. Add AR-22 to the Regulation Z regime list. Correct obsolete claims that FIG mapping and irregular APR are wholly absent; retain their bounded implementation and human review limits. (t12-atr-qm-evidence-limits, c14-reports-hmda-codes, t01-trid-unverified)
- Defer unresolved evidence and policy questions. Preserve the current restrictive readings for flood reuse, score use, borrower rights, tolerance, disclosures, escrow, HMDA and DTI. The issue resolutions and `plans/archive/demo-correctness/records/owner-to-decide.md` record the questions and effects. (a03-prior-flood-proof, s01-spec-corrections, s06-score-duty-basis, s07-score-evidence-limits, s08-part617-authority, t04-tolerance-review-boundaries, t06-calculation-scope, t06-finance-charge-evidence-limits, t07-escrow-payment-evidence, t08-credit-revision-row, t08-historical-offer-boundary, t09-closing-disclosure-evidence-limits, t09-closing-disclosure-settlement-evidence, t10-hmda-cost-evidence-limits, t11-dti-evidence-limits)

- Specify AR-22, ATR evidence, DTI and residual income, portfolio QM, thresholds and retention. Reserve AT-81 through AT-94; retain implementation deferrals. (t02-atr-unverified)

- Specify planned TRID content, fee tolerance, APR and escrow evidence, corrected-disclosure comparisons and written-list timing. Specify standard and alternative cash-to-close rows and change statements. Reserve AT-61 through AT-80. Existing demonstrations and deferred implementation remain identified. (c10-notices-rest-n08-content-deferred, c01-calc-apr-scope, t01-trid-unverified)

- Specify bounded MLA coverage, evidence, MAPR and disclosure requirements; reserve AR-21, DL-41, N-20 and AT-54–60. (c04-mla-counsel)

- Specify request-scoped RESPA coverage and separate origination duties, source and simulated-delivery boundaries; reserve AR-20, DL-35–40, N-14–19 and AT-47–53. (c01-respa-evidence-and-scope)

- Specify bounded guarantee attribution, origination office and originator evidence, local activity classification, HVCRE reclassification and separate rating dimensions. Add EV-20 and AT-41 through AT-46. Keep existing deferrals until the later implementation steps have evidence. (b01-guarantee-attribution, b01-hvcre-other-risk-weights, b01-specialized-classification, c08-decision-risk-rating-scale, b01-lgd-calibration)

- Correct YBS scope, define completion evidence and recurring duty identity, shared EIR allocation and locked-row lineage, and add the separate HMDA property-use fact. (a02-spec-followups)

- Apply owner decisions D-1 to D-8: tax ID deferral, independent HPML results, joint intent, HMDA lock, FCA evaluation, stale analysis, seven duty transitions and policy-specific flood escrow. Source qualifications and remaining questions are in `plans/archive/demo-correctness/records/a01-source-audit.md`. (a01-spec-decisions)

- Correct AR-08, AR-16 to AR-18, DL-14, DL-30, DL-32, borrower-rights coverage and notice recipients. The source review and case inputs are in `plans/archive/demo-correctness/records/s01-source-audit.md`. (s01-spec-corrections)
- Requirement 077 has a bounded tolerance implementation from `t04-tolerance`; unresolved cases remain in review. Requirement 177 is not built; `a01-spec-decisions` records its deferral. **[P: owner decision 2026-12-09; counsel to confirm]**

## Revision 3 (2026-12-08)

No ID was added, removed or renumbered. No duty was removed.

- 3.3: `application_number`, `assigned_officer_user_id`, `assigned_csr_user_id`. (c04-application-number, c03-assignment)
- 3.5: evaluator independence, conditions to complete a valuation, what an appraiser sees. (c07-appraiser-desk)
- 3.6: request for a credit report; record of the reports used. (d01-bureau, d03-report-use)
- 3.7: `used_credit_report_id`, `used_credit_score_id`. (d03-report-use)
- 3.11: the scored path, `decision_basis`, `credit_narrative`, `credit_reports_used`. (d04-scorecard, d03-report-use)
- 4: a `DenialReason` code for each key factor; the HMDA register file with absent values. (d04-scorecard, e05-hmda-lar-file)
- 5: AR-14 is `not_applicable` for a consumer loan; the reading of report use. (b05-ar14-consumer, d03-report-use)
- 7.2: one row for a duty that starts from a state. (b02-deadline-rows-once)
- 7.2: rows at consummation; DL-03 is a dated duty; stop evidence for DL-14b and DL-16. (b03-deadlines-final-status)
- 7.2: the timing of the credit score disclosure for DL-30 (first as an open question; decided 2026-12-08, see below). (d06-score-notices)
- 7.3: G-05 adds DL-30 to its list, and DL-33 and DL-34; G-07 asks for YBS flags when AR-14 applies. (b03-deadlines-final-status, b05-ar14-consumer)
- 7.4: full map of acts and roles; read-only access; the appraiser. (c01-roles, c02-operation-roles)
- New 7.5: compliance marks and regimes. (e01-regime-status)
- 8: the risk-based pricing notice and the credit score disclosure, with no ID. (d06-score-notices)
- 9: a record with no retention class has no disposal date. (k01-walk-findings-fca-retention)
- Part III: working answers for OI-10 and OI-11 from decision D-8 of the plan role-pilot.

The owner decided the ten deferred issues on 2026-12-08. The decisions are in the specification, marked **[P: owner decision 2026-12-08; counsel to confirm]**. The lines below are these changes:

- 1.2: new parameter `valuation_copy_prompt_days`, default 0. 7.2: "promptly" for the copy of DL-14; a delivery after the completion date plus that number of days is `missed`. (k01-walk-findings-late-copy-status)
- 3.3: before a user marks an application complete, the system requires at least one party and one credit request. A checklist of the institution is a later step. (k01-walk-findings-complete-application)
- 3.5: the citation of independence, § 614.4255, is checked against 12 CFR part 614 on 2026-12-08 **[V]**. What the appraiser sees is an institution choice that supports § 614.4250(a)(7); the paragraph does not require it. The certification of `no_target_value_certification` has the text of (a)(7). (c07-appraiser-desk)
- 3.9: a second user can refuse an override request; the record keeps the user, the time and the reason, and the request stays in the history. 7.4: new row for the refusal. (k01-walk-findings-override-refusal)
- 3.9 and 7.5: each citation that the product shows links to an official public source. (k01-walk-findings-regulation-text)
- 3.11 (CD-2) and 7.4: choosing the valuation that a decision relies on is part of the duty to order it. (k01-walk-findings-valuation-order-duty)
- 4 and Part III (OI-09): the HMDA register must keep each field of the Filing Instructions Guide. The lists are added after a check against the current guide; until then the file is not ready to file. Scope limitations has a note. (e05-hmda-lar-file)
- 5: AR-17 includes each report that the latest decision names and each report of any party with `used_in_decision` true; the open question is removed. (d03-report-use)
- 7.2, 7.3 and 8: the credit score disclosure of § 1022.74(d) has its own timing (§ 1022.74(d)(3) **[V]**) for DL-30, also before the approval is communicated. The risk-based pricing notice keeps the rule of DL-30. This replaces the open question. (d06-score-notices)
- 7.2: after a denial or a withdrawal, DL-25 is `not_applicable` (no closing; § 617.7200 **[V]**), and DL-30 is `not_applicable` after an adverse action notice under section 615(a) of the FCRA (§ 1022.74(b) **[V]**). This does not remove a duty: DL-25 is due no later than loan closing, and no loan closes; § 1022.74(b) requires no risk-based pricing notice once the adverse action notice is given. The duties that stay due are named (copies of valuations, the notice of action, the clocks of the review, the register duties). Due notices show on a work list (owner decision 2026-12-07). (k01-walk-findings-denied-closing-duties)
- 9: the FCA disclosures are kept with no disposal date until the institution sets a class and a period; the tag changes from **[P: open]** to the owner decision. (k01-walk-findings-fca-retention)
- 7.2: after a denial or a withdrawal, DL-24 is also `not_applicable` (owner decision 2026-12-08; the duty is due no later than loan closing, § 617.7105). (k01-walk-findings-denied-closing-duties)
- 7.5: `fca_borrower_rights` applies to each application of the institution, an ACA; each of DL-18 to DL-25 applies by its own trigger under part 617 (owner decision 2026-12-08). (e01-regime-status)

No duty was removed. Follow-ups for code are in `issues/s01-spec-revision-3-code-followups.md` (items 10 to 19 are new). Revision 3 also notes that some follow-ups of revision 2 are now built: AR-14 for consumer loans, DL-30 at the closing gate, and the record of report use.

## Revision 2 (2026-12-04)

No ID was added, removed or renumbered.

- New section "Proven by a reference implementation" near the top: this repository, what it defers, and that the Part III answers are working assumptions.
- 6.2 and 7.2: the send of EV-11 stops DL-08, not EV-10. (f03-review-deadlines-action-notice)
- 7.2: DL-19 counts from receipt only; the fallback to the send day is removed. (f03-review-deadlines-review-receipt)
- 7.2: readings for DL-20, DL-21, DL-23 and the evaluator list receipt. (f03-review-deadlines-review-events)
- 7.2: the settlement event date of DL-07b. (f03-review-deadlines-settlement-event)
- 7.2: the evidence that rules out shopping for DL-03. (f03-review-deadlines-shopping-evidence)
- 7.2: clocks with no stop evidence stay open. (f03-review-deadlines-completion-evidence)
- 7.2: the event that proves communication of the approval for DL-30. (f01-review-rules-consumer-risk-pricing-gate)
- 7.3: G-03 for a denial; DL-30 in G-05; G-06 and IC-2. (f04-review-workflow-denial-gate, f01-review-rules-consumer-risk-pricing-gate, f04-review-workflow-disbursement-separation)
- New 7.4: roles of the acts. (f03-review-deadlines-condition-roles, f07-review-api-act-roles)
- 4: party role `territory_notice_institution`; `similar_entity_participation` is not granted. (f06-review-notices-web-territory-recipient, f02-review-rules-fca-similar-entity)
- 5: readings for AR-09, AR-10, AR-12, AR-14, AR-16, AR-17 and AR-18. (f01-review-rules-consumer-eir-shared-costs, f02-review-rules-fca-similar-entity, f02-review-rules-fca-financed-location, e01-seed-consumer-ar14-consumer-loan, f02-review-rules-fca-shared-farm-income, f02-review-rules-fca-flood-building-data, f01-review-rules-consumer-report-use)
- 10: IC-1 known history; IC-2 compensating control; IC-4 locked rows. (e07-controls-seed-decision-has-no-delegation, f04-review-workflow-disbursement-separation, f05-review-data-controls-report-lineage)
- 11: AT-14 Given. (e05-acceptance-fca-at14-business-exemption)
- Scope limitations: requirements out of scope for a first release. (e08-traceability-call-report-and-reconciliation-out-of-scope, e08-traceability-cecl-fatca-hvcre-out-of-scope, e08-traceability-hmda-and-origination-fields-out-of-scope)
- Rejected, no change: the loader fault, already fixed in code. (e02-seed-agricultural-loader-rejects-expected-csv)

Follow-ups for code are in `issues/g01-spec-revision-2-code-followups.md`. Issues that c20 deferred: the code now skips `expected.csv`; the other c20 follow-ups are not part of this revision.

## Revision 1 (2026-12-04)

No ID was added, removed or renumbered.

Section 0.3 and section 3 (data):

- New types `Int`, `Bool`, `Year`, `Decimal`, `Record`. A list is a `Record`. `Ref`, `Document` and `Communication` mean `Id`. (a01-catalog-table-cell-types)
- Each cell of 3.5 and 3.7 has its own type. (a01-catalog-table-cell-types)
- ID attributes are keys, not facts. (a01-catalog-policy-and-identity)
- The record `policy` of 3.12 is the entity `INSURANCE_POLICY` with its own attributes. (a01-catalog-policy-and-identity, c13-closing-closing-facts)
- 3.13 has tables for `LOAN` and `DISBURSEMENT` with type, class and requirement. It names the requirements that a report computes. (a01-catalog-loan-requirements, c13-closing-closing-facts)
- 3.13 gives the content shape of the origination snapshot. (c14-reports-snapshot-shape)
- New 3.14 lists the 46 attributes that the rules and gates read. (a09-rules-base-rule-attributes, c06-deadlines-conditions-readings)
- 3.11: new attribute `reasons_reviewed_by`; the rating scale is set by the institution; a committee decision is an event, not a `credit_decision`. (c12-gates-decision-reasons-reviewed-by, c08-decision-risk-rating-scale, c17-services-review-committee-decision-record)
- 3.7: table of the derivation of `finance_charge` and `origination_charge_for_eir`. (c16-services-intake-finance-charge-simplified)

Section 1 and section 4:

- New institution parameter `institution_address`. (c09-notices-core-creditor-address-and-receipt-event, c17-services-review-deadline-events)
- Working values for the four periods that the regulations leave open. (a03-institution-institution-choices)
- Section 4 has code sets for every `Code` attribute that had none, and `party.farming_posture`. (a01-catalog-code-values-missing, a09-rules-base-rule-attributes)

Sections 5 to 9:

- AR-06: the rule for a mixed application. (b06-ar06-reg-b-notice-regime-mixed-application)
- AR-18: the institution uses the score disclosure exception when the facts prove it. (b18-ar18-risk-based-pricing-score-exception)
- 6.2: event types without an EV ID, with their payload keys; EV-11 can occur twice (send and receipt). (c05-deadlines-notice-clocks-event-names-and-readings, c09-notices-core-creditor-address-and-receipt-event, c17-services-review-deadline-events)
- 7.1: the observed holiday in BD-G and BD-P. (a08-calendars-observed-holiday-definition)
- 7.2: readings of the engine for DL-04, DL-14, DL-14a, DL-15, DL-19, DL-27, DL-32, DL-33 and for a rule with no determination. (c04-deadlines-engine-receipt-and-missing-determination, c05-deadlines-notice-clocks-event-names-and-readings, c06-deadlines-conditions-readings, c17-services-review-deadline-events)
- 8: readings for N-01, N-04, N-06, N-07, N-08, N-09 and the meaning of "consumer" in N-R3. (c09-notices-core-creditor-address-and-receipt-event, c10-notices-rest-n04-n06-readings, c10-notices-rest-n07-model-clause-compare, c10-notices-rest-n08-content-deferred, c17-services-review-committee-decision-record)
- 9: readings for the retention periods. (c15-retention-periods)

API and screen steps:

- AR-14: `gross_cash_farm_income` is derived from the income lines; an override needs a second approver. (h09-headless-scenario-derived-income-and-conditions)
- 7.2: the act that meets a condition is the plain event, recorded through `deadlines.record_condition`. (h09-headless-scenario-derived-income-and-conditions)
- 3.11: the caller gives the standard results; exceptions and compensating controls are recorded as acts. (h05-api-decision-missing-service-functions, h05a-decision-services-no-standards-code)
- Deferred, no change: the notice address and demonstration data (h09-headless-scenario-notice-of-action-address), the catalog entity rows and test count (h05a-decision-services-entities-not-in-touches, h05a-decision-services-catalog-test-counts-entities).

Part III:

- Working answers for OI-01 to OI-08, OI-09 to OI-11, OI-12, OI-13 and OI-14, each marked "adopted for the proof of concept; counsel to confirm". No question is closed. (a03-institution-legal-interpretation, a03-institution-institution-facts, a03-institution-institution-choices)
- A note on the two known limits: the HMDA code mapping and the APR for irregular periods. (c14-reports-hmda-codes, c01-calc-apr-scope)

Issues that this revision defers, and the follow-up issues, are in the `## Resolution` section of each issue file. The follow-up issues are `c20-spec-revision-1-*.md`.
