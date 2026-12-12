---
gist: "Read me when: you need to correct the decisions, clocks and screen claims found in the role-pilot review, or to build the owner additions of 2026-12-09 (RESPA, Military Lending Act, TRID content, ability to repay, credit structure, screen ideas)."
---

# Demo correctness after the role pilot

The tour works as a demonstration of how a regulatory obligation becomes software. Several normal variations still give the wrong answer. A home on a working farm, a late appraisal waiver and a second consumer each reveal a different failure. Fix those before using a green mark as evidence that the modeled obligations were met.

On 2026-12-09 the owner added work to this plan. The section "Owner decisions of 2026-12-09" gives the additions. The plan now has 68 steps in one chain.

## Review baseline

Reviewed December 8, 2026. The review used revision 3 at `07af711` on PR #7. PR #7 merged during the review. The merged commit, `0b6944a`, has the same Git tree as the reviewed head. Run these steps against the integrated role-pilot code. Recheck a finding if later work changes the same path. [Reviewed PR](https://github.com/dullroar/reg-driven-los-poc/pull/7) · [Pinned source](https://github.com/dullroar/reg-driven-los-poc/tree/07af71183ff4b4f9d75caba6fc31265bb0ed2467)

The review exercised the seeded demo through its web routes as the loan officer, analyst, compliance specialist and examiner. Both reading roles reached the dashboard and the FCA notice reason. The officer and analyst followed a loan to its AR-06 facts. The review inspected the captured dashboard and monitoring access log. It ran 1,283 rule, deadline, notice, acceptance, workflow and report tests and a separate 173-test selection that included the screen helpers. Those selections overlap. These were Windows Python 3.14 diagnostic runs with locally available dependencies. PR #7 records 3,160 tests and eight container walks. The owner audit record says no staff member tried the roles in that audit. [Container record](https://github.com/dullroar/reg-driven-los-poc/blob/07af71183ff4b4f9d75caba6fc31265bb0ed2467/plans/archive/role-pilot/records/container-audit.md) · [Owner audit record](https://github.com/dullroar/reg-driven-los-poc/blob/07af71183ff4b4f9d75caba6fc31265bb0ed2467/plans/archive/role-pilot/records/audit.md)

## Findings that change the demo

| Priority and case | What the current build teaches | Required result and evidence |
| --- | --- | --- |
| High · Farmhouse, personal-purpose proceeds (AR-08) | The spec calls the HMDA transaction test verified. `rules/ar08_hmda.py` checks the proceeds via AR-01, without a property-use test. Its positive consumer home fixture has no land-use evidence. | A dwelling on property used primarily for agriculture can independently exclude the transaction. Ask for the decisive fact. Keep Reg B's separate appraisal and monitoring tests. [Regulation C, comment 3(c)(9)-1](https://www.consumerfinance.gov/rules-policy/regulations/1003/3/#3-c-9) |
| High · Appraisal received near closing (DL-14/14a, G-05) | Section 7.2 expressly leaves the waiver lead time unchecked. `deadlines/notice_clocks.py` waives the waiting row when it sees a waiver. Its test expects that result. A later copy can also look met. | Test the three-business-day waiver limit and narrow clerical exception. Keep prompt delivery, receipt by closing and the independent HPML restriction distinct. Same-day delivery is the demo's policy target. [Regulation B and commentary](https://www.consumerfinance.gov/rules-policy/regulations/1002/14/#14-a-1) · [HPML appraisal copies](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/#35-c-6) |
| High · Two consumers or two requests (AR-17/18, DL-30) | The score notice selects one subject. The deadline has an application subject. The code does not prove each required consumer received the appropriate document. Spec section 8 also presents the no-score exception too broadly. | Use request, consumer and act as the evidence key. Keep separate scores private. Test the limited same-address option for a score-free pricing notice. Preserve the separation between a report used for a denial and a score used for pricing. [Reg V exceptions](https://www.consumerfinance.gov/rules-policy/regulations/1022/74/) · [Multiple consumers](https://www.consumerfinance.gov/rules-policy/regulations/1022/75/#75-c) · [FCRA § 615(a)](https://uscode.house.gov/us/usc/119-134/t15/s1681m/) |
| High · FCA borrower rights after denial (section 7.5) | `reports/regimes.py` can use AR-09's EIR result to mark borrower rights inapplicable. Revision 3 records this as open item 19. Closing and pricing duties can also remain open after the file ends. | Follow each Part 617 trigger. Show a missed written decision notice on a covered file even when no EIR disclosure applies. Preserve actual receipt for the 30-day request-for-review clock. Treat adverse action, withdrawal and reversal separately. [FCA borrower rights, Subpart D](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/pdf/CFR-2025-title12-vol7-part617.pdf) · [Reg V adverse-action exception](https://www.consumerfinance.gov/rules-policy/regulations/1022/74/#74-b) |
| High · One farm loan with several buildings on separate collateral links (AR-16) | The demo turns the insurable-value cap on. `_building_coverage` adds the building limits within one link and caps that link at the loan amount. The spec acknowledges that there is no allocation across links. | For three $100,000 buildings in the agency example, covered by one $150,000 loan, require $150,000 in total with coverage on each building. A different grouping of the same collateral must give the same result. [FCA interagency flood Q&A, Amount 6–7](https://www.fca.gov/bank-oversight/guidance-faqs/flood-insurance) |
| Medium · Empty intake (059) | The API returned 200 for creation with only `channel`, then 200 and `underwriting` for an immediate completion. `services/intake.py::mark_complete` tests the state alone. | Enforce the two minimum facts the owner chose in revision 3. Explain what is missing. The credit decision and TRID application clocks retain their own triggers. [Reg B completed application](https://www.consumerfinance.gov/rules-policy/regulations/1002/2/#2-f) |
| Medium · HMDA submission weekend (081, DL-32) | The spec and `annual_register_due` always use March 1. The running function returned Sunday March 1 for reporting year 2025. | Monday March 2, 2026 is timely. Test a Saturday, Sunday and weekday. Distinguish submission from quarterly recording. [Regulation C § 1003.5(a)(1)(iii)](https://www.consumerfinance.gov/rules-policy/regulations/1003/5/#5-a-1-iii) |
| Medium · Local time and the next action | `web/deps.py::date_time` strips the offset. The real filter displayed `2027-03-04 01:30` for `2027-03-04T01:30:00Z`. The institution clock put that instant on March 3 at 7:30 p.m. Central. The base template also slices the header date. The default dashboard rendered 24 reason sections. Citations there are plain text. | Convert instants, retain calendar dates and distinguish repeated local hours. A red mark should take a keyboard user to that loan's reason, legal source and responsible role. Keep the full list available for examiners. [Screen helpers at review](https://github.com/dullroar/reg-driven-los-poc/blob/07af71183ff4b4f9d75caba6fc31265bb0ed2467/tests/web/test_screen_helpers.py) |

Product paths in the table start at `src/los/`. A direction from an agency, an interpretation, and a stricter institution choice can yield different tests. Keep their sources and effects visible. The sampled legal checks establish the findings above. They do not give a legal opinion on every ID in the inventory.

## What to keep

- The same operations drive the API and the role screens. The officer and examiner can inspect the facts behind a decision. Preserve the rule that the scorecard only recommends. Preserve the restricted monitoring data and the second-person controls.
- The 2026 and 2027 baseline one-unit amounts in the reference table agree with FHFA. Age 35 and 10 years of experience are inclusive in the FCA YBS definitions. The small-farmer amount in the current FCA FAQ is under $350,000. These checks cover the named boundaries only. [FHFA 2026](https://www.fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limit-values-for-2026) · [FHFA 2027](https://www.fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limit-for-2027) · [FCA Bookletter 040](https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf) · [FCA YBS FAQ](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers)
- Keep the draft HMDA export and the summary Loan Estimate and Closing Disclosure labeled at the point of use. A green mark can cover only modeled checks. The HVCRE rule reads a recorded LTV determination. The reference for a real determination includes the corrected Appendix A table and its footnotes. Keep eligibility, territory, attribution, annual inputs and HVCRE as separate claims in the final scope record. [FFIEC filing resources](https://ffiec.cfpb.gov/) · [FCA 2026 correction](https://www.govinfo.gov/content/pkg/FR-2026-01-26/html/2026-01368.htm)
- Keep financial reporting at the documented origination boundary. Booking can show a segment, classification, reconciliation and snapshot. The screen cannot attest to a CECL calculation, Call Report, FATCA classification, or production filing. The existing OI-10 and OI-11 boundaries apply.

## Revision 3 follow-ups

Use the [existing issue](https://github.com/dullroar/reg-driven-los-poc/blob/07af71183ff4b4f9d75caba6fc31265bb0ed2467/docs/spec/issues/s01-spec-revision-3-code-followups.md). Keep its numbers so a future run can reconcile every item.

| Items | Disposition |
| --- | --- |
| 1–5, 10, 17 | Steps s06–s07 cover notice identity, recipients, no-score qualification, trace IDs, timing and report use. General non-notice duty recurrence in item 1 stays open until separately demonstrated. |
| 11, 14–16, 18–19 | Steps s02, s05, s08 and s10 cover completeness, copy timing, rights, marks and official links. |
| 9, 12 | Steps s11–s12 implement and test the full filing-year FIG layout, codes, applicant roles and transmittal sheet. An incomplete or unverified file remains draft. |
| 13 | Step s13 adds the refusal act, second-user control, history and screen. |
| 6–8 | Reuse denial reason mappings needed by the FIG. Keep any remaining model-form wording, narrative provenance and bureau-receipt event tracked. Reopen a remaining item if a featured case misstates its evidence. |

After the owner decisions of 2026-12-09, no item of this table stays open. Step a14 builds the general recurrence of a duty (item 1). Step a15 builds the remainder of items 6 to 8. Step a02 writes a disposition for each of the 20 deferred issue files in `records/issue-dispositions.md`.

### Acceptance for each owner decision

| Item | Step | Observable result |
| --- | --- | --- |
| 10 | s07 | The latest decision names one used report, and a different party has a flagged report. AR-17 and the notice account for both, with the correct recipient and score evidence. |
| 11 | s02 | Without a party or a request the file stays received. The message names each missing item. |
| 12 | s11, s12 | The filing-year guide and independent fixtures cover every field, sequence and code. The file stays draft until validation succeeds. |
| 13 | s13 | A different approver or compliance user refuses the request. Actor, time and reason remain visible. The determination stays effective. |
| 14 | s05 | Add `valuation_copy_prompt_days` with default 0. On-time delivery meets the row. Late delivery marks the row missed and shows its due date and reason. Identify the institution target in the display. |
| 15 | s08 | An ended file drops DL-25. Close DL-30 and the AR-18 task on the applicable facts, including a qualifying § 615(a) notice. Retain other live duties. Test reversal. |
| 16 | s10 | Marks, rationales, deadlines and trace views link each displayed citation to its official source. Test representative statute and regulation links. |
| 17 | s07 | A qualifying score disclosure issued with the § 609(g) disclosure before approval communication and by consummation meets the proper row. The ordinary pricing notice retains its own timing. |
| 18 | s08 | DL-24 and DL-25 leave the closing work list after denial or withdrawal. Prior activity remains in history. |
| 19 | s08 | On a covered ACA application, AR-09 alone cannot turn off borrower rights. Applicable DL-18 through DL-25 rows determine the mark. |

## Owner decisions of 2026-12-09

The owner answered 17 questions on work that the build did not have and that this plan did not have. The record is [reference/owner-decisions.md](./reference/owner-decisions.md). It gives each decision, the steps that build it, and four working readings that the orchestrator proposed. The specification steps mark such text **[P: owner decision 2026-12-09; counsel to confirm]**.

| Decision | Result | Steps |
| --- | --- | --- |
| D-1 | Correct two claims of "done" that have no code: the tolerance calculation (077) and the encryption of the tax ID (177). | a02, t04, z02 |
| D-2 | Report the HPML status while the second appraisal is not decided. | a01, a07 |
| D-3 | Check the evidence of joint intent at the credit decision. | a01, a08 |
| D-4 | Correct the lock of the HMDA quarter. | a01, a05, a06 |
| D-5 | Apply the repayment-source test of AR-13 only to business loans. | a01, a09 |
| D-6 | Ask for a new purpose analysis when the purpose allocation changes. | a01, a10 |
| D-7 | Give seven deadline rows a status after a denial or a withdrawal. Each row follows its own regulation. | a01, a03 |
| D-8 | Build flood escrow with the flood correction. | a01, a04 |
| D-9 | Build the older follow-ups. | a02, a06, a11, a12, a15 |
| D-10 | Share closing costs between loans that close together. Open a new duty when a change makes one. | a02, a13, a14 |
| D-11 | Build the content of the Loan Estimate and the Closing Disclosure, the tolerances, the APR of an irregular loan and the escrow estimate. This work is last. | t01, t03 to t10, t13 |
| D-12 | Build ability to repay and the debt-to-income ratio with the TRID work. | t02, t11, t12 |
| D-13 | Do not build security or access control past the current roles. | None |
| D-14 | Build the 15 screen ideas of the role-pilot container audit. | d01 to d05 |
| D-15 | Humans test the result. Their feedback is a separate plan after this one. | None |
| D-16 | Build guarantees, the organization model, industry codes, HVCRE reclassification and one risk-rating scale. | b01 to b07 |
| D-17 | Bring in RESPA (it is in force) and the Military Lending Act. All other regimes stay out of scope. | c01 to c07 |

## Reference notes

A loop agent has no web access. On 2026-12-09 research agents read the official sources and wrote the notes below. A step names the note and the section that it needs. The notes decide the regulation text in this plan. Each note has a list of its sources, a list of test cases and a section "Not verified". Some steps also read three notes of plan `role-pilot` in `plans/archive/role-pilot/reference/`: the HMDA field list, the role matrix and the screen standard. A specification step marks unverified text **[U]** and writes an issue file for the owner.

| Note | Used by |
| --- | --- |
| [consumer-rule-corrections.md](./reference/consumer-rule-corrections.md) | s01 to s08, a01, a05, a07, a08, a10 |
| [fca-duties-flood-territory-rights.md](./reference/fca-duties-flood-territory-rights.md) | s01, s08, s09, a01 to a04, a09, a11 |
| [hmda-fig-edits.md](./reference/hmda-fig-edits.md) | s11, s12, t10 |
| [fca-credit-structure.md](./reference/fca-credit-structure.md) | a02, a13, b01 to b06 |
| [respa-regulation-x.md](./reference/respa-regulation-x.md) | c01 to c03, t07 |
| [military-lending-act.md](./reference/military-lending-act.md) | c04 to c06 |
| [trid-loan-estimate.md](./reference/trid-loan-estimate.md) | t01, t03, t04, t06, t08 |
| [trid-closing-disclosure.md](./reference/trid-closing-disclosure.md) | t01, t04, t06, t09, t10 |
| [apr-finance-charge-escrow.md](./reference/apr-finance-charge-escrow.md) | t01, t05 to t07 |
| [ability-to-repay-qm.md](./reference/ability-to-repay-qm.md) | t02, t11, t12 |

No person reviewed the notes line by line. Six of the ten research agents stopped at a usage limit after they wrote their file and before their last report. Each file has all its sections. Treat a note as a careful summary and not as legal advice.

## Phases

| Phase | Steps | Content | System-test cycle |
| --- | --- | --- | --- |
| Setup | o00 | A parallel test runner, because each gate runs all tests. | None |
| S and A | s01 to s13, a01 to a16 | The eight findings of the review and the owner decisions D-1 to D-10. | 4 |
| B | b01 to b07 | Credit structure (D-16). | 5 |
| C | c01 to c07 | RESPA and the Military Lending Act (D-17). | 6 |
| D | d01 to d05 | The 15 screen ideas (D-14). | 7 |
| T | t01 to t14 | TRID content and ability to repay (D-11, D-12). | 8 |
| Close | z01, o01, z02, v01, v02 | Revision 4 of the specification, the gist, the reader documents, the last test and the container audit. | 9 |

Each phase starts with a specification step and ends with a checkpoint step. The specification leads the code: only the steps s01, a01, a02, b01, c01, c04, t01, t02 and z01 change the specification file. A code step that finds the specification wrong writes an issue file and builds the more restrictive reading. Step z01 reads each issue file of the run and closes revision 4. The operator copies the specification to the gist one time, in step o01.

Reserved IDs: `AR-20` is RESPA coverage, `AR-21` is Military Lending Act coverage, `AR-22` is ability to repay and the qualified mortgage status. RESPA requirements start at 226. Military Lending Act requirements start at 240. A specification step gives each other new ID the next free number and adds it to `records/new-ids.md`.

## Steps and verification

| Step | Deliverable | Depends on | Who |
| --- | --- | --- | --- |
| [o00-setup](./steps/o00-setup.md) | Add a parallel test runner (operator) | None | operator |
| [s01-spec](./steps/s01-spec.md) | Correct the rule text and the claims the demo makes | o00-setup | agent |
| [a01-spec-decisions](./steps/a01-spec-decisions.md) | Write the owner decisions D-1 to D-8 into the specification | s01-spec | agent |
| [a02-spec-followups](./steps/a02-spec-followups.md) | Write the older follow-ups D-9 and D-10 into the specification, and sweep the claims | a01-spec-decisions | agent |
| [s02-intake](./steps/s02-intake.md) | Stop an empty file from entering underwriting | a02-spec-followups | agent |
| [s03-hmda](./steps/s03-hmda.md) | Decide HMDA coverage from loan purpose and property use | s02-intake | agent |
| [s04-hmda-date](./steps/s04-hmda-date.md) | Correct the annual HMDA submission clock | s03-hmda | agent |
| [s05-valuation](./steps/s05-valuation.md) | Make waiver timing and copy evidence decide the closing gate | s04-hmda-date | agent |
| [s06-score-duty](./steps/s06-score-duty.md) | Track notice duties by credit request and consumer | s05-valuation | agent |
| [s07-score-notice](./steps/s07-score-notice.md) | Send the right notice to each consumer | s06-score-duty | agent |
| [s08-rights](./steps/s08-rights.md) | Keep borrower-rights marks tied to the duties that survive | s07-score-notice | agent |
| [a03-denied-rows](./steps/a03-denied-rows.md) | Give seven deadline rows their status after a denial or a withdrawal | s08-rights | agent |
| [s09-flood](./steps/s09-flood.md) | Apply the flood-insurance minimum once across the loan | a03-denied-rows | agent |
| [a04-flood-escrow](./steps/a04-flood-escrow.md) | Decide flood escrow once for the loan, with each exception of the regulation | s09-flood | agent |
| [s10-screens](./steps/s10-screens.md) | Show the institution's local time and give a usable path from a mark | a04-flood-escrow | agent |
| [s11-fig-layout](./steps/s11-fig-layout.md) | Map every FIG field and code for the filing year | s10-screens | agent |
| [s12-fig-export](./steps/s12-fig-export.md) | Verify the complete register and keep the filing claim accurate | s11-fig-layout | agent |
| [a05-hmda-lock](./steps/a05-hmda-lock.md) | Make the lock of the HMDA quarter read final actions correctly | s12-fig-export | agent |
| [a06-register-lineage](./steps/a06-register-lineage.md) | Keep the version IDs that built each locked register row | a05-hmda-lock | agent |
| [s13-override](./steps/s13-override.md) | Let a second reviewer refuse an override and retain the decision | a06-register-lineage | agent |
| [a07-hpml-status](./steps/a07-hpml-status.md) | Report the HPML status while the second appraisal is not decided | s13-override | agent |
| [a08-joint-intent](./steps/a08-joint-intent.md) | Check the evidence of joint intent at the credit decision | a07-hpml-status | agent |
| [a09-evaluation-type](./steps/a09-evaluation-type.md) | Limit the repayment-source test of AR-13 to business loans | a08-joint-intent | agent |
| [a10-purpose-analysis](./steps/a10-purpose-analysis.md) | Ask for a new purpose analysis when the purpose allocation changes | a09-evaluation-type | agent |
| [a11-ybs-delegation](./steps/a11-ybs-delegation.md) | Classify YBS on evidence of eligibility, and give the seeded decision a delegation | a10-purpose-analysis | agent |
| [a12-completion-events](./steps/a12-completion-events.md) | Add the events and acts that complete seven deadline rows | a11-ybs-delegation | agent |
| [a13-shared-costs](./steps/a13-shared-costs.md) | Share the costs of loans that close together for the effective interest rate | a12-completion-events | agent |
| [a14-duty-recurrence](./steps/a14-duty-recurrence.md) | Open a new duty when a change makes one | a13-shared-costs | agent |
| [a15-notice-followups](./steps/a15-notice-followups.md) | Finish three small follow-ups of the notices and the decision record | a14-duty-recurrence | agent |
| [a16-checkpoint](./steps/a16-checkpoint.md) | Checkpoint A: make the documents, the walks and the system test current after the corrections | a15-notice-followups | agent |
| [b01-spec-credit-structure](./steps/b01-spec-credit-structure.md) | Specify guarantees, the organization, classifications, HVCRE reclassification and the rating scale | a16-checkpoint | agent |
| [b02-guarantees](./steps/b02-guarantees.md) | Record guarantees and apply them to the signature rule and the lending limit | b01-spec-credit-structure | agent |
| [b03-organization](./steps/b03-organization.md) | Record the institution, the office and the originator of an application | b02-guarantees | agent |
| [b04-classification](./steps/b04-classification.md) | Classify each credit request by industry, commodity and business activity | b03-organization | agent |
| [b05-hvcre-reclassification](./steps/b05-hvcre-reclassification.md) | Reclassify an HVCRE exposure with evidence | b04-classification | agent |
| [b06-risk-rating](./steps/b06-risk-rating.md) | Use one risk-rating scale of 14 grades | b05-hvcre-reclassification | agent |
| [b07-checkpoint](./steps/b07-checkpoint.md) | Checkpoint B: make the documents, the walks and the system test current after the credit items | b06-risk-rating | agent |
| [c01-spec-respa](./steps/c01-spec-respa.md) | Specify RESPA (Regulation X) for origination | b07-checkpoint | agent |
| [c02-respa-coverage](./steps/c02-respa-coverage.md) | Decide RESPA coverage and show its compliance mark | c01-spec-respa | agent |
| [c03-respa-duties](./steps/c03-respa-duties.md) | Build the RESPA deadlines, notices and gate conditions of origination | c02-respa-coverage | agent |
| [c04-spec-mla](./steps/c04-spec-mla.md) | Specify the Military Lending Act | c03-respa-duties | agent |
| [c05-mla-coverage](./steps/c05-mla-coverage.md) | Decide Military Lending Act coverage from a recorded covered-borrower check | c04-spec-mla | agent |
| [c06-mla-terms](./steps/c06-mla-terms.md) | Compute the MAPR, block prohibited terms and give the Military Lending Act disclosures | c05-mla-coverage | agent |
| [c07-checkpoint](./steps/c07-checkpoint.md) | Checkpoint C: make the documents, the walks and the system test current after RESPA and the Military Lending Act | c06-mla-terms | agent |
| [d01-plain-rule-pages](./steps/d01-plain-rule-pages.md) | Show a rule in plain words first, and say the next step on a stop screen | c07-checkpoint | agent |
| [d02-tasks-and-actions](./steps/d02-tasks-and-actions.md) | Make open tasks plain, hide acts that a role cannot do, and let a user ask another role | d01-plain-rule-pages | agent |
| [d03-application-lists](./steps/d03-application-lists.md) | List on the application what the product recorded, and name the applications behind a count | d02-tasks-and-actions | agent |
| [d04-form-polish](./steps/d04-form-polish.md) | Make the forms and lists easier to read and safer to use | d03-application-lists | agent |
| [d05-checkpoint](./steps/d05-checkpoint.md) | Checkpoint D: make the job aids and the walks current after the screen changes | d04-form-polish | agent |
| [t01-spec-trid](./steps/t01-spec-trid.md) | Specify the content of the Loan Estimate and the Closing Disclosure, the tolerances, the APR and escrow | d05-checkpoint | agent |
| [t02-spec-atr](./steps/t02-spec-atr.md) | Specify ability to repay, the debt-to-income ratio and the qualified mortgage test | t01-spec-trid | agent |
| [t03-fee-model](./steps/t03-fee-model.md) | Give each fee its section and its tolerance class | t02-spec-atr | agent |
| [t04-tolerance](./steps/t04-tolerance.md) | Compute the closing-cost tolerances and the refund | t03-fee-model | agent |
| [t05-apr-irregular](./steps/t05-apr-irregular.md) | Compute the APR for odd periods, irregular schedules and several advances | t04-tolerance | agent |
| [t06-loan-calculations](./steps/t06-loan-calculations.md) | Compute the finance charge, the amount financed, the total of payments and the projected payments | t05-apr-irregular | agent |
| [t07-escrow-estimate](./steps/t07-escrow-estimate.md) | Estimate the escrow account and apply the escrow limits | t06-loan-calculations | agent |
| [t08-loan-estimate](./steps/t08-loan-estimate.md) | Build the content of the Loan Estimate | t07-escrow-estimate | agent |
| [t09-closing-disclosure](./steps/t09-closing-disclosure.md) | Build the content of the Closing Disclosure and compare it with the Loan Estimate | t08-loan-estimate | agent |
| [t10-hmda-cost-fields](./steps/t10-hmda-cost-fields.md) | Feed the HMDA cost fields from the Closing Disclosure | t09-closing-disclosure | agent |
| [t11-dti](./steps/t11-dti.md) | Compute the debt-to-income ratio and residual income | t10-hmda-cost-fields | agent |
| [t12-atr-qm](./steps/t12-atr-qm.md) | Decide ability to repay and the qualified mortgage status | t11-dti | agent |
| [t13-disclosure-screens](./steps/t13-disclosure-screens.md) | Show the disclosures, the tolerances and the ability-to-repay result to the roles that use them | t12-atr-qm | agent |
| [t14-checkpoint](./steps/t14-checkpoint.md) | Checkpoint T: make the documents, the walks and the system test current after TRID and ability to repay | t13-disclosure-screens | agent |
| [z01-spec-revision](./steps/z01-spec-revision.md) | Close revision 4 of the specification from the issue files of the run | t14-checkpoint | agent |
| [o01-gist](./steps/o01-gist.md) | Publish the approved specification revision | z01-spec-revision | operator |
| [z02-reader-documents](./steps/z02-reader-documents.md) | Make the reader documents say what the product does now | z01-spec-revision | agent |
| [v01-retest](./steps/v01-retest.md) | Run the tour and record what the automated evidence shows | z02-reader-documents, o01-gist | agent |
| [v02-container-audit](./steps/v02-container-audit.md) | Audit the container image (operator) | v01-retest | operator |

The steps run one at a time, in the order of the table. They share the workflow, the API tests, the catalog and the generated documents, so parallel steps would conflict.

Gates:

- The gate of a code step runs a focused test selection and then all repository checks: lint, all tests, the catalog, parameter, rule-read, issue and API-parity checks, the generated API documents, the data dictionary and the system test through the HTTP API.
- The gate of a checkpoint step adds the strict trace checks, the screen captures, the term check, the reader-document checks and the context check. A checkpoint repairs what the phase made stale.
- A gate that selects no test fails.

Keep the current 20-minute tour and reuse its fictional loans. Additional edge cases belong in tests. A green suite, an automated walk and a successful unaided human task are three different pieces of evidence. Record each result separately. This plan gives the first two. The human test is a separate plan (D-15).

## State of `main` when this plan was written

Measured on 2026-12-09:

- `python3 scripts/dev.py check` passed: 3,172 tests in 16 minutes 53 seconds on one process. The same tests passed in 3 minutes 57 seconds on 10 processes. Step o00 makes the parallel run the default.
- `python3 test-cases/run.py` failed one of 30 cases. Case EC-11 did not send the `source` field that a parameter change needs since plan `role-pilot`. CI does not run the system test. The change that added these steps corrected the case: 30 of 30 pass.
- `python3 scripts/check_docs.py reader` failed: two lines of `docs/traceability.md` were stale. `python3 scripts/check_docs.py walkthrough` failed: one code block of `docs/walkthrough/07-a-change-in-the-law.md` was not an exact excerpt. CI does not run these checks. Step a16 repairs both.

## How to run

- Run the plan with the `ralph-looper` driver. Use Codex Terra workers in real time, as the owner requested when the run started. The orchestrator checks the work before the driver runs the gate and merges it.
- Before using a research note for a new rule, check the relevant parts against dated primary sources. Record the result and any limits in `records/`. Keep the original notes. Do not use an unverified reading as a legal claim.
- `loop.yaml` sets one job, four attempts for a step, a step limit of 40 USD and no limit for the run. The owner said that the cost figures of a step are not a constraint. Give the launcher the same step limit (`MAX_STEP_USD=40`).
- In the supervised run, launch one driver iteration at a time. Save each failed gate log before a retry overwrites it. Diagnose the first failure before the second attempt. Before a third attempt, compare the first and second failure causes and record what will change. If the cause repeats, fix it and verify the fix with the smallest useful check before running the full gate again. The attempt count is a backstop. Keep the full gate unchanged.
- Set `PYTEST_DEBUG_TEMPROOT` to a folder on a memory file system. The tests write many small files.
- Runtime output goes to `~/repo-work/reg-driven-los-poc/demo-correctness/`.

The orchestrator does three steps itself, because a loop agent has no permission for them:

| Step | Act |
| --- | --- |
| o00-setup | Add the test dependency and change `scripts/dev.py`, before the first agent step. |
| o01-gist | Copy the specification to the gist after z01, with `python3 scripts/spec_sync.py push`. |
| v02-container-audit | Build the container image and audit each role in a browser, after v01. |

The orchestrator can change a later step while the run continues, when an earlier step shows that the step is wrong. Record such a change in the step file under "Resume notes".

## Risks

- **Length.** The plan has 65 agent steps in one chain, and each gate runs all tests. A step that fails four times stops the chain. The orchestrator then repairs the step or its gate and starts the driver again.
- **The notes.** A wrong line in a reference note becomes a wrong rule with a passing test. The **[U]** marks and the issue files of the specification steps show where the notes were not sure. The human test and counsel are the controls for the remainder.
- **The specification grows.** Revision 4 adds three rules, two regimes and many attributes. Step z01 and the checkpoints keep the catalog, the trace and the generated documents equal to it.
- **Scope of the claim.** The Loan Estimate and the Closing Disclosure of this plan have the content and the calculations of the regulation. They are not the official forms. The product still says so at the point of use.
- **Out of scope.** Security and access control past the current roles (D-13). OFAC, the SAFE Act, the SCRA, state law, CECL, the Call Report, FATCA, a ledger, integrations, a customer portal and servicing (D-17). `goal.md` gives the list.
