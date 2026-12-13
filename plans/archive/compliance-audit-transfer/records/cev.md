# Collateral evaluation transfer

Source: `04769ee018c048758029502b0461c92fd1ddcf46`, CEV audit,
plan, specification, issue review and owner decisions. The source audit is a
model reading, not legal review. The source plan's no-step entries F02, F04,
F06, F11, F13 and F14 are shared-file work only; they do not waive the
regime steps. The source decisions preserve the 2026-12-10 institution
policy on below-threshold criteria and evaluation age. The source plan changes
the threshold effective-date decision to 1995-01-04; counsel must confirm.

- **CEV-F01 — fixed in part; open boundary.** Requirement 053,
  `src/los/services/valuation.py`, `test_completion_rejects_the_recorded_credit_decider`
  and `test_recorded_credit_decider_cannot_complete_appraisal` reject a
  documented decider whose user maps to the evaluator party. The pre-fix
  service test failed. `audit-cev-transfer-boundaries` records the later
  decision and unmapped-user limits. LOS applies its existing more restrictive
  independence condition to all property, unlike the sibling property-class
  distinction; it does not call the rejection a proven violation.
- **CEV-F02 — fixed in part; assessment limit open.** AR-13 and
  `abundance_of_caution_assessment` on each `collateral_link` retain an
  ordinary appraisal requirement when independent support is unproved. The
  tests `test_abundance_claim_needs_independent_support_assessment`,
  `test_abundance_claim_does_not_apply_when_assessment_is_negative` and
  `test_caution_assessment_and_appraisal_requirement_at_gate` cover missing,
  negative, supported and gate paths. These probes failed before the change.
  The actual review is an asserted reference and conclusions, not machine
  verification; see `audit-cev-transfer-boundaries`. The separate (c)(4)
  statutory-lien path remains distinct. Unlike the sibling result, LOS keeps
  a stricter ordinary appraisal available instead of treating missing
  exemption evidence as a legal violation.
- **CEV-F03 — covered by LOS semantics and open boundary.** AR-13 is an
  evaluation-type determination rather than a compliance finding. The
  completion independence check is an operational stop under 053 and
  `c07-appraiser-desk`; it does not report non-compliance where coverage is
  unknown. It is intentionally more restrictive across property classes.
- **CEV-F04 — policy decision required.** `valuation.py` checks credential
  and attestation but does not check assignment-specific experience or
  education. `test_the_result_of_an_appraisal_needs_the_confirmations` proves
  the existing control, not competence. `audit-cev-transfer-boundaries`
  records the § 614.4267(b) gap and selection-policy limit for owner review.
- **CEV-F05 — outside LOS scope.** AR-13 reads loan or commitment amounts;
  `tests/rules/test_ar13.py` covers loan thresholds and fallback. The LOS is
  an origination system, not a lease or pool transaction evaluator. Do not
  use its loan-amount rule for the sibling's lease or pool cases.
- **CEV-F06 — policy decision required.** `valuation.effective_date` is
  recorded but completion does not require it. `test_complete_valuation_sets_time_and_records_ev08`
  records the effective date and proves completion time separately.
  `audit-cev-transfer-boundaries` records the missing date-of-value and
  report-content control. `value_basis` means as-is/as-completed/as-stabilized;
  it does not establish the regulatory market-value basis.
- **CEV-F07 — covered in part; open boundary.** AR-13 names 614.4240(e),
  614.4260(b), (c), and 614.4265(c); 053 cites 614.4255. The sibling's
  duplicated catalog quotations are not LOS output. The new issue names
  614.4240(a), 614.4250(a) and 614.4267(b); evaluator competence is not yet
  verified. No claim of complete citation coverage is made.
- **CEV-F08 — covered in part.** `_requirement_text` states transaction value
  and threshold, and the result distinguishes appraisal from valuation.
  LOS does not implement the sibling officer-role evaluator. The G-03 API
  regression now rejects an explicitly non-appraisal kind when an appraisal
  is required. Absent-kind legacy evidence remains open in the issue.
- **CEV-F09 — outside modeled content; decision required.** LOS stores
  `approaches_used` and `approaches_excluded_reason`, but does not evaluate
  personal-property content or reconciliation. It therefore does not implement
  the sibling's disputed content failures. See `audit-cev-transfer-boundaries`
  for the report-review limit; preserve the sibling decision that a reason is
  not required for a not-appropriate subject and one approach needs no
  reconciliation. The earlier personal-content owner reading stays subject to
  counsel confirmation.
- **CEV-F10 — open boundary.** `audit-cev-transfer-boundaries` names the FCA
  required appraisal, credentials, USPAP, report inspection and statutory LTV
  limits. The LOS compliance report is not a full report-content evaluator.
- **CEV-F11 — covered in part; source difference visible.** AR-13 checks the
  documented FCA business category and the actual repayment source; see
  `tests/rules/test_ar13.py` and `systest-o4-consumer-repayment-source`.
  The sibling sample-file correction is outside LOS. LOS does not infer that
  a farmer's consumer-purpose loan qualifies from a borrower category alone.
  Counsel must confirm that the recorded LOS category and purpose establish
  the source decision's business-activity reading.
- **CEV-F12 — covered in part.** AR-13 provides link subject, transaction
  value, outcome and rationale through determinations; the API regression
  shows the missing support reference. It does not produce the sibling's
  report-content findings. Requirement 053 and the issue define that limit.
- **CEV-F13 — covered in part, other probes outside scope.** AR-13 tests its
  loan thresholds and business exemption; the new tests cover recorded
  independent support and decision-maker conflict. Lease, personal-content
  and fee-appraiser classification probes are not modeled. Their absence is
  not evidence of compliance; see the issue.
- **CEV-F14 — covered in part; open boundary.** AR-13 separates non-real
  property, checks thresholds and supports multiple collateral links; G-03
  now rejects an explicit non-appraisal kind. Credential state and evaluator
  role conflicts are not independently verified. The sibling sample dates,
  schema and pack classification are not LOS artifacts. LOS parameters are
  dated; historical threshold applicability requires its own authority review.

## Named source issues

The no-consumer-purpose issue is resolved only for evaluation coverage; it is
not a blanket business-loan exemption (F11). Institution policies and periodic
inspections remain institution/servicing scope. FCA-required appraisals,
section 1.10(a) LTV, USPAP and credential verification remain open in
`audit-cev-transfer-boundaries`. The source evaluator-interest, director and
officer issues concern property-class rules; LOS keeps the documented more
restrictive completion stop rather than adopting the sibling class outcomes.
The source non-recorded kind, unnamed exception, absent evaluation and unknown
appraisal-scope issues are not declared compliant: LOS uses its recorded
claim, determination and operational gate, with legacy-kind and report limits
in the issue. The source personal-content and cross-institution fee-appraiser
questions are not modeled. The source older-threshold question was resolved in
the follow-up plan as above, but historical LOS use remains to verify.

## Joined checkpoint

The full suite at `081c4cf` passed on 2026-12-12.
`LOS_TEST_PROCESSES=6 python3 scripts/dev.py check` passed 26 catalog
tests, 4,982 other tests, and 23 subtests. The synthetic HTTP system test
passed all 68 cases with 3,326 API calls.

## Rule version provenance

AR-13 changed in this transfer. Its registered version is 2, up from the
implicit version 1 at `e0c2306`. A rule run stores a new determination and
supersedes the earlier current determination, even when its result is unchanged.
Previously approved overrides stay with the earlier determination. Relying on
an override for the new determination requires a new review. Origination snapshots retain
their recorded determination ID and version.

The unchanged step gate passed on 2026-12-12 with 85 tests and 139 issue files
after updating the version. Another 100 closing, gate and engine tests passed.
