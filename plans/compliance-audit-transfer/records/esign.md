# Electronic delivery transfer

Source: `04769ee018c048758029502b0461c92fd1ddcf46`, ESIGN audit,
plan, specification and source issue review. The sibling audit is a model
reading, not legal review. Its no-step items F01, F05, F06, F07, F10, F17
and F18 concern shared artifacts; they do not waive the regime work.
`audit-esign-delivery-evidence` records the LOS interpretation and limits.

- **ESIGN-F01 — fixed in part.** `send._consumer_scope` uses the individual
  recipient and the AR-01 purpose. Unknown or mixed application scope uses
  consumer safeguards. `test_nonconsumer_individual_uses_agreement_and_not_consumer_proof`
  tests the agricultural case. Entity and nonconsumer agreement is a separate
  LOS policy, not consumer consent or a current part 609 citation. Request-level
  scope and legal-representative handling remain open in the issue.
- **ESIGN-F02 — fixed in part.** `send._delivery_evidence` checks the change,
  revised hardware statement and later confirmation before the send. The
  `test_material_change_needs_revised_statement_and_new_confirmation` probe
  checks the earlier-statement failure and a supported renewal. The input
  records a material-risk conclusion; it does not independently decide risk.
- **ESIGN-F03 — fixed in part.** Statements must precede consent; confirmation
  and agreement must precede delivery. `test_incomplete_or_late_consumer_proof_does_not_allow_send`
  checks equal statement and consent times and a confirmation at send time.
  Date-only evidence does not supply an offset timestamp.
- **ESIGN-F04 — covered with a limit.** Hardware and other statements have
  separate recorded timestamps. `required_statement_complete` is a combined
  staff assertion and the product does not issue a separate finding claiming
  a hardware statement was absent. The issue records source-verification limits.
- **ESIGN-F05 — open.** An online-application consent exception is not
  recorded. `audit-esign-delivery-evidence` names 12 CFR 1002.4(d)(2); the
  supported paper route remains available. The electronic route holds when
  proof is not supplied; the product does not call the absence a violation.
- **ESIGN-F06 — open scope.** The issue names 15 U.S.C. 7003 and the
  historical part 609 text and 2025 revision. This step does not generate
  exempt records or represent historical § 609.950 as current. Retention
  under current § 609.945 needs separate assessment.
- **ESIGN-F07 — fixed in part.** Evidence is scoped to each application and
  recipient; each communication links its own evidence. `test_each_recipient_needs_evidence_and_send_is_atomic`
  shows that one missing recipient prevents the complete batch. The existing
  recipient selection rules still determine who receives a notice.
- **ESIGN-F08 — covered in LOS scope.** A missing agreement or access proof
  produces a control message about the missing condition; it does not print
  a compliant finding. LOS has no sibling evaluator catalog.
- **ESIGN-F09 — covered in part.** The proof distinguishes disclosure and
  hardware-statement timestamps and revised withdrawal rights. It does not
  inspect the text of the three statements; see the issue.
- **ESIGN-F10 — policy hold, open review.** A notice-specific retainability
  assessment is required for the operational send. The issue identifies this
  as a conservative LOS condition and records that 7001(e) says legal effect
  may be denied; no statutory violation is asserted.
- **ESIGN-F11 — fixed in part.** Consent requires an affirmative electronic
  confirmation, a recorded access demonstration and matching delivery form.
  `test_incomplete_or_late_consumer_proof_does_not_allow_send` checks missing
  demonstration and mismatched form. The system does not prove actual access;
  the referenced evidence is a staff assertion.
- **ESIGN-F12 — covered in part.** N-R3 control errors distinguish agreement,
  retainability and consumer proof, and the linked rows retain their evidence.
  A nonelectronic send does not depend on electronic consent. Historical
  evidence remains readable; the issue records the missing electronic-app
  exception and separate-paper route limits.
- **ESIGN-F13 — open citation detail.** The issue links 7001 and 7006 and
  names the distinct conditions. It does not provide sibling catalog citations
  for each subclause; LOS does not produce those evaluator findings.
- **ESIGN-F14 — covered in part.** The evidence names agreement, consent,
  confirmation, statements and withdrawal separately. The source wording of
  the sibling prompt and catalog is outside LOS; source inspection remains open.
- **ESIGN-F15 — open proof review.** `required_statement_complete` includes
  the paper option, including a statement when none exists. The source adopts
  that more restrictive reading pending counsel confirmation. The product does
  not inspect the actual statement.
- **ESIGN-F16 — LOS status difference.** Missing evidence causes a workflow
  hold, not a determination of non-compliance. Unknown scope uses the more
  protective consumer route. The source's Potential Issue mapping applies to
  its evaluator and is not an LOS compliance mark.
- **ESIGN-F17 — covered in part.** New tests cover ordering, late confirmation,
  consumer versus agricultural purpose, missing access, mismatched form,
  material change, withdrawal, recipient isolation and a paper route. Exempt
  electronic application and separate-paper evidence remain open in the issue.
- **ESIGN-F18 — fixed in part.** A communication links its exact recipient,
  notice and supporting consent scope. Existing communication receipt remains
  per record. The sibling sample is not an LOS artifact. Verification or
  acknowledgment rules for each underlying notice remain with that notice.

The source deferred issues on interstate commerce, withdrawal reasonable
period, institutional policy and current source verification remain open in
`audit-esign-delivery-evidence`. The source keeps contract validity, retention
of institution records, posting proximity and student or government loan
transitions outside its single-file evaluator; this step does not decide them.
The source's wider natural-person consumer decision was replaced by its
2026-12-11 purpose decision. Its separate retainability disposition is review,
not a proved violation. No source finding is waived by the source-fetch record.

## Role matrix checkpoint

The full E-SIGN checkpoint at `bd45aa5` passed 5,043 noncatalog tests and
failed the static role matrix equality test. The matrix omitted the new
`notices.record_electronic_evidence` operation. The matrix now lists that
operation with loan officer, customer service representative and compliance,
the roles declared by the operation and used for notice sends and receipts.
The equality assertions and role grants are unchanged.

On 2026-12-12, the repaired role matrix passed all 24 tests. The unchanged
E-SIGN gate passed 78 tests and checked 138 issue files with no problems.
API documentation parity, generated API documents and context checks passed.
The API tests ran outside the sandbox with the offline cache.

The full check passed on the repaired E-SIGN snapshot with the role matrix
commit `d9b2e5f` on 2026-12-12. Lint and formatting passed, followed by
26 catalog tests, 5,044 other tests and 23 subtests. The exact run used the
offline dependency cache and ran outside the sandbox.
