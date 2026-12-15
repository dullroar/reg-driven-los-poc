---
id: 10-controls
status: pending
depends_on: [08-farm-values, 09-consumer-values, 07i-flood-order, 07k-escrow-evidence, 07l-review-wire-v11, 07m-flood-reader-inventory, 07n-ybs-experience-evidence, 10a-retention, 20b-poc-prep, 10b-scorecard-projection]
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
  - src/los/web/forms.py
  - src/los/web/routes/applications.py
  - src/los/web/templates/applications/credit_reports.html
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
  - tests/test_rdd_controls.py
  - tests/test_rdd_reader_deltas.py
  - tests/test_suite_projection.py
  - tests/deadlines/test_conditions.py
  - tests/test_calendars.py
  - tests/test_retention.py
  - tests/api/operation_roles.d/rdd-d11-timing.csv
  - tests/api/test_rdd_d11_timing.py
lane: none
gate: python3 scripts/check_rdd_coverage.py --strict && python3 scripts/project_rdd.py --check && python3 scripts/check_parameters.py && python3 scripts/dev.py test tests/test_rdd_controls.py tests/test_calendars.py tests/test_retention.py tests/api/test_operation_roles.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Remove remaining lender defaults and enforce drift checks

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Join fragments and resolve remaining census sites. Cover institution zone and closures, delegation and role restrictions, scores including duplicate simulator bounds, review windows, notice routing, hold limits, retention, reporting defaults, denial and policy exceptions. Preserve least-privilege ceilings, non-waivable duties and control tests. Add negative mutation checks. The lead must split newly discovered extra files into bounded amendments before dispatch. Do not leave unmanaged settings because an edit falls outside touches. For large changes, split by responsibility after the census and keep a single integration owner. Complete D01–D25 across the applicable readers. Check every fragment against the decision register including immediate suppression, paper fallback, rights, calendar and retention triggers. Use the same dated release for each consumer. Close no mixed seed merely because its value now loads.

## Acceptance

Strict coverage accounts for all configurable sites, rejecting dead settings and undocumented fixed values. Two approved policy versions produce different behavior in the right window only. Run the protected role and calendar checks. Require at least one changed-value test or documented immutable protection test for each applicable choice. Demonstrate changed behavior without claiming new legal coverage.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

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
[the coverage ledger](../../../docs/rdd-mapping.csv).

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
