# Eligibility transfer record

Source: [ELIG audit](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/elig.md) and [decisions](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-elig/plan.md) at `04769ee018c048758029502b0461c92fd1ddcf46`. The audit is a model reading, not legal advice. The primary source is [12 CFR part 613](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7-part613.html). [audit-elig-transfer-boundaries](../../../../docs/spec/issues/audit-elig-transfer-boundaries.md) records the open questions and differences from the sibling plan.

| Finding | Disposition and LOS evidence |
| --- | --- |
| ELIG-F01 | **Fixed in part.** AR-10 formerly accepted `pm_direct_extension_of_eligible_operation=Y` without testing the five statutory path conditions. `test_direct_extension_needs_supporting_assessment` and `test_direct_extension_negative_integration_does_not_qualify` failed at baseline. The new assessment binds identifiers and documented conclusions and checks the two independent share denominators. `test_direct_extension_can_qualify_by_borrower_output_share`, the path table and `test_proven_other_path_does_not_need_direct_extension_assessment` exercise both thresholds and the independent alternative. The issue records source authentication and policy limits. |
| ELIG-F02 | **Evidence and policy design required.** AR-10 can classify an entity as a farmer before a processing path. It does not record the paragraph (d) entity-specific plan or policy at loan-making time. The linked issue preserves the source decision that the legal entity duty also applies on path 1. |
| ELIG-F03 | **No sibling failure mapping; evidence design required.** LOS has no processing documentation result to mark as a past violation before the loan is made. The issue distinguishes the loan-making deadline from a preclosing safety hold and asks for an actual evidence path. |
| ELIG-F04 | **Fixed in part; reading requires review.** AR-11 tracks the allocation class. `test_a_part_time_farmer_with_a_business_allocation_has_it_outside_the_scope` and the G-03 consumer regression show a business use cannot silently pass the LOS defined scope. Mortgages in a broad business class, the preferred-position conditions and primarily agricultural total remain unmodeled; see the issue and source decision 4. |
| ELIG-F05 | **Covered for missing and Unknown; broader evidence open.** `test_rural_home_missing_property_fact_does_not_become_a_denial` and `test_rural_home_unknown_moderate_price_does_not_become_a_denial` show no recorded price conclusion is indeterminate, not ineligible. `test_a_collateral_that_fails_the_rural_home_test` covers an explicit N. LOS has no value or percentile calculation; the issue records that limit. |
| ELIG-F06 | **Outside direct-lender scope.** The POC does not accept a title III lending route in AR-10. `f02-review-rules-fca-similar-entity` records its similar-entity boundary. The source says a title III assertion by an association is a conflict, not a reason to stop all checks. No title III fact here is treated as a waiver. |
| ELIG-F07 | **Fixed in part.** `test_processing_financing_for_a_farmer_needs_borrower_throughput_evidence` and `test_processing_financing_records_failed_and_supported_throughput` expose the prior pass and now distinguish unknown, N and Y for each recorded `processing_marketing` allocation. G-03 and G-05 check the resulting detail and reevaluate current allocation facts. `test_processing_fact_edit_is_seen_without_a_determination_rerun` exercises both gates through the facts API while the stored determination stays unchanged. Missing use, another supporting entity route and entity documentation remain in the issue. |
| ELIG-F08 | **Source attribution and definitions require review.** AR-10 uses documented land and production facts. The catalog does not supply all part 619 definitions or validate them against source land. The source pin and builder entries are sibling artifacts; the issue records the LOS evidence limit. |
| ELIG-F09 | **Different scope model.** LOS AR-10 does not report the sibling lender coverage message. The direct-lender boundary is stated in the issue; `tests/reports/test_fca_rights_scope.py::test_unknown_authority_needs_attention_not_grey` covers a separate Subpart D authority decision, not AR-10. |
| ELIG-F10 | **Covered in part.** `test_processing_financing_for_a_farmer_needs_borrower_throughput_evidence` and `test_direct_extension_needs_supporting_assessment` name the missing LOS fact. The assessment reference identifies an incomplete record, not each individual field. |
| ELIG-F11 | **Policy and evidence required.** `test_each_qualifying_citizenship_status_passes_the_person_test` covers the selected `qualifying_visa` class. It is not a document-level test of the rights the visa confers. See the issue. |
| ELIG-F12 | **Covered with a reading limit.** AR-11 uses the underwriter's `farming_posture` value `essentially_other_than_farming`; `test_each_posture_gives_its_permitted_purposes` exercises it. The rule does not derive the posture from all business facts; The linked issue records this limit; an old code comment names an issue that was never created. |
| ELIG-F13 | **Evidence and policy design required.** Paragraph (d) is an institution-policy duty; LOS does not model the procedures, plan, timing or referenced policy version. See the linked issue. |
| ELIG-F14 | **Partial coverage.** AR-10 checks individual, residence of the financed property, population, price conclusion and existing home loan. Tests cover missing property facts. It does not independently establish the applicant's present rural residence, recognized price source or same-home refinancing; see the issue and source decisions 5 and 9. |
| ELIG-F15 | **Boundary to review.** AR-10 determines service scope from the recorded service income share, but does not establish every section 1.7(a) purpose restriction. `test_farm_related_service_scope_follows_the_income_share` covers the share, not all purposes. The linked issue records the unchecked district portfolio limit and evidence limits. |
| ELIG-F16 | **Sibling catalog rendering.** The sibling repeated citation is not a LOS data field. AR-11 cites 613.3005 once. `test_each_posture_gives_its_permitted_purposes` tests the LOS outcome, not source rendering. |
| ELIG-F17 | **Scope issue.** LOS has a separate report and AR-10/AR-11, not the sibling scope note. The linked issue names the borrower, entity, use and rural-home limits rather than claiming complete eligibility coverage. |
| ELIG-F18 | **Sibling source labeling.** Its thresholds file is not imported into LOS. AR-10 uses `data/reference/parameters/` values; the new path-5 thresholds are explicit separate 0.20 and 0.50 statutory ratios, not the path-4 parameter. |
| ELIG-F19 | **Review required.** LOS uses a common agricultural purpose class and a combined farmer/rancher/aquatic eligibility result. It does not separately prove aquatic-purpose treatment; the source decides to include it. The issue records the input and purpose limits. |
| ELIG-F20 | **Different model.** AR-10 has no title III or similar-entity decision and AR-11 gives indeterminate for an unknown eligibility outcome. `test_an_undecided_eligibility_class_is_indeterminate` covers the latter. Sibling result mapping does not directly transfer. |
| ELIG-F21 | **Fixed in part.** Zero or absent owner throughput cannot establish the majority/control paths; the four `ownership_or_control_with_*` cases failed at baseline. A direct flag with missing or negative assessment cannot establish path 5. The current record does not reconcile independent sources or prove regularity; see the issue. |
| ELIG-F22 | **Partial coverage.** AR-10 tests 50% ownership, the 20% path-4 boundary, both path-5 thresholds and missing or negative facts. AR-11 and G-03 tests cover recorded purpose. Other source fixtures and legal-entity documents have no equivalent in this POC. |
| ELIG-F23 | **Partial coverage.** AR-10 combines farmer and aquatic production and uses a selected applicant. Its direct-lender scope and unmodeled multiple borrowers are in the issue. Shared source docs, prompts and sample artifacts do not transfer as LOS implementation. |

## Source decisions and validation

The source preserves the title III and similar-entity boundaries, requires processing borrower and entity facts, distinguishes a missed legal deadline from a predeadline gap, treats aquatic needs as agricultural for its rule, and retains counsel review of the preferred part-time and rural-home readings. Its F07, F08 and F23 shared-file items are sibling work, not blanket waivers.

The zero or absent owner throughput and the explicit processing-purpose tests failed at the prior implementation. Path-5 missing and negative assessments also failed in a baseline probe. The G-03 and G-05 outside-scope, stale-evidence and legacy cases failed before the gate changes. The catalog-backed API regression passed outside the restricted sandbox; its API client stalled in the sandbox. The exact gate and additional checks are recorded by the driver. An indeterminate fact or a safety hold is not a legal violation finding.

The full-suite checkpoint found two party-entry screen text failures. The
assessment help text now asks staff to record the supporting evidence without
using the prohibited term. The stored `reference` key is unchanged. The
party-entry screen text tests passed outside the sandbox: three selected tests,
including both affected URLs, on 2026-12-12.

## Rule version provenance

AR-10 and AR-11 changed in this transfer. Both registered versions are 2, up
from the implicit version 1 at `e0c2306`. A rule run stores a new determination and
supersedes the earlier current determination, even when its result is unchanged.
Previously approved overrides stay with the earlier determination. Relying on
an override for the new determination requires a new review. Origination snapshots retain
their recorded determination ID and version.

The unchanged step gate passed on 2026-12-12 with 82 tests and 139 issue files
after updating the version. Another 100 closing, gate and engine tests passed.
