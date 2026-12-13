# Auditor transfer record

Source: sibling audit and follow-up at `04769ee018c048758029502b0461c92fd1ddcf46`. Its audit checks are institution policy, not regulatory rules. LOS has one shared application, facts, events, determinations and report lineage; it does not have the sibling's agent case objects. [audit-cross-regime-evidence](../../../../docs/spec/issues/audit-cross-regime-evidence.md) records the comparison policy and limits.

| Finding | LOS disposition and evidence |
| --- | --- |
| AUD-F01 | Fixed visibility. `compliance_file._audit` lists each configured rule/subject without a current determination under `not_run`, separate from a recorded determination's `missing_facts`. `test_examiner_file_distinguishes_same_source_spread_conflict_and_missing_checks` exercises the examiner API. A not-run entry does not decide whether an obligation applied. |
| AUD-F02 | Partial. The supported comparison joins one exact retained pricing spread fact to AR-05 and a locked HMDA row for the same request. It does not equate requested, approved, committed and note amounts; each is a different stage. `test_examiner_file_distinguishes_same_source_spread_conflict_and_missing_checks` checks the common source and scope. Other same-amount comparisons need exact provenance in the issue. |
| AUD-F03 | Partial. `consummation_event_loan_time` compares the single EV-16 event that names the request in its tolerance snapshot with the request's single loan consummation fact. The public-writer booked-loan test first matches and then detects a synthetic changed fact; an unscoped legacy event remains not run. Application, decision and rate-set dates remain distinct. |
| AUD-F04 | Partial. `hpml_source_rate_spread` compares saved AR-05 spread against its exact fact version, and `hpml_hmda_rate_spread` compares that result to a locked HMDA spread with the same unique source. Exact Decimal comparison has no epsilon. ATR/QM and HPML have different transaction tests and are not equated. |
| AUD-F05 | Review required. AR-03, AR-04, AR-05 and AR-21 share source facts but apply different conditions. The report does not infer a coverage conflict from unlike outcomes. Specific same-person and same-fact evidence is needed before further comparisons, the evidence issue. |
| AUD-F06 | Partial. The file exposes each rule's actual `missing_facts` with its determination and subject, rather than matching field-name suffixes. It does not claim that different missing names describe the same fact; the evidence issue records the need for explicit mappings. |
| AUD-F07 | Different model. `evaluated_at`, fact `collected_at`, register `built_at` and `locked_at` are retained separately. The API regression checks those timestamps. No synthetic audit date or 1970 default is added. |
| AUD-F08 | Different identity model. The operation selects the canonical application, request and locked register key. The tested comparison verifies the request owning the fact and the row. The sibling case-ID field does not exist in LOS. |
| AUD-F09 | Different output. The sibling explained-rule catalog is not an LOS artifact. `test_unknown_configured_rule_is_review_and_visible_in_compliance_file` records an unregistered LOS rule ID as attention and not run instead of failing the report. |
| AUD-F10 | Preserved semantic distinctions. The report does not combine distinct event or stage dates. The scoped EV-16 and loan comparison uses the same consummation instant; occurrence and record time remain separate. |
| AUD-F11 | Covered in the new output. A conflict presents both values and source references with no selected correct value. The policy calls for evidence consistency review and investigation; it makes no legal conclusion. |
| AUD-F12 | Covered for this scoped comparison. The named checks state rate spread, request and exact source. Missing or ambiguous values are not called a match. No claim is made about unimplemented comparisons. |
| AUD-F13 | Covered in output structure. `comparisons` contains matched/conflicting values, `missing_evidence` records missing facts and `not_run` records unexecuted checks. They are not all called cross-regime conflicts. |
| AUD-F14 | Different LOS policy. The report exposes not-run and missing evidence even beside a finding, without assigning a global Determined or Pass status. Existing regime marks remain independent. The sibling owner kept Determined when an agent was missing; LOS goal requires visibility and does not have that sibling status. |
| AUD-F15 | Partial. The new check names its scope and status, and the table links determination lineage; the sibling narrative output does not exist. It does not claim all shared evidence is checked. |
| AUD-F16 | Covered within implemented scope. `hpml_source_rate_spread` and `hpml_hmda_rate_spread` are separate check IDs; each comparison identifies its request and locked quarter. Multiple possible HMDA source versions are not run. |
| AUD-F17 | Covered for the exact common spread. The API probe tests an actual 0.250 disagreement and a separate 0.001 source disagreement. Values use exact Decimal equality, not an epsilon. This does not validate APR/APOR arithmetic or unrelated versions. |
| AUD-F18 | Partial. The API regression exercises conflict, exact match, ambiguous multiple sources, missing rules, missing facts, timestamps and restricted-view masking. `tests/reports/test_regimes.py` tests an unknown rule ID. Broad same-event and subject comparisons remain in the issue. |
| AUD-F19 | Partial and different registry. The report exposes unknown configured LOS rule IDs; the existing citation resolver separately lists citation strings it cannot link and duplicate strings. An unresolved citation is not called invalid. LOS has no sibling-style authority-ID pack; the evidence issue records that limit. |
| AUD-F20 | No LOS counterpart. The sibling shared agent prompt block and its no-step follow-up do not exist in this product. No prompt or model call is introduced. |
| AUD-F21 | Different execution model. LOS report operations run on stored records, not optional agent adapters. A configured rule with no current subject determination is visible as not run; an unknown rule ID is review. There is no unexpected-agent adapter to fail. |

## Source decisions and no-step limits

1. The sibling chose broad date comparisons. LOS compares only identical source meaning and scope; unrelated application, decision and consummation dates remain separate.
2. The sibling chose shared coverage checks. LOS does not equate distinct ATR, HPML, TRID, MLA or HMDA legal tests; further exact-fact checks need provenance.
3. The sibling kept Determined with a finding and missing agent. LOS has no equivalent global status and explicitly lists not-run evidence.
4. Distinct LOS comparison IDs identify each check and scope.
5. Unknown LOS rule IDs are visible; unresolved citation strings are separately informational. The sibling authority-ID registry is not represented.
6. No minimum number of checks establishes a pass; the report lists checks not run.
7. CEV and ELIG decision-date comparisons require the same recorded decision event, not just similarly named fields.
8. HVCRE and ELIG farmer evidence requires the same person and legal meaning.
9. YBS and ELIG producer evidence requires the same primary obligor and program meaning.
10. A partial Regulation Z exemption or product-specific outcome is not equated to blanket coverage.
11. E-SIGN and TRID/RESPA comparison needs exact request, recipient, disclosure and applicable consent evidence; the existing send controls remain intact.
12. ECOA and VMI inquiry and monitoring acts are not equated merely because both concern marital status.
13. Escrow, natural person, open days and lender kinds need the same subject, event, calendar or institution scope before comparison.
14. The sibling explicitly excluded unmodeled electronic appraisal and BRR notices, YBS territory, RESPA open-day facts, reverse-mortgage variants and ECOA/VMI acts. LOS has some separate newer evidence paths, but this transfer does not claim they are interchangeable. The AUD-F20 shared-prompt no-step item has no LOS counterpart.

## Validation

On 2026-12-12 the examiner API baseline failed because it had no audit evidence output. A synthetic retained-record regression then demonstrated a locked HMDA value of 1.500 and an AR-05 value of 1.250 with the same request and exact fact ID. It also exercises an exact match, a 0.001 difference between AR-05 and its own source, a locked row with two candidate source versions, a register build preceding its purported source fact, missing facts, a check not run, duplicate and unresolved citation strings, and the examiner print view. The multi-version case is not called a conflict. The separately booked-loan API test creates the file through public writers, confirms the scoped EV-16 and loan fact match, and verifies that a synthetic changed loan fact produces a conflict. An unscoped legacy EV-16 stays not run. Missing checks remain visible. No restricted monitoring value appears in the examiner view.

The unchanged gate and adjacent examiner, citation and locked-lineage checks passed together: 62 tests outside the sandbox with the scoped consummation addition. The final examiner API and print wording checks passed separately (7 tests). The public-writer booked-loan check passed separately after its new assertion. Issues (151), context, API parity and docs, generated OpenAPI, rule reads, lint and whitespace checks passed. The sandbox stalls at the AnyIO worker boundary. The full suite and other cross-regime comparisons remain for integration.

The first joined suite passed 5,205 tests and 23 subtests and found two failures
in the protected examiner screen text check. The display now uses the existing
loan-name resolver, readable empty-state labels and the term “credit request.”
The protected assertions remain intact. Outside-sandbox verification on
2026-12-12 passed the two original screen checks and eight adjacent examiner
API and browser tests independently. The worker also passed the 43-test joined
auditor selection.
