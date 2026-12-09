---
gist: "Read me when: you need to correct the decisions, clocks and screen claims found in the role-pilot review."
---

# Demo correctness after the role pilot

The tour works as a demonstration of how a regulatory obligation becomes software. Several normal variations still give the wrong answer. A home on a working farm, a late appraisal waiver and a second consumer each reveal a different failure. Fix those before using a green mark as evidence that the modeled obligations were met.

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

## Steps and verification

| Step | Deliverable | Depends on |
| --- | --- | --- |
| [s01-spec](./steps/s01-spec.md) | Correct the rule text and the claims the demo makes | None |
| [s02-intake](./steps/s02-intake.md) | Stop an empty file from entering underwriting | s01-spec |
| [s03-hmda](./steps/s03-hmda.md) | Decide HMDA coverage from loan purpose and property use | s02-intake |
| [s04-hmda-date](./steps/s04-hmda-date.md) | Correct the annual HMDA submission clock | s03-hmda |
| [s05-valuation](./steps/s05-valuation.md) | Make waiver timing and copy evidence decide the closing gate | s04-hmda-date |
| [s06-score-duty](./steps/s06-score-duty.md) | Track notice duties by credit request and consumer | s05-valuation |
| [s07-score-notice](./steps/s07-score-notice.md) | Send the right notice to each consumer | s06-score-duty |
| [s08-rights](./steps/s08-rights.md) | Keep borrower-rights marks tied to the duties that survive | s07-score-notice |
| [s09-flood](./steps/s09-flood.md) | Apply the flood-insurance minimum once across the loan | s08-rights |
| [s10-screens](./steps/s10-screens.md) | Show the institution's local time and give a usable path from a mark | s09-flood |
| [s11-fig-layout](./steps/s11-fig-layout.md) | Map the full FIG for the filing year | s10-screens |
| [s12-fig-export](./steps/s12-fig-export.md) | Validate the synthetic register and transmittal file | s11-fig-layout |
| [s13-override](./steps/s13-override.md) | Refuse an override with second-user control and history | s12-fig-export |
| [v01-retest](./steps/v01-retest.md) | Run the tour and record what an independent reader can do | s13-override, o01-gist |
| [o01-gist](./steps/o01-gist.md) | Publish the approved specification revision | s01-spec |

Run the code steps in order. They share workflow, API tests and reference data. The operator can sync the gist after s01 while the code work proceeds. Keep the current 20-minute tour and reuse its fictional loans. Additional edge cases belong in tests. A green suite, an automated walk and a successful unaided human task are three different pieces of evidence. Record each result separately.
