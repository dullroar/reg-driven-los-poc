---
id: s01-spec-revision-3-code-followups
spec_ids: ["DL-30", "AR-18", "G-05", "AR-17", "DL-14", "DL-25", "DT-1", "059", "080", "001", "173"]
kind: improvement
status: deferred
---
## What the specification says

Revision 3 states some targets that the code does not build yet. Each one is marked **[U]** or **[P]** in the specification.

## The problem

The specification and the code differ in these places.

## What this step did

It wrote the targets in the specification. It changed no code.

## Proposed change

Follow-ups for code, one item each:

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

## Resolution

Deferred. These items are for the operator to plan as code steps. No code changes in revision 3. Items 10 to 17 were added on 2026-12-08, after the owner decided the ten deferred issues. Items 18 and 19 were added later the same day.

Item 13 is implemented by `s13-override`. The reviewer must be a different user with the Approver or Compliance Specialist role. Approval and refusal are mutually exclusive. A refused request remains in the review history and reports, with the reason, reviewer and time. It no longer counts as pending review and does not resolve the rule itself.

## Notice and provenance checks for items 6 to 8

The [2027 filing guide for fields 68 to 72](https://ffiec.cfpb.gov/documentation/fig/2027/overview) gives up to four distinct principal reason codes. It distinguishes 6 (unverifiable information), 7 (application incomplete) and 8 (mortgage insurance denied). Other uses code 9 and specific text, including all represented Other reasons, within 255 characters. [Regulation B § 1002.9(b)(2)](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#b-2) and [Appendix C](https://www.consumerfinance.gov/rules-policy/regulations/1002/c/) require the application's actual principal reasons. A factor that affects a bureau score is not itself an adverse-action reason unless the creditor actually relied on it in its decision.

The demo maps its nine synthetic score factors to the FIG credit-history category only as actual adopted reasons. This is a project reading, not an official crosswalk listing each synthetic factor. N-01 keeps the specific factor wording. The register only reads the scoped decision, deduplicates the FIG categories in rank order, and records the mapping version in row evidence. A legacy reason that lacks specific facts for the FIG category, such as generic repayment capacity or insufficient information, remains a gap. Old locked register rows and previously sent notices are unchanged.

The draft narrative's fact history identifies the authenticated author as `staff_observed`. A new decision keeps that author's identity when it copies the draft. If the decider supplies a replacement, the replacement keeps the decider's identity. The dedicated draft operation remains the only way to write the application draft. An accepted synthetic credit report now records its receipt in the originating application in the same transaction, with report and party IDs, source, actor, and time. It does not duplicate sensitive report contents.

## Citation source check for item 16

On 2026-12-09, a separate live check retrieved the 23 official CFPB regulation section pages used by the citation resolver. The check inspected the HTML IDs, including `c-1` on § 1002.9 and `3-a-Interp-3` on § 1026.3. It checked the CFPB Regulation B Appendix A and Regulation C Appendix B pages. It also checked the 42 named section anchors in the official 2025 GovInfo title 12 volume 7 HTML. The GovInfo HTML does not identify each paragraph with an anchor, so these links open the section, not a claimed paragraph anchor. Official GovInfo part PDFs for parts 613, 617 and 628 put the part heading on page 1. The official 2024 U.S. Code sections 1681m, 1681g and 6103 HTML and the FCA revised Bookletter 040 were checked separately.

The native request for the eCFR page returned a Federal Register access page. An HTTP 200 for that response is not evidence of the regulation or an anchor. It is not used as a successful link check. The annual GovInfo and U.S. Code editions are dated sources; this check does not verify a different effective date. CFPB paragraphs without a checked HTML ID link to the verified section. Unrecognized citation text remains unlinked and needs a source check; the resolver does not make up an authority or a fragment.

## Screen check for item 16

On 2026-12-09, Chromium at 1280 × 900 verified the path through a red DL-09 mark in a disposable demonstration database. A Compliance Specialist and an Examiner each used Tab and Enter to reach the selected application's reason. Both opened the official CFPB paragraph at `#c-1`, then independently followed the reason's evidence link to the same application's `#deadlines-ecoa` section. A yellow AR-05 mark named the missing term and opened the matching determination for both roles. The Examiner dashboard exposed no write controls.

The time checks compared equivalent UTC and offset inputs across a Chicago calendar boundary, summer and winter. They distinguished the two fall-back times by offset and kept a date-only value unchanged. Notice previews and stored notice viewers identify the simulation without changing the recorded notice text. The official-source mapping checks in CI are offline. The live checks above are separate evidence.

## FIG data layout for items 9 and 12

On 2026-12-09, the published [2026 Filing Instructions Guide](https://ffiec.cfpb.gov/documentation/fig/2026/overview) and [2027 Filing Instructions Guide](https://ffiec.cfpb.gov/documentation/fig/2027/overview) both gave 15 transmittal positions and 110 register positions. Both editions are version 1.0. A comparison of Tables 1 and 2 checked the position, name, type and listed values of each field. Only descriptions and examples at transmittal position 3 and register positions 4, 12 and 25 differ. The layout can share reference data. The edit sets cannot. The 2027 guide adds S303 back and changes V695, among other differences.

The recorded action date selects the reporting year. A year without a supported layout gives no text file. The transmittal uses the recorded institution profile for the reporting year. The system cannot get a missing agency code, contact detail or tax identifier from the lender's type. It does not invent these values.

The register snapshot keeps the indicated applicant role. It does not use the sort order of party identifiers. When the source cannot identify the first co-applicant, the affected fields are gaps. A score or denial reason requires decision evidence for that same credit request. The dated guide governs field values. The [FFIEC filing FAQ](https://ffiec.cfpb.gov/documentation/faq/filing-faq) gives the co-applicant score and model rule for actions 4, 5 and 6. The [Regulation C commentary](https://www.consumerfinance.gov/rules-policy/regulations/1003/4/) gives the conditions for rate spread, terms, cost fields and other values. A rate spread does not depend on an HPML label. An empty but permitted slot is not a missing fact. An exemption code requires eligibility under [§ 1003.3(d)](https://www.consumerfinance.gov/rules-policy/regulations/1003/3/). This step does not apply a partial exemption to the demonstration institution.

When applicable, register fields 73 through 77 need the closing cost or points and fees sources from t10-hmda-cost-fields. Field 80 needs the relied-on debt-to-income ratio from t11-dti. Field 95 needs the originator identifier from b03-organization. These positions have separate gap reasons if the data is not present. A report can use the official not-applicable value when the documented action or facts establish it. Other gaps include unrecorded loan programs, terms without a matching version, uncertain property selection, and a score without proof of use.

A quarter lock preserves stored rows. It does not correct old snapshots or certify a file. The download remains a draft pending s12-fig-export. Examiner output does not reveal monitoring values. The data layout does not claim to run all syntactical, validity, quality or macro quality edits. No file is sent to the filing platform.

## Local FIG review for item 12

The local review names the published syntactical and validity edits it runs for the selected year. It also gives the line, field numbers and reason for each finding. It lists each published syntactical or validity edit that it does not run. It does not run the quality or macro quality edits. It detects identical rows, but it does not claim a complete S305 duplicate-transaction check. Unresolved edits, missing values, invalid values and withheld values keep a download in draft, even after all four quarters are locked.

The [2026 FIG](https://ffiec.cfpb.gov/documentation/fig/2026/overview) lists six syntactical and 118 validity edits. The [2027 FIG](https://ffiec.cfpb.gov/documentation/fig/2027/overview) lists seven syntactical and 118 validity edits. The local review follows the published editions. A separate check of the public [CFPB source revision `66c9bb4`](https://github.com/cfpb/hmda-platform/commit/66c9bb42533f9e21b9e294185ad705bfc16f5091) confirmed that its 2026 engine includes S303 even though the published 2026 guide omits it. The pinned implementation of V695-3 excludes explicit `NA` and `Exempt` from the numeric check in both years. The 2027 edition adds the initial-digit and reserved-value checks for numeric identifiers. The demo institution LEI is not independent filing registration evidence for S303. These source checks do not establish the settings or current behavior of the live platform.

The fixed test examples include an origination, a denial with two applicants and a separate fictional insured credit union. An independent position check reads the test examples without using the product formatter. The fictional credit union supplies simulated evidence for the two preceding years of countable closed-end originations. It elects the exemption for both cost fields 73 and 74, as checked under V712. Other exemption elections and real eligibility verification are outside this fixture. Neither the example nor a passing local check makes the demo lender eligible or ready to file.

Under [Regulation C Appendix B](https://www.consumerfinance.gov/rules-policy/regulations/1003/b/), an electronic application with video is treated as in person. The generic online channel does not prove that a refusal qualifies for a remote non-provision code. Without a more specific record, that code is not used.
