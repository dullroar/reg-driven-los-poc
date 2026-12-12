# Cycle 9 reconciliation

2026-12-12. The numbered items below follow the [revision 3 issue](../../../../docs/spec/issues/s01-spec-revision-3-code-followups.md) and the [plan](../plan.md). The expected results come from those records and revision 4. The [HTTP run](../../../../test-cases/results/cycle-9-run.md) records the observed results. Controlled tests and browser checks are identified where they provide different evidence.

## Revision 3 follow-ups

| Item | Expected result and evidence |
| --- | --- |
| 1 | A second flood building needs a new DL-26 and the old notice cannot satisfy it (DC-D10). A move from N-13 to score-free N-12 needs a new DL-30, even with an earlier sent N-13. The previous occurrence remains met in history (C9-SCORE-17). |
| 2 | Two credit requests generate separately keyed DL-30 occurrences, with the matching request and consumer on each act (DC-F03). |
| 3 | Consumers with scores receive separate score documents (DC-F03). Two consumers at one documented address may receive a joint score-free N-12. Different addresses or a score in the notice prevent that joint route (C9-SCORE-03). |
| 4 | N-13(f) needs the regular-agency no-score result, usual practice, timing evidence and no score obtained elsewhere. C9-SCORE-04 refuses incomplete or contrary evidence and verifies the resulting consumer, agency and dispute wording on qualified evidence. |
| 5 | The sent artifacts and duties retain the independently expected N-12 or N-13 ID for each route (C9-SCORE-17, C9-SCORE-04, C9-SCORE-03 and DC-F03). The strict trace check verifies the two identifiers. |
| 6 | An adopted key factor changes the specific reasons, the notice uses its adopted wording, and the closed-end FIG denial fields 68–72 contain `3` followed by four empty values on the documented credit-history denial (RC-05, CB-03). |
| 7 | A retained draft identifies the analyst who wrote it. A replacement records the decider as author and retains the new text (DC-D09). |
| 8 | The fictional bureau receipt records the application, consumer and report ID. The event excludes the score and tax ID (DC-D09). |
| 9 | The applicant and co-applicant occupy distinct FIG score positions, the actual originator reaches field 95, and the annual transmittal retains the reporting name, year and blank unresolved contact (CB-03). |
| 10 | The decision's named report and the other consumer's flagged report both reach AR-17. Each notice has the right recipient, used report and selected score (C9-FCRA-10). |
| 11 | Missing party or credit request keeps intake received. DC-F06 checks both missing items, a request-only file and a party-only file before successful completion with both facts. |
| 12 | CB-03 expects the filing-year line length, applicant roles, selected fields, independent denial code and transmittal positions. Controlled fixtures check the dated layout, golden lines, monitored values and local edits in `tests/reports/test_hmda_fig_*.py`. The demo file stays draft. |
| 13 | Only a separate eligible approver or compliance user can refuse. The actor, time and reason survive, the determination remains effective, and the refused request cannot be approved later (DC-R13). |
| 14 | Under the demo's default same-day prompt target, delivery on completion day meets the duty and later delivery misses it. The response retains the due date and institutional target (DC-F02). |
| 15 | DL-25 leaves the work list on denial. Denial alone can leave a pricing duty or unresolved AR-18 task open. A qualifying FCRA notice ends it, reversal opens a new occurrence or task, and prior history survives (DC-D07, DC-D09, C9-SCORE-15, C9-SCORE-TASK). |
| 16 | The Examiner and Compliance Specialist receive the same reason evidence. The public resolver returns the expected official Regulation B paragraph and FCRA statute links (DC-F08). The trace and dashboard web tests check representative rendered links. |
| 17 | The modeled N-13 section 609(g) route meets the score duty before approval communication. Ordinary N-12 is refused before approval communication and meets its own duty on a separate send (C9-SCORE-17). Controlled delivery tests cover the consummation boundary. The HTTP case does not independently observe a separate delivery of section 609(g) material. |
| 18 | Denial and withdrawal remove future DL-24 and DL-25 closing actions. Prior completed evidence remains visible (DC-D07, DC-D09). |
| 19 | A covered consumer producer without an EIR obligation retains the applicable FCA borrower rights. The missed decision notice and the review clock based on actual receipt are independent evidence (DC-F04). |

## Role-pilot findings

| Finding | Expected result and evidence |
| --- | --- |
| Farmhouse and proceeds | Primary agricultural property use can exclude HMDA even with personal proceeds. Missing evidence holds AR-08 open. Reg B appraisal and monitoring continue to follow their own facts (DC-F01). |
| Copy close to closing | A late waiver cannot skip the waiting period. Prompt delivery, receipt by closing and the independent HPML condition retain their own evidence (DC-F02). The controlled valuation suite covers the narrow later clerical revision. |
| Two consumers or requests | Duties and sends retain the request and consumer. Individual scores stay separate, with the qualified same-address score-free exception checked separately (DC-F03, C9-SCORE-03, C9-SCORE-04, C9-SCORE-17, C9-FCRA-10). |
| FCA rights after denial | EIR applicability cannot cancel the rights. Receipt starts the review clock, closing-only rows end, and applicable pricing history survives withdrawal, denial and reversal (DC-F04, DC-D07, DC-D09, C9-SCORE-15, C9-SCORE-TASK). |
| Several buildings | The agency example requires a total of $150,000 and cover on each of three buildings. Splitting the collateral links does not change the total (DC-F05). |
| Empty intake | The file stays received until it has both facts. The message identifies the missing inputs (DC-F06). |
| Annual weekend | External evidence for March 2, 2026 and March 3, 2031 is timely. A later weekday is missed. Evidence and retry are scoped to the selected reporting year (DC-F07). |
| Local time and next action | The API preserves the instant and repeated-hour offsets. The public reason and source agree across the two reading roles (DC-F08). The walk, representative dashboard and `tests/web/test_screen_helpers.py` cover local display, reason links and next actions. |

## Owner decisions

| Decision | Expected result and evidence |
| --- | --- |
| D-1 | Requirement 077 now has a modeled tolerance calculation and cure (CT-01). Requirement 177 remains deferred in `docs/spec/deferred.csv`. Tests using fictional identifiers establish only the modeled controls. |
| D-2 | HPML price status is visible with an unresolved second appraisal (DC-D02). |
| D-3 | Approval needs timely joint-intent evidence scoped to the parties (DC-D03). |
| D-4 | An unresolved AR-08 prevents locking. A documented final action can be locked, and a subsequent underlying fact edit cannot change the frozen row (DC-D04). Controlled lineage tests verify exact captured versions and contradictory workflow states. |
| D-5 | AR-13 uses the repayment-source test for the business branch. A consumer branch follows its separate valuation classification (DC-D05). |
| D-6 | Changed purpose allocation requires a review of the new facts and a current analysis (DC-D06). |
| D-7 | Future conditions leave the work list according to the specific trigger, while actual completed evidence survives (DC-D07, DC-D09, C9-SCORE-15). Controlled gate and deadline tests exercise branch-specific evidence. |
| D-8 | Loan-wide flood coverage and separately scoped escrow exceptions retain their own limit, policy facts and notices (DC-F05, DC-D08). |
| D-9 | The 19 numbered items above and the [issue dispositions](./issue-dispositions.md) record the old follow-ups. DC-D09 also verifies the YBS consumer-producer branch and new completion evidence. |
| D-10 | Shared costs are allocated across the proper loans, and a newly added building triggers an additional duty (DC-D10). |
| D-11 | The system can calculate the tolerance refund and document delivery, model an irregular APR and reset the waiting period for a qualifying corrected CD (CT-01–CT-03). Controlled disclosure and escrow tests check numerical and content branches. Stop 6 verifies the modeled LE/CD content and links for the same request. |
| D-12 | Verified repayment inputs produce the expected ratio. A non-QM result still carries its own ATR conclusion (CT-04, CT-05). |
| D-13 | Existing role boundaries apply. The role tests and examiner walk exercise read access and withholding of monitoring values. The demo uses a role selector and fictional data. |
| D-14 | The [15 screen ideas](./screen-ideas.md) map to focused web tests. The job-aid walks exercise the current demonstration. |
| D-15 | The program and container results are automated. Human usability remains unverified. |
| D-16 | Guarantee amount and release, originator roles, classification evidence, HVCRE reclassification and independent delegated grade each have HTTP evidence (CB-02–CB-06). |
| D-17 | RESPA origination applies to the documented mortgage route and exempts documented agricultural operating credit. MLA blocks the supported above-limit covered offer and distinguishes the dwelling exclusion (CC-01–CC-04). |

## Evidence limits

DC-F02 reproduces HTTP 422 on later valuation completion and verifies there is no new EV-08. The positive clerical-revision calculation is a controlled test with an established later event. DC-F07 records already-filed external evidence. The missing institution-year event means this run cannot start a DL-32 occurrence through HTTP. The [revision 4 code follow-ups](./code-defects.md) also record the exact tolerance credit evidence and prior flood reuse limits. The demo screens retain the relevant hold, review or draft. These deferred paths do not carry a production, filing, or complete-validation claim.
