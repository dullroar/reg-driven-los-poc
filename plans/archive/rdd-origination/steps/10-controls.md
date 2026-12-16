---
id: 10-controls
status: done
depends_on: [08-farm-values, 09-consumer-values, 07i-flood-order, 07k-escrow-evidence, 07l-review-wire-v11, 07m-flood-reader-inventory, 07n-ybs-experience-evidence, 10a-retention, 20b-poc-prep, 10b-scorecard-projection, 10c-farm-rule-readers, 10d-collateral-rule-readers, 10e-consumer-rule-readers]
touches:
  - src/los/calendars.py
  - src/los/clock.py
  - src/los/runtime.py
  - src/los/db/loader.py
  - src/los/calc/mapr_draft.py
  - src/los/calc/mapr_wrapper_private.py
  - src/los/calc/tolerance_revision.py
  - src/los/deadlines/**
  - src/los/retention.py
  - src/los/monitoring.py
  - src/los/notices/**
  - src/los/services/**
  - src/los/controls.py
  - src/los/reports/**
  - src/los/workflow/**
  - src/los/operations/**
  - src/los/api/openapi.py
  - src/los/web/forms.py
  - src/los/web/routes/applications.py
  - src/los/web/templates/applications/credit_reports.html
  - src/los/web/templates/home/index.html
  - src/los/rdd_continuity.py
  - src/los/suite_data.py
  - src/los/rules/base.py
  - src/los/rules/ar05_hpml.py
  - src/los/rules/ar19_hvcre.py
  - scripts/check_rdd_coverage.py
  - src/los/rdd_reader_deltas.json
  - scripts/project_rdd.py
  - docs/rdd-mapping.csv
  - docs/rdd-farm.csv
  - docs/rdd-consumer.csv
  - docs/api.md
  - docs/openapi.json
  - tests/test_rdd_controls.py
  - tests/test_rdd_reader_deltas.py
  - tests/test_suite_projection.py
  - tests/deadlines/test_conditions.py
  - tests/test_calendars.py
  - tests/test_retention.py
  - tests/api/operation_roles.d/rdd-d11-timing.csv
  - tests/api/operation_roles.d/rdd-review.csv
  - tests/api/test_rdd_d11_timing.py
  - tests/api/test_reviews.py
  - tests/acceptance/test_at_15.py
  - tests/rules/test_collateral_policy_rdd.py
  - tests/rules/test_rdd_farm.py
lane: none
gate: python3 scripts/check_rdd_coverage.py --strict && python3 scripts/project_rdd.py --check && python3 scripts/check_parameters.py && python3 scripts/dev.py test tests/test_rdd_controls.py tests/test_calendars.py tests/test_retention.py tests/api/test_operation_roles.py
requirements: [R1]
claimed_by: Terra, verified by Sol
claimed_at: "2026-12-16T01:10:51Z"
evidence: Verified 95d4cdb5. Strict coverage passes all 617 identities, with zero held rows and groups. Exact controls gate passed 240 tests. Supplementary replay passed 671 tests.
---

# Remove remaining lender defaults and enforce drift checks

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Join fragments and resolve remaining census sites. Cover institution zone and closures, delegation and role restrictions, scores including duplicate simulator bounds, review windows, notice routing, hold limits, retention, reporting defaults, denial and policy exceptions. Preserve least-privilege ceilings, non-waivable duties and control tests. Add negative mutation checks. The lead must split newly discovered extra files into bounded amendments before dispatch. Do not leave unmanaged settings because an edit falls outside touches. For large changes, split by responsibility after the census and keep a single integration owner. Complete D01–D25 across the applicable readers. Check every fragment against the decision register including immediate suppression, paper fallback, rights, calendar and retention triggers. Use the same dated release for each consumer. Close no mixed seed merely because its value now loads.

## Acceptance

Strict coverage accounts for all configurable sites, rejecting dead settings and undocumented fixed values. Two approved policy versions produce different behavior in the right window only. Run the protected role and calendar checks. Require at least one changed-value test or documented immutable protection test for each applicable choice. Demonstrate changed behavior without claiming new legal coverage.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

Generate both API descriptions after registering the scoped flood review operations.
Declare the credit report simulator query and render the decision notice controls
with readable worklist labels.
Keep the committee schedule projection and record evidence of when the committee
actually met through the restricted review operation.
Supply the documented single-building allocation in the AT-15 fixture. Attach
the actual dated adoption reader in the matched HVCRE fixtures. Keep the
existing outcome assertions.

## Resume notes

The verified Foundation 1.1 projection checks the 33 statutory holiday dates
that the default LOS precise calendar reads for 2026–2028. It also exercises
the two native calendar sites against the observed-office alternative. The
released dates and the configured office closures are distinct inputs.
This evidence maps 35 setting rows in the local inventory. The complete
inventory still reports 370 held setting rows across 253 keys.

The six exact reader groups in `src/los/rdd_reader_deltas.json` remain
held. The receipt verifies their complete current candidate multisets,
and the protected checks reject stale, forged or changed receipts.
Closing a group requires reader evidence beyond the fact that the
current receipt passes its integrity checks.

The Foundation HPML spread row records October 7, 2026 only. The
legacy native parameter still supplies the broader workflow calendar.
The modeled March result uses continuity of the published thresholds
for that synthetic scenario. Its evidence remains separate from a
release-backed reader that would cover the native parameter's entire
window. [CFPB Regulation Z, 12 CFR 1026.35(a)(1)](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/).

### Integration checkpoint · 2026-12-15

The branch records actual governance, notice, valuation, HMDA, ATR, stock,
and closing control checks. The authorized HPML fixture correction at
`5f99ec79` preserves the original OI-02 exemption and adds the current
matched case. The unchanged conditions module passed 41 tests. The HMDA
role and correction cases passed 110 tests at `e7e13720`. The subsequent
operation declaration at `460e6962` kept the same response and passed
47 focused role and correction cases and the API parity check.

At `137787ff`, the mapping retained 617 evidence identities. It mapped
353 rows, verified 20 boundaries, and held 244. All 24 reader groups
verified. Refresh exact hashes after further deadline edits. Strict
coverage reports the held settings and continues to fail.

The operator approved copying the focused tests referenced by the
verified receipts into the isolated projection fixture. Commit `9b7e044a`
keeps the original assertions and production verification. The exact
`57f77159` candidate passed 544 offline tests covering controls,
calendars, retention, roles, both corrected fixtures, and the existing
closing and disclosure workflows. The independent D11 receipt and role
replay at `99d50595` passed 34 API tests, including revalidation after a
document correction or missing benchmark. The checked HMDA register
change passed 16 completion, LAR, and register-lineage API cases. Its
clock is still separate from annual filing.

The valuation prompt clock preserves authenticated unpublished local
approvals and records their parameter version. The joined snapshot must
propagate that divergence. The existing D15 worksheet and independent
scope review establish the agricultural measures. The current part-time
path still holds for separately recorded stressed cash flow and a second
approval by a user with delegated credit authority.

The reconciled `ba623def` source passed 781 offline tests covering the
controls and reader receipts, protected deadline and booking paths, HMDA,
pricing, roles, notices, and both approved fixture corrections. The
first-lien pricing replay passed after restoring the verified limit check
before spread selection. Context, the projection, parameters, rule reads,
and API parity also passed. Ralph's unchanged gate exited 1 on strict
coverage and used no attempt.

The coverage ledger retains all 617 identities, with 361 mapped,
20 verified boundaries and 236 held. All 24 local reader groups verify.
Outstanding evidence includes queued electronic suppression,
outside-servicer notice evidence, the independent part-time approval,
and complete ownership or portfolio evidence for the applicable cases.
The exact held rows and their reasons remain in
[the coverage ledger](../../../../docs/rdd-mapping.csv).

### Resolution directives · 2026-12-15

Apply [07p-continuity-overlay](07p-continuity-overlay.md) and Section 5 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- Migrate all active LOS settings (including `policy.native.role_catalog`, `policy.native.role_wide_delegations`, `policy.native.retention_class_anchors`, `policy.native.office_closures`, and all domain settings from `08-farm-values` and `09-consumer-values`) to `"status": "mapped"` via `src/los/suite_data.py` + `src/los/rdd_continuity.py`, and classify genuinely out-of-scope or synthetic demo-identity settings cleanly as `"status": "verified_boundary"` with owner, reason, and boundary test.
- Review and promote all six local reader delta groups in `src/los/rdd_reader_deltas.json` from `"status": "held"` to `"status": "verified"` once their exact AST multiset SHA-256 and `focused_test` pass, updating `READER_DELTAS_SHA256` in `scripts/check_rdd_coverage.py`.
- Reconcile any new delta groups from the policy steps by the same method. The existing mutation tests copy the live receipt and expect it to remain held. Keep their held, stale, forged, missing-test and unclassified-site cases in isolated receipts, and separately test the committed verified receipt. Run `python3 scripts/dev.py test tests/test_rdd_reader_deltas.py tests/test_suite_projection.py` in addition to the unchanged gate.
- In the isolated inventory test in `tests/test_suite_projection.py`, copy the focused test files named by verified receipts. Preserve its existing assertions and the production coverage check. The operator approved this specific fixture correction.
- Wire any shared-workflow writers noted by `09b-notice-policy` and `09c-product-policy` (reduced decision/counteroffer clock, queued suppression, monitoring inquiry, fee/MLA callers).
- Pass the checked MLA ceiling to the exact MAPR calculation from its normal workflow caller. Preserve recorded terms, fee evidence and the exact equality comparison. Apply dated inquiry controls in `monitoring.py` while preserving per-applicant access and refusal checks.
- In `deadlines/engine.py`, `deadlines/notice_clocks.py` and `workflow/gates/valuation_copy.py`, use the dated Regulation B application-notice and pre-consummation valuation clocks from 09b. The first uses creditor-open days. The second uses specific business days. Keep the independent HPML copy clock. Bind the TRID loan estimate clock to its own checked timing row.
- Bind the tolerance revision calculation to the separate checked information, receipt, aggregate, and construction rows at the applicable event dates. Preserve the required actual revision, causal charge, and prior disclosure evidence.
- Complete the shared D11 notice-reader migration for the dated benchmark and documented shorter-interval review. Preserve the actual borrower and servicer evidence checks. Review the separate D05 no-peer sign-off and D15 part-time approval evidence identified in the farm fragment.
- Record D11 shorter-interval decisions for an authenticated actual borrower receipt through a compliance-only operation. Require an independent reviewer, a retained application document, the exact duty, recipient, receipt, and proposed closing date. Keep outside-servicer and seller evidence separate.
- Use the existing territory review fact history and application document operation to record a scoped D05 zero-peer search and its independent sign-off. Document the evidence fields in the existing fact operation. Keep separate board, notice, concurrence, and reviewer evidence requirements.
- Pass the matched release binding and date to the office-closure calendar at runtime construction. Migrate the role catalog at its reference loader. Keep the operation permission registry and actor-specific delegation checks in force.
- Check an awarded HPML small-loan appraisal exemption against the checked annual amount at actual consummation in `workflow/gates/g05_g07.py`. Keep the independent executed principal and current evidence checks.
- Resolve the applicable verified national and area loan limit for a first lien before selecting its dated spread. Keep a missing limit or spread under review.
- Select the HVCRE risk weight at the verified exposure date in AR-19 and at booking. Require the dated risk-weight source for a matched HVCRE loan and keep separately authorized classifications and booked snapshots intact.
- Display the current fictional bureau score bounds through the credit report reader. Preserve the ordinary report list and the ranges stored on earlier reports. The screen needs an explicit review state when its checked simulator range is unavailable.
- Preserve the original positive OI-02 escrow assertions in an explicit historical-policy replay in `tests/deadlines/test_conditions.py`. Add a separate matched 2027 case with no independent exemption proof. The current case must require escrow. The operator approved this specific fixture correction.
- Complete the step so `python3 scripts/check_rdd_coverage.py --strict` and the full gate exit 0 without waiting for a new Foundation release.

### Scope amendment · 2026-12-15

Checkpoint `3d1a7fa3` on `step/rdd-origination/10-controls` verified all 24 reader delta groups, passed 781 offline tests (including both approved fixture corrections and the protected pricing replay), mapped 361 setting-evidence rows, and verified 20 boundaries, leaving **236 held rows across 117 unique keys** blocking `check_rdd_coverage.py --strict`.

To clear all 236 remaining held rows while preserving every existing test and avoiding merge conflicts with `3d1a7fa3`:

1. **Other rule readers, through three ordered prerequisites (69 keys / 143 held rows):**
   - [10c-farm-rule-readers](10c-farm-rule-readers.md) owns 37 keys (77 rows) across `ar10`, `ar11`, `ar12`, `ar14`, `ar15`, `fca_rights_scope`, `review/llim.py`, and `review/ybs_owners.py` (`brr.secondary_market.designation_period`, `elig.*`, `llim.related_borrower.attribution`, `policy.native.outstanding_loans_prior_fye`, `policy.native.rural_home_loans_outstanding`, `policy.native.lending_limit_base_as_of`, and `lender.d05.*`, `d06.*`, `d07.*`, `d15.*` except `d15.part_time_approval`, and `d16.*`).
   - [10d-collateral-rule-readers](10d-collateral-rule-readers.md) owns 9 keys (17 rows) across `ar13`, `ar16`, `flood_escrow`, and `review/fzd.py` (`lender.d08.minimum_information_program`, `fzd.coverage_minimum`, `fzd.flood_escrow.applicability`, `fzd.nfip.regular_program_maxima`, `fzd.small_loan.original_term`, `policy.native.flood_cap_at_insurable_value`, and `lender.d12.*`).
   - [10e-consumer-rule-readers](10e-consumer-rule-readers.md) owns 23 keys (49 rows) across `ar06`, `ar07`, `ar08`, `ar18`, `ar21`, `mla_order_period`, `ar22`, and `review/hmda.py` (`ecoa.*`, `policy.native.regime_c_notice_days`, `lender.d03.*`, `lender.d23.*`, `hmda.excluded.small_amount`, `policy.native.hmda_reporter_*`, `lender.d13.*`, `lender.d18.no_assumed_proxy`, `mla.active_duty.order_period`, `atr.qm.small_creditor.asset_threshold`, `policy.native.qualified_mortgage_lending`, and `lender.d17.documented_portfolio_qm`).
   - Each prerequisite updates the exact receipt for its changed reader groups and keeps them held. They merge in order because the full check reads the shared receipt. After reconciliation, verify the reader groups and map all 143 rows in `docs/rdd-mapping.csv`. Use `verified_boundary` where Section 5 of [regulatory-decisions.md](../reference/regulatory-decisions.md) authorizes it.
2. **Remaining 48 keys / 93 held rows owned directly by `10-controls` (apply Section 5 of [regulatory-decisions.md](../reference/regulatory-decisions.md)):**
   - **Deadlines, calendars & reporting (17 keys / 20 rows):** Bind and test all 14 `deadline.dl_*` keys (`dl_09`, `dl_09a` ×2, `dl_11`, `dl_15`, `dl_16`, `dl_16_not_closed`, `dl_16_waiting`, `dl_18`, `dl_19`, `dl_20` ×2, `dl_21`, `dl_22`, `dl_23`), `trid.presumed_receipt.after_mailing`, `hmda.annual_reporting`, and `policy.native.institution_name` across `deadlines/engine.py`, `deadlines/notice_clocks.py`, `calendars.py`, `notices/render.py`, `notices/content.py`, `services/review.py`, `reports/hmda_completion.py`, and `operations/system.py`. Document exact legal-trigger caveats in `reason` rather than leaving rows `held`.
   - **HPML & HVCRE (`ar05_hpml.py`, `ar19_hvcre.py` — 10 keys / 29 rows):** Complete mapping and tests for `hpml.fhfa.county_limits`, `hpml.resale_appraisal_conditions`, `lender.d09.historic_replay`, `lender.d10.*` (4 keys), and `lender.d25.*` (`date_scope_review`, `property_ltv_evidence`, plus `material_change_review` as `verified_boundary` or active review check per Section 5.4).
   - **D04, D11, D15 & D19 controls (8 keys / 17 rows):** Resolve `lender.d04.cancel_queued_sends` (`src/los/notices/send.py`, synchronous immediate suppression on withdrawal), `lender.d11.outside_servicer_notice` / `lender.d11.model_content_review` / `lender.d11.other_notice_comparison` / `policy.native.flood_notice_lead_days` (`deadlines/flood_sibling_evidence.py`, `deadlines/flood_duties.py`, `services/flood_timing_review.py`), `lender.d15.part_time_approval` (`workflow/gates/g01_g04.py:ar11_scope_blockers`, protective hold or recorded second-approval/stressed-cash-flow clearance), and `lender.d19.event_time_revision` / `lender.d19.no_automatic_reset` (`calc/tolerance_revision.py`, `calendars.py`, `deadlines/trid.py`) per Section 5.3 of [regulatory-decisions.md](../reference/regulatory-decisions.md).
   - **Explicit `verified_boundary` rows (13 keys / 27 rows):** Classify `lender.d20.*` (6 keys / 12 rows — Compliance auditor boundary), `policy.native.hmda_lei` (remaining 1 `setting` row aligned with its verified `decision_evidence` row), unknown demo identities (`policy.native.credit_bureau_address`, `policy.native.credit_bureau_phone`, `policy.native.institution_address` — either `verified_boundary` or mapped via `synthetic_demo_profile`), and superseded static seeds (`policy.native.business_day_rule_reg_b_appraisal`, `policy.native.stock_requirement_pct`, `policy.native.stock_requirement_cap`) with real boundary tests in `tests/test_rdd_controls.py` per Section 5.4 of [regulatory-decisions.md](../reference/regulatory-decisions.md).
3. **Final verification:** Run `python3 scripts/dev.py test tests/test_rdd_reader_deltas.py tests/test_suite_projection.py tests/rules/test_rdd_farm_rule_readers.py tests/rules/test_rdd_collateral_rule_readers.py tests/rules/test_rdd_consumer_rule_readers.py` in addition to the unchanged exact gate in the header, confirming `check_rdd_coverage.py --strict` exits 0 with 0 held setting rows and 0 held reader groups.

The protected HPML resale test used October 8, 2026 to exercise a newly
reviewed contract with no dated threshold. Step 07p now supplies the standing
continuity row on that date. Baseline repair `701ba0c9` sets the missing-source
case outside both dated sources and keeps its assertions. A separate case
proves the authenticated continuity row supports October 8. Run
`python3 scripts/dev.py test tests/review/test_d10_resale_scope.py` with the
unchanged gate.

Complete the D12 closing evidence identified by 10d. For active policy,
require explicit building and pledged-contents allocations in the normal
closing gate, including a single applicable building. Establish the dispute
and reviewer qualification evidence through the supported policy assessment
path. Route a disputed private or mutual-aid policy to qualified review. A
missing dispute review does not justify rejecting insurance that already
meets the mandatory acceptance criteria. Prove the missing, supported and
historical cases in the existing controls tests. Keep the 10d reader's
protective holds and keep the exact gate.

Record `brr.secondary_market.designation_period` as `verified_boundary` with
the owner-approved LOS scope and the executed
`test_brr_missing_secondary_market_facts_preserves_request_scope`. The paired
Compliance evaluator owns the synthetic day and actual-sale proof.

## Full check on the plan baseline

The driver requires the full check before it can merge the reader steps.
The diagnostic at `a7039075` reproduced these failures before the reader
changes were merged.

- `test_escrow_real_small_creditor_exemption_applies` used matched policy
  with the historical escrow expectation.
- `test_bound_national_baseline_is_checked_before_any_first_lien_branch`
  received a missing spread source before the first-lien limit evidence check.
- `test_a_one_basis_point_difference_in_the_booked_rate_blocks_booking`
  stopped during setup because the AR-19 determination was indeterminate.

Verify the baseline repairs separately. Keep the existing assertions and
the full check. A passing focused gate does not complete this comparison.

Baseline commits `f2648eed` and `6f351f22` repair these three cases. The
combined run passed 70 tests. The IC-3 fixture records the planned closing
date before funding and keeps the booking assertion. The full check still
needs the reader inventory repair. The baseline code has 22 change groups.
The record contains six groups, including two with stale digests. Keep the
pending groups held when the record is refreshed.

The full runner also exposed a recursive witness launch during collection in
its scratch worktree. Repair `726806a4` keeps imports from launching either
witness script and lets direct CLI runs use the configured locked environment.
Scratch collection succeeded after the repair.

The running full check found the same missing planned date in the IC-5 funding
fixture. Commit `86c389f3` supplies the date in the shared fixture when it is
absent. The five IC-3 and IC-5 tests passed with their existing assertions.

The owner directed us to keep the IC-7 test unchanged on the bound runtime.
Use the independently approved local lending-limit base in standalone AR-15.
Record the divergent value and provenance in the determination and its
history. Keep the joined lending-limit review on hold for that mismatch until
the matching release is installed. Keep the standalone hold for a loader
value with no matching independent approval. Contract item 7 defines this
split between standalone and joined review.

The bound repair is on the plan branch at `db445d9b`. The original IC-7
test passed unchanged. A seeded approval produced a divergent determination
and a held LLIM case with no lending-limit inputs on the sealed request.
The local Compliance helper ran with the same pinned suite lock. Its loan
officer and examiner exchanges kept LLIM unavailable and returned the same
input and decision digests. LOS returned the policy mismatch for both roles.
The synthetic promotion exercised the history comparison and retained the
earlier divergent record. It used a simulated release binding. The combined
regression run passed 291 tests and skipped 15. The inventory still holds 515
setting evidence rows and 22 local reader groups.

The full baseline run at `db445d9b` reached 87 percent with failures and
timed out. Two HMDA file tests expect the fictional LEI in the bound
transmittal. The bound reader leaves this field blank. The MLA portfolio test
expects `covered` for a fictional bureau result. The rule records
`indeterminate` with the simulation result and no safe harbor. Both test
decisions are open.

Baseline repair candidate `5c130936` passed 28 seed tests and six focused web
tests. The reader stack through `8f7d5256` passed its focused gates and keeps
the receipt groups held. The governance slice at `e7d37459` passed eight
governance assertions and 63 calendar, retention and role tests. These
candidates await the full check.

### Unblocking directives and resolved baseline decisions · 2026-12-15

All remaining baseline failures and the 87% full-suite timeout have been diagnosed
on `plan/rdd-origination` (`584a4626`). Execute the following baseline repair
batch on `plan/rdd-origination` first, verify `python3 scripts/dev.py check`
passes cleanly, then merge the ordered reader steps and finish `10-controls`:

1. **Fix the 87% full-suite timeout (`src/los/suite_data.py`, `src/los/rdd_continuity.py`):**
   - Root cause: `_read_los_setting()` currently reads, JSON-parses, and
     canonical-re-serializes (`_canonical()`) `manifest.json` (106 KB),
     `projections/los.json` (320 KB), and `config/lending.json` (235 KB) plus
     re-validates `docs/rdd-continuity-decisions.json` (138 KB) on **every
     single setting read** (~34.4 ms uncontended / >80 ms under xdist load).
     Because `run_portfolio()` runs 10 times across the suite and `tests/web`
     alone invokes thousands of setting reads, `dev.py check` exceeds 15 minutes
     and times out at 87%.
   - Resolution: Keep reading exact raw file bytes and computing `SHA-256` on
     every call (never cache by file mtime/size, and keep live `rdd_binding`
     queries so `test_same_length_preserved_metadata_tampering_is_detected`,
     `test_binding_change_is_not_cached`, and
     `test_policy_adoption_same_size_tamper_holds` remain 100% unchanged and
     green). Cache the canonical-verified, key-indexed parsed dicts in memory
     keyed strictly by `(raw_sha256,)` (for `manifest.json`, `projections/los.json`,
     `config/lending.json`, and `docs/rdd-continuity-decisions.json`, plus
     pre-parsed continuity date windows). Return immutable views or copies so
     callers cannot mutate cached entries.
2. **Merge `candidate/rdd-origination-seed-timing` (`5c130936`) onto `plan/rdd-origination`:**
   - Resolves all **12 `tests/seed/` failures** (adds documented fictional
     `expected_closing_date=2027-03-15` to `data/seed/*/credit_request.csv` for
     dated AR-19 HVCRE evaluation) and all **29 `tests/web/` STE terminology
     failures** (`"request"` -> `"credit request"` in
     `src/los/web/routes/applications.py` and `"20 letters or digits"` ->
     `"20 alphabetic or numeric characters"` in
     `src/los/reports/hmda_fig_validation.py`).
3. **Fix the 2 `tests/notices/test_n01_n03.py` failures (`src/los/notices/render.py`):**
   - Root cause: `_param()` routes `institution_address` through
     `read_los_setting()`, returning the `synthetic_demo_profile` continuity
     value (`"1204 S Duff Ave, Ames, IA 50010"`) instead of the database
     parameter (`"100 Example Road, Sampletown, ST 00000"`) and preventing
     `test_n01_needs_the_creditor_address` from raising `ControlError` when
     `institution_address` is deleted from `parameter`.
   - Resolution (already proved in `3d1a7fa3`): Restrict the `read_los_setting`
     branch in `src/los/notices/render.py:_param()` to
     `"ecoa_agency_name_address"` only. Classify `policy.native.institution_address`
     as `verified_boundary` in `docs/rdd-mapping.csv` at `10-controls`.
4. **Decision on the 2 HMDA layout assertions (`tests/reports/test_hmda_lar.py`):**
   - Preserve **both** existing assertions in `tests/reports/test_hmda_lar.py`
     (`test_a_draft_file_has_the_word_draft_and_the_layout_of_the_guide` and
     `test_locked_export_reports_state_county_conflict_with_unchanged_transmittal`)
     **unchanged**, AND preserve `tests/rules/test_notice_policy_rdd.py`
     unchanged.
   - Resolution (already proved in `3d1a7fa3`): Add
     `include_demo_identity: bool = False` to `hmda_transmittal.profile()` and
     `hmda._render()`, and pass `include_demo_identity=draft` from
     `hmda.lar_file()`. Default `profile(rt, year)` continues omitting
     `synthetic_demo_profile` values; explicit `draft=True` LAR exports emit the
     tagged synthetic demo LEI (`DEMO00FARMCREDIT0000`) while still omitting
     `"Unknown"` fields. Classify all `policy.native.hmda_lei` rows as
     `verified_boundary` in `docs/rdd-mapping.csv` with the draft-profile
     boundary test in `tests/test_rdd_controls.py`.
5. **Decision on the MLA demo assertion (`tests/demo/test_mla_portfolio_draft.py`):**
   - Operator-approved fixture split (same pattern as the OI-02 escrow fixture
     correction above): On `2027-03-03`, D24 (`lender.d24.own_method_not_relied_on`)
     is active and explicitly forbids relying on the institution's own method
     for the demonstration. AR-21 returning `outcome == "indeterminate"` with
     `status == "covered_simulation"`, `basis == "fictional_only"`, and
     `safe_harbor == "not_established"` is the intended D24 behavior.
   - Update `test_mla_portfolio_isolated_fictional_source_and_primary_obligor`
     in `tests/demo/test_mla_portfolio_draft.py` to assert that current
     `2027-03-03` D24 behavior (`outcome == "indeterminate"`,
     `details["status"] == "covered_simulation"`, `details["basis"] == "fictional_only"`,
     `details["safe_harbor"] == "not_established"`), and add a separate explicit
     pre-adoption (`2027-03-02`) replay test in the same file preserving the
     original `outcome == "covered"`, `details["status"] == "covered"`,
     `details["safe_harbor"] == "not_established"`,
     `details["source_confidence"] == "staff_attestation_not_independently_authenticated"`,
     and `"32 CFR 232.3(g)"` assertions.
6. **Ordered merge and `10-controls` reconciliation path:**
   - After items 1–5 land on `plan/rdd-origination` and `python3 scripts/dev.py check`
     exits 0 with zero failures:
     - Reconcile and merge `10c-farm-rule-readers` (carrying `6ca1096d`'s D16
       local-release test alongside `48c39ae2`), then `10d-collateral-rule-readers`
       (`edcd4a2c`), then `10e-consumer-rule-readers` (`8f7d5256`), confirming
       each exact gate and clean `dev.py lint`.
     - Reconcile `10-controls` from checkpoint `3d1a7fa3` (preserving its 361
       mapped rows, 20 verified boundaries, D04/D05/D11/D19/HVCRE/deadline
       implementations) plus `e7d37459`'s governance fixes on top of merged `10e`.
     - Map/verify the remaining `10c`/`10d`/`10e` rows and `10-controls`-owned
       keys, promote all reader delta groups in `src/los/rdd_reader_deltas.json`
       to `"status": "verified"`, update `READER_DELTAS_SHA256`, and pass the
       unchanged `10-controls` gate (`check_rdd_coverage.py --strict` exit 0,
       0 held setting rows, 0 held reader groups). Then proceed to `11-snapshot`
       through `25-release-review`.

### Integrated controls evidence · 2026-12-15

The baseline at `29f8286c` completed `scripts/dev.py check` in 371 seconds
with zero failures. Farm, collateral, and consumer readers passed their
unchanged gates and Ralph full checks in that order. The operator approved
both HMDA amount mock adjustments at 10e. The original assertions remain.

Candidate `95d4cdb5` retained all 617 evidence identities. The unchanged
controls gate passed with no held setting rows or reader groups, 86 projected
files, two bound historical inputs, and 240 tests. The supplementary protected
reader, release, flood, committee, and HMDA run passed 671 tests. The release
and both protected HMDA LAR assertions retain their original bytes.

For non-consummation, the native copy-delivery status stays separate from
proof of a creditor decision. A linked denial verifies the narrow supported
path. Other final actions retain a review note in the native projection. The
actual committee date requires a current retained document. The annual HMDA
clock validates the dated retention terms and does not record a filing or
retention act. A qualified flood-policy review records scoped staff evidence.

The first full run found nine fixture failures. The matched HVCRE fixtures
now read the dated adoption policy with their existing release binding. The
AT-15 fixture records the exact allocation for its single building. All
existing outcome assertions remain. The test-ID baseline at `4cfb3f88`
precedes only the recorded controls scope amendments on the plan branch.

The full check at `ee668b4b` passed 26 catalog tests and 6,131 remaining
tests, with 20 skips and zero failures. The container file test for the
continuity catalog was collected and passed. Ralph reached the seed load
with the database from the previous run still present. A fresh database at
the same path passed the exact initialization and load commands with 120
seed rows. The independent suite-ID comparison retained all 5,977 baseline
IDs and added 200.
