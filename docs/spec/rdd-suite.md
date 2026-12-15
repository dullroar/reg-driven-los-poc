# Joined review interpretations

Recorded 2026-12-13 for the offline release. These fixtures describe the planned
joined operation. The public revision 5 remains the
record. Counsel must confirm material legal readings before real use.

| Native IDs | Authority and date meaning | Synthetic fixture and expected result | Missing evidence and owner |
|---|---|---|---|
| AR-05, DL-15 | [12 CFR 1026.35](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/): applicable limit at rate set; principal at consummation; appraisal exemption by consummation year | 2026 $900,000 and 2.000: local provisional baseline selects 2.500 and `not_hpml`; 2027 $400,000 and 2.000: local baseline selects 1.500 and `hpml`. Compliance held both for missing applicable limit. | Missing applicable limit remains review required. Step 06 owns the correction; see [issue](issues/rdd-hpml-applicable-limit.md). |
| DL-15, EV-03 | [12 CFR 1026.35(c)(5)(ii)](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/): application and later determination are distinct events | A loan becoming subject later needs a dated determination and its evidence; the existing early operational hold remains. | Missing event history cannot establish a later trigger. Step 06 owns the event and regression. |
| N-05, DL-25 | [12 CFR 617.7100](https://www.ecfr.gov/current/title-12/section-617.7100) and [617.7200](https://www.ecfr.gov/current/title-12/section-617.7200): legal recipient and scope differ from a courtesy | TILA yes, no and unknown; differential and single rate; written and oral events. D02 gives each borrower a written courtesy by closing and preserves a separate legal notice. | Unknown scope, recipient, form or delivery stays held. Step 07 owns the tests. Counsel must confirm scope. See [transfer](issues/audit-brr-transfer-boundaries.md). |
| AR-14, P-5 | [FCA YBS guidance](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers); actual origination selects the supported policy | $349,999.99 is below $350,000; $350,000 is not. A later statement cannot silently change a booked classification. | Missing normal-year evidence or a boundary-crossing experience range requires review. Steps 08 and 13 own migration and mapping. Classification is not credit eligibility or program compliance. |
| P-16, S-1–S-4 | D20 preserves the legacy operational mark; compare at the same instant and calendar | An unexpired deadline, a policy-only miss and unknown legal scope remain distinct from a supported regulatory failure. | Preserve the hold; report unknown or not run with its basis. Steps 07 and 17 own outcome handling. |
| MI-1, MI-2 | [12 CFR 1002.5](https://www.ecfr.gov/current/title-12/section-1002.5) and [1002.13](https://www.ecfr.gov/current/title-12/section-1002.13): inquiry context and applicant presence matter | Missing response is not proof of an unlawful inquiry. Video, absent co-applicant and mixed responses need distinct evidence. | Keep monitoring values restricted and out of both review narratives. Step 15 owns mapping; preserve MI-2. |
| AUD-AMOUNT, AUD-DATES | D20 compares subject, request, event, measure and version before comparing facts | $425,000 requested and $400,000 approved can coexist with counteroffer evidence. ECOA and TRID receipt dates can refer to different events. Same-version conflicting principal or spread remains a finding. | Missing identity or stage is missing evidence or different scope, never an automatic match. Steps 11 and 17 own provenance and comparison. |
| AR-07, DL-13–14b | [12 CFR 1002.14](https://www.ecfr.gov/current/title-12/section-1002.14): valuation copy is a separate duty | FCA valuation quality and HPML appraisal evidence do not prove the Reg B copy duty. A Reg B waiver does not waive HPML timing. | Missing recipient, version, consent or receipt stays review required. Steps 07a and 15 own evidence and mapping. |

Cycle-10 C10-01 used the same pricing fact identity and recorded time for the
examiner comparison and determination lineage. C10-02 kept the missing RESPA
transaction basis and unavailable comparisons visible. Those historical
synthetic cases do not prove a complete filing or a legal conclusion. See
[cycle 10](../../test-cases/results/cycle-10-summary.md).

## Transfer records

The 18 domain records and the auditor record refer to the sibling audit at
`04769ee018c048758029502b0461c92fd1ddcf46`. Their results describe scoped
LOS behavior and residual questions. They do not establish legal review.
The following entries name the remaining comparison boundary for each record.

| Record | Boundary for the joined review |
|---|---|
| [ATR](../../plans/archive/compliance-audit-transfer/records/atr.md) | A recorded debt inventory does not prove every report item was reconciled. |
| [BRR](../../plans/archive/compliance-audit-transfer/records/brr.md) | Separate rate-review courtesy, legal scope, recipient and committee evidence. |
| [CEV](../../plans/archive/compliance-audit-transfer/records/cev.md) | A credential or caution flag alone does not prove independence or the exception. |
| [ECOA](../../plans/archive/compliance-audit-transfer/records/ecoa.md) | A combined notice must retain its distinct content, delivery and clocks. |
| [ELIG](../../plans/archive/compliance-audit-transfer/records/elig.md) | A producer label does not prove each processing path or entity file. |
| [E-SIGN](../../plans/archive/compliance-audit-transfer/records/esign.md) | Consent and delivery are scoped to the person, form and event. |
| [FCRA](../../plans/archive/compliance-audit-transfer/records/fcra.md) | Report use, score use and delivery are separate evidence. |
| [FZD](../../plans/archive/compliance-audit-transfer/records/fzd.md) | Building and pledged contents need supported coverage and allocation. |
| [HMDA](../../plans/archive/compliance-audit-transfer/records/hmda.md) | A permitted not-applicable value needs a basis; locked records stay intact. |
| [HPML](../../plans/archive/compliance-audit-transfer/records/hpml.md) | The later notice trigger and applicable area limit remain separate gaps. |
| [HVCRE](../../plans/archive/compliance-audit-transfer/records/hvcre.md) | Exposure classification does not prove a capital filing or program compliance. |
| [LLIM](../../plans/archive/compliance-audit-transfer/records/llim.md) | An aggregate or empty search does not prove a complete portfolio. |
| [MLA](../../plans/archive/compliance-audit-transfer/records/mla.md) | A fictional or unverified negative cannot establish a safe harbor. |
| [RESPA](../../plans/archive/compliance-audit-transfer/records/respa.md) | Scope, origination evidence and downstream servicing are distinct. |
| [TERR](../../plans/archive/compliance-audit-transfer/records/terr.md) | A file indicator is not a breach; loan and lease scopes differ. |
| [TRID](../../plans/archive/compliance-audit-transfer/records/trid.md) | Actual receipt and presumption have separate evidence and clocks. |
| [VMI](../../plans/archive/compliance-audit-transfer/records/vmi.md) | Restricted collection evidence does not establish every permitted inquiry. |
| [YBS](../../plans/archive/compliance-audit-transfer/records/ybs.md) | Dated adopted thresholds do not decide eligibility or program compliance. |
| [Auditor](../../plans/archive/compliance-audit-transfer/records/auditor.md) | Missing and not-run checks are distinct; policy is not a regulatory vote. |

## Evidence entry points

| Evidence | Existing operation | Remaining work |
|---|---|---|
| Pricing determination and source versions | `reports.lineage` and `compliance_file.get` | Step 06 must add supported applicable-limit evidence and later-trigger history. |
| Valuation and copy | `valuations.complete`, `valuations.rely_on`, `valuations.record_copy` and `valuations.record_waiver` | Step 07a must add a real successor act. A copy belongs to its valuation version. |
| Notice and electronic delivery | `notices.send`, `notices.record_electronic_evidence`, `notices.record_receipt` and `notices.communication` | Step 07 must distinguish legal rate notice from lender courtesy. Step 15 must map the scoped evidence. |
| YBS | `classification.record`, `reports.ybs` and determination lineage | Steps 08 and 13 must retain the selected date and source evidence. The report covers booked loans in its period. |
| Monitoring | `monitoring.should_request`, `monitoring.record` and `monitoring.access_log` | Step 15 must map permitted inquiry context without exposing protected values. The access log does not prove an inquiry. |
| Examiner comparison | `compliance_file.get` | Steps 11 and 17 must carry request, event, subject and version identity to the planned joined review. |

## Original LOS seed routing

These are prospective proof assignments. The linked native issue is the authority
and date starting point, not proof that its reading is verified. Each fixture
requires the owning step to test the relevant recorded event date and the dated
source or decision. A missing source, event, contradictory fact or unsupported
scope remains held for review. Step 20a reconciles actual native statuses; these
baseline statuses do not close any issue. The D01–D25 table in
[institution guidance](../institution/rdd-decisions.md) records decision dates.

| Seed | Native issue, IDs and baseline status | Owner step | Synthetic fixture | Date meaning; prospective result and missing evidence |
|---|---|---|---|---|
| LOS-001 | [a01-duty-transitions](issues/a01-duty-transitions.md), DL-17, DL-26, DL-27, DL-28, DL-29, DL-33, DL-34, deferred | 20a | duty transition with missing predecessor event | reversal and original duty; keep the new duty due; retain met and missed history |
| LOS-002 | [a01-fca-and-flood-scope](issues/a01-fca-and-flood-scope.md), AR-13, AR-16, N-07, deferred | 09 | FCA and flood applicability with unknown collateral | case date and escrow election; do not assume the business exemption or close escrow |
| LOS-003 | [a02-completion-and-recurrence](issues/a02-completion-and-recurrence.md), DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-23, DL-26, DL-31, DL-32, AR-18, deferred | 20a | completion event and recurring duty on two dates | each duty occurrence and completion; keep the new occurrence open; a prior act cannot meet it |
| LOS-004 | [a02-ybs-classification](issues/a02-ybs-classification.md), AR-14, deferred; D06 | 08 | origination versus later YBS assessment | origination and filing year; keep possible farmer classification indeterminate; known non-farm rural home is not applicable |
| LOS-005 | [a03-prior-flood-proof](issues/a03-prior-flood-proof.md), DL-26, DL-27, DL-28, DL-29, deferred; D12 | 09 | prior flood form without a fresh determination | reversal and prior determination date; keep the new occurrence open when transaction, lender or map proof is missing |
| LOS-006 | [a16-hmda-reporting-year-event-production](issues/a16-hmda-reporting-year-event-production.md), 081, DL-32, deferred; D13 | 07b | first daily run after year end and duplicate run | reporting year end and following March 1; prospective: one year-end event; no claim of filing |
| LOS-007 | [a16-valuation-revision-authoring](issues/a16-valuation-revision-authoring.md), 016, 054, EV-08, DL-14a, IC-2, deferred; D08 | 07a-revisions | assigned evaluator issues a successor valuation | each valuation version and delivery; prospective: assigned evaluator records a linked material revision; missing independence holds |
| LOS-008 | [audit-brr-transfer-boundaries](issues/audit-brr-transfer-boundaries.md), 079, DL-18, DL-20, DL-21, DL-22, DL-23, DL-24, DL-25, N-04, N-05, N-09, open; D02 | 07 | TILA yes, no and unknown with written rate notice | loan and notice before closing; prospective: courtesy and legal duty stay separate; unknown scope holds |
| LOS-009 | [audit-cev-transfer-boundaries](issues/audit-cev-transfer-boundaries.md), 016, 046, 053, AR-13, G-03, open; D08 | 07a-revisions | valuation revision with stale copy receipt | value effective date and completion; retain the ordinary evaluation requirement when independence or assessment is missing |
| LOS-010 | [audit-cross-regime-evidence](issues/audit-cross-regime-evidence.md), AR-05, 080, 105, IC-4, MI-2, deferred; D20 | 17 | same request and event versus different stages | event stage and evidence version; different events are different scope; missing common version is not run |
| LOS-011 | [audit-elig-transfer-boundaries](issues/audit-elig-transfer-boundaries.md), AR-10, AR-11, G-03, G-05, 083, 085, 088, 089, open; D15 | 12 | producer versus processing entity with missing ownership | before loan making; missing plan or eligible path holds the affected entity |
| LOS-012 | [audit-esign-delivery-evidence](issues/audit-esign-delivery-evidence.md), N-R3, N-R2, DL-01, DL-05, open; D04 | 15 | withdrawal followed by queued delivery | withdrawal receipt and later send; prospective: suppress the later send; uncertain sequence requires review |
| LOS-013 | [audit-fzd-transfer-boundaries](issues/audit-fzd-transfer-boundaries.md), AR-16, DL-26, DL-27, DL-28, DL-29, G-05, G-06, 151, 157, 159, 162, 164, open; D12 | 15 | two buildings with missing pledged contents allocation | origination and policy period; missing contents allocation is not proof no contents are pledged |
| LOS-014 | [audit-hmda-transfer-boundaries](issues/audit-hmda-transfer-boundaries.md), AR-08, G-08, 080, 108, 109, 127, open; D13 | 07b | locked quarter versus later report facts | action and quarterly lock; fiduciary application ambiguity remains review; a locked row stays unchanged |
| LOS-015 | [audit-llim-portfolio-boundaries](issues/audit-llim-portfolio-boundaries.md), AR-15, 044, 045, G-03, open; D16 | 12 | duplicate guarantor and incomplete portfolio extract | portfolio extract and offer; duplicate or incomplete portfolio evidence cannot establish capacity |
| LOS-016 | [audit-respa-transfer-boundaries](issues/audit-respa-transfer-boundaries.md), 226, 227, 228, 229, 230, 231, 232, AR-20, DL-35, DL-39, DL-40, deferred | 16 | missing RESPA transaction basis | transaction and settlement; missing basis is visible; scope is unresolved |
| LOS-017 | [audit-terr-scope-and-timing](issues/audit-terr-scope-and-timing.md), AR-12, 090, DL-33, G-05, open; D05 | 12 | same-day territory notice without event order | before loan making and notice sequence; same-day dates without sequence do not clear the hold |
| LOS-018 | [audit-vmi-transfer-boundaries](issues/audit-vmi-transfer-boundaries.md), 121, 122, 123, 124, 125, 126, 127, AR-07, AR-08, MI-1, MI-2, deferred; D23 | 15 | absent co-applicant and missing inquiry context | per applicant inquiry time; missing inquiry evidence does not prove a prohibited act |
| LOS-019 | [audit-ybs-classification-evidence](issues/audit-ybs-classification-evidence.md), AR-14, 095, 103, 104, open; D06 | 13 | normal-year income one cent below and at threshold | actual origination and normal year; prospective: below is Small, equality is not; missing normal-year proof requires review |
| LOS-020 | [b01-guarantee-attribution](issues/b01-guarantee-attribution.md), 027, 044, 045, AR-15, deferred; D16 | 12 | guarantee counted once and duplicated | guarantee attribution date; do not subtract an unsupported overlap; review conflicting inclusion |
| LOS-021 | [b01-hvcre-other-risk-weights](issues/b01-hvcre-other-risk-weights.md), 150, AR-19, EV-20, OI-11, deferred | 13 | unavailable risk-weight authority | exposure classification date; unsupported risk weight remains review |
| LOS-022 | [b01-lgd-calibration](issues/b01-lgd-calibration.md), 042, 043, 3.11, 4, deferred | 20a | missing calibration basis | calibration period; unsupported calibration remains review |
| LOS-023 | [b01-specialized-classification](issues/b01-specialized-classification.md), 041, 215, 216, OI-11, deferred | 13 | out-of-scope classification path | classification and product stage; unsupported classification remains outside the modeled path |
| LOS-024 | [b02-guarantee-verification-limits](issues/b02-guarantee-verification-limits.md), 027, 044, 045, AR-15, OI-11, deferred; D16 | 12 | guarantee without verification evidence | guarantee inclusion date; unverified inclusion or portfolio completeness remains review |
| LOS-025 | [b03-originator-evidence-correction](issues/b03-originator-evidence-correction.md), 114, AT-44, AR-08, G-08, deferred; D14 | 07c | competing originator assignments on a locked register | action date and register lock; prospective: competing claims remain unresolved; locked original stays intact |
| LOS-026 | [c01-respa-evidence-and-scope](issues/c01-respa-evidence-and-scope.md), 226, 227, 228, 229, 231, 232, AR-20, DL-35, DL-36, DL-37, DL-38, DL-39, DL-40, deferred | 16 | missing transaction coverage basis | transaction and settlement; missing transaction basis leaves coverage unresolved |
| LOS-027 | [c02-respa-coverage-evidence](issues/c02-respa-coverage-evidence.md), 226, AR-20, G-05, deferred | 16 | missing RESPA coverage evidence | transaction and coverage decision; unsupported coverage does not establish nonapplicability |
| LOS-028 | [c03-respa-origination-proof](issues/c03-respa-origination-proof.md), 227, 228, 229, 230, DL-35, DL-36, DL-37, DL-38, DL-39, deferred | 16 | origination service proof without supporting record | service and settlement date; missing service proof does not establish the act |
| LOS-029 | [c04-mla-counsel](issues/c04-mla-counsel.md), 240, 242, 243, 246, deferred | 16 | MLA scope with missing counsel conclusion | credit transaction and applicable rule date; unresolved legal scope remains review pending counsel |
| LOS-030 | [c05-mla-proof-boundaries](issues/c05-mla-proof-boundaries.md), 240, 241, AR-21, 244, deferred; D24 | 16 | stale covered-person source | check date and covered person; stale or fictional negative does not establish a safe harbor |
| LOS-031 | [c06-mla-evidence-and-calculation-limits](issues/c06-mla-evidence-and-calculation-limits.md), 242, 243, 244, 245, 246, DL-41, N-20, deferred; D24 | 16 | ancillary charge with incomplete MAPR evidence | charge and credit transaction date; unverified ancillary charge leaves the affected calculation in review |
| LOS-032 | [c10-notices-rest-n07-model-clause-compare](issues/c10-notices-rest-n07-model-clause-compare.md), N-07, deferred | 15 | notice N-07 without verified model clause | notice issuance and current model text; unverified model clause requires review |
| LOS-033 | [c14-reports-hmda-codes](issues/c14-reports-hmda-codes.md), 080, 105, 120, G-08, OI-09, deferred | 07b | HMDA internal code without official mapping | reporting year and lock; unmapped code keeps the filing draft |
| LOS-034 | [c20-spec-revision-1-notice-facts-and-events](issues/c20-spec-revision-1-notice-facts-and-events.md), N-04, N-03, DL-13, DL-15, 6.2, deferred | 15 | notice delivery event without recipient or content | notice, recipient and delivery time; missing recipient or delivery cannot prove the notice |
| LOS-035 | [g01-spec-revision-2-code-followups](issues/g01-spec-revision-2-code-followups.md), AR-14, AR-09, AR-16, AR-17, DL-30, G-05, IC-1, IC-4, DL-23, deferred | 20a | revision 2 follow-up traced to native IDs | revision 2 and implementation date; trace the referenced code and retain unresolved follow-ups |
| LOS-036 | [s01-spec-corrections](issues/s01-spec-corrections.md), AR-08, AR-16, AR-17, AR-18, DL-14, DL-14a, DL-30, DL-32, deferred | 20a | revision 3 correction traced to native IDs | revision 3 correction and version; trace the correction and retain unresolved items |
| LOS-037 | [s01-spec-revision-3-code-followups](issues/s01-spec-revision-3-code-followups.md), DL-30, AR-18, G-05, AR-17, DL-14, DL-25, DT-1, 059, 080, 001, 173, deferred | 20a | revision 3 follow-up against locked register | revision 3 and implementation date; trace each follow-up; do not infer completion from a revision |
| LOS-038 | [s06-ecoa-transfer-boundaries](issues/s06-ecoa-transfer-boundaries.md), AR-06, 055, 060, 061, 062, 063, DL-09, DL-09a, DL-10, deferred; D03 | 15 | $425,000 request and $400,000 documented approval | decision, counteroffer and expiry; prospective: documented amounts can differ; missing notice proof keeps follow-up open |
| LOS-039 | [s06-score-duty-basis](issues/s06-score-duty-basis.md), AR-18, DL-30, deferred; D18 | 15 | score present without demonstrated use | report use and notice date; score presence alone does not establish reliance |
| LOS-040 | [s07-score-evidence-limits](issues/s07-score-evidence-limits.md), AR-17, AR-18, DL-30, N-01, N-12, N-13, deferred; D18 | 15 | one of two consumers lacks score notice | notice date per consumer; missing delivery to one consumer remains unresolved |
| LOS-041 | [s08-part617-authority](issues/s08-part617-authority.md), 094, DL-18, deferred | 07 | Part 617 source and effective-date gap | loan and applicable rule date; unverified authority or date remains review pending counsel |
| LOS-042 | [s09-fcra-transfer-boundaries](issues/s09-fcra-transfer-boundaries.md), AR-17, AR-18, DL-30, N-01, N-12, N-13, deferred; D18 | 15 | report use versus score use per consumer | report use and notice delivery; report use and score use stay distinct; missing proof requires review |
| LOS-043 | [s12-hpml-transfer-boundaries](issues/s12-hpml-transfer-boundaries.md), AR-05, G-03, G-05, DL-15, DL-16, DL-17, 128, 131, 133, 134, 135, deferred; D10 | 06 | 2026 $900,000 at 2.000 with missing applicable limit | rate-set date and consummation; missing applicable limit is unresolved; preserve the existing operational hold |
| LOS-044 | [s15-mla-transfer-boundaries](issues/s15-mla-transfer-boundaries.md), 240, 241, 242, 243, 244, 245, 246, AR-21, DL-41, deferred; D24 | 16 | uncertain MLA scope and stale evidence | check and transaction date; unknown covered-person scope remains review |
| LOS-045 | [s18-trid-transfer-boundaries](issues/s18-trid-transfer-boundaries.md), AR-03, AR-04, DL-01, DL-04, DL-05, DL-06, DL-07a, DL-07b, 077, 078, deferred; D19 | 14 | July 3, 2026 observed versus precise calendar | receipt and legal versus observed holiday; prospective: observed closure and precise holiday use separate calendars |
| LOS-046 | [systest-s02-flood-coverage](issues/systest-s02-flood-coverage.md), AR-16, DL-28, G-05, G-06, AT-15, 160, 161, deferred; D12 | 15 | two buildings and missing coverage allocation | origination and insurance period; missing allocation does not establish adequate coverage |
| LOS-047 | [t01-trid-unverified](issues/t01-trid-unverified.md), N-08, 050, 077, 119, 132, deferred | 14 | TRID authority or date missing | application and effective rule date; unverified source or effective date remains review |
| LOS-048 | [t02-atr-unverified](issues/t02-atr-unverified.md), AR-22, AR-05, 038, deferred | 14 | ATR authority or date missing | transaction and effective rule date; unverified source or effective date remains review |
| LOS-049 | [t04-tolerance-review-boundaries](issues/t04-tolerance-review-boundaries.md), 077, 078, deferred | 14 | changed circumstance without evidence | original estimate and revision; a revision alone does not reset the baseline |
| LOS-050 | [t06-calculation-scope](issues/t06-calculation-scope.md), 050, deferred | 14 | APR calculation missing scope facts | transaction and payment schedule; unsupported allocation or schedule remains review |
| LOS-051 | [t06-finance-charge-evidence-limits](issues/t06-finance-charge-evidence-limits.md), 050, deferred | 14 | finance charge with unsupported exclusion | charge and payment timing; legacy payee flag does not establish a finance-charge exclusion |
| LOS-052 | [t07-escrow-payment-evidence](issues/t07-escrow-payment-evidence.md), 132, 231, 232, DL-17, DL-40, N-19, deferred | 16 | escrow payment without proof | first payment and escrow establishment; missing payment basis or cents allocation remains review |
| LOS-053 | [t08-credit-revision-row](issues/t08-credit-revision-row.md), N-08, 077, deferred; D19 | 14 | revised credit terms without original version | original estimate and revision; rounded aggregate alone does not reset exact components |
| LOS-054 | [t08-historical-offer-boundary](issues/t08-historical-offer-boundary.md), N-08, deferred; D19 | 14 | historical offer without dated terms | original offer and intent event; unscoped multi-request intent and missing expiry require review |
| LOS-055 | [t09-closing-disclosure-evidence-limits](issues/t09-closing-disclosure-evidence-limits.md), N-08, DL-06, deferred | 14 | closing disclosure without receipt proof | disclosure receipt and consummation; missing settlement or corrected-disclosure evidence requires review |
| LOS-056 | [t09-closing-disclosure-settlement-evidence](issues/t09-closing-disclosure-settlement-evidence.md), N-08, 070, deferred | 14 | settlement event differs from disclosure receipt | settlement and corrected disclosure; estimates alone do not establish final amounts or APR |
| LOS-057 | [t10-hmda-cost-evidence-limits](issues/t10-hmda-cost-evidence-limits.md), 119, deferred | 07b | HMDA cost without supporting pricing version | disclosure version and annual cutoff; missing delivered disclosure or term version leaves costs in review |
| LOS-058 | [t11-dti-evidence-limits](issues/t11-dti-evidence-limits.md), 038, deferred; D17 | 14 | DTI difference inside and outside tolerance | decision and retained calculation version; missing reliable schedule requires review; retain locked lineage |
| LOS-059 | [t12-atr-debt-reconciliation](issues/t12-atr-debt-reconciliation.md), AR-22, 038, G-03, G-05, deferred; D17 | 14 | unmatched tradeline | credit report and assessment; unmatched tradeline requires review; supported exclusions remain possible |
| LOS-060 | [t12-atr-dwelling-value](issues/t12-atr-dwelling-value.md), AR-22, 038, G-03, G-05, deferred; D17 | 14 | subject dwelling as repayment evidence | assessment and securing property; known securing dwelling value is rejected; absent provenance requires documentary review |
| LOS-061 | [t12-atr-qm-evidence-limits](issues/t12-atr-qm-evidence-limits.md), AR-22, AR-05, G-03, G-05, 082, deferred; D17 | 14 | ATR exclusion without supported QM designation | terms, consummation and retention; unsupported portfolio input or missing year remains review |
| LOS-062 | [t12-atr-transfer-boundaries](issues/t12-atr-transfer-boundaries.md), AR-22, 038, G-03, G-05, deferred; D17 | 14 | ATR decision with missing obligations | assessment and current terms; unsupported exemption or QM path remains review |
| LOS-063 | [t13-hvcre-evidence-boundaries](issues/t13-hvcre-evidence-boundaries.md), AR-19, 140, 143, deferred | 13 | 2025 and 2026 HVCRE date boundaries | origination and applicable policy dates; missing exposure date or applicable table remains review; do not infer historical treatment |
