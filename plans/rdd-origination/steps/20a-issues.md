---
id: 20a-issues
status: done
depends_on: [20-tour]
touches:
  - docs/rdd-issues.csv
  - docs/rdd-issues.md
  - docs/spec/issues/**
  - docs/spec/rdd-suite.md
  - scripts/check_rdd_issues.py
  - scripts/AGENTS.md
  - tests/tools/test_rdd_issues.py
lane: none
gate: python3 scripts/dev.py test tests/tools/test_rdd_issues.py && python3 scripts/check_rdd_issues.py && python3 scripts/check_issues.py
requirements: [R5]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T14:28:00Z"
evidence: gate passed 2026-12-16 at tree 78d119d8f052 (driver-verified)
---

# Reconcile all 63 LOS entries without erasing residual risk

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use the imported inventory and schema. Publish docs/rdd-issues.csv and a brief before/after by domain in docs/rdd-issues.md. Recount actual statuses from native sources. Match by frozen ID and locator, never by row number after edits. Keep new items separate. Correct proved stale entries under native conventions. Cite tests, policy key or authority and effective dates. Preserve the old rationale. Track unsupported authority, missing acts and deliberate product boundaries separately with owner and next proof. A decision does not supply missing evidence. Update the scripts index. Use the 9 open and 54 deferred originals. Keep separate references to deferred numbered requirements. Test the three new evidence workflows before moving their issue statuses. Document partial resolutions against the appropriate D IDs.

## Acceptance

Validate the ledger against the export, native sources and actual test references. Reject unassigned, double counted, unsupported or lost items, hidden deferrals, changed statuses without evidence or untested adopted defaults. Show before/after totals including unchanged entries. Keep an explicit reason and next step for each residual. Show a mixed entry split into completed policy and a remaining evidence or legal question. Preserve revision 5 and historical transfer records.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The issue gate ran at `02eb969397b66462a880c82d6138ffd92ecdd41e`.
Both focused issue tests passed. All 63 frozen IDs are accounted for, and
the native issue checker found no problems across 153 files. Keep the
original dependency on the full tour and record its remaining evidence
in [20-tour](20-tour.md).

### Resolution directives · 2026-12-15

Apply Section 6 of [regulatory-decisions.md](../reference/regulatory-decisions.md) to all 63 LOS seeds:
- Reconcile `Authority` seeds against Sections 1–4 with exact `.gov` citations (`reconciled_authority` or `deferred_legal_boundary`, retaining `counsel_review_required_before_production: true`).
- Close `Decision` seeds (`policy_implemented`), `Boundary` seeds (`excluded_boundary_verified`), proved `Proof`/`Trace` seeds, and `Build` seeds (noting explicit `wire_scope_limit` where intentionally bounded by v1.1). Do NOT block waiting for pre-production counsel sign-off or a new Foundation release.

### Resolution directives · 2026-12-16

Apply Section 7.3 of [regulatory-decisions.md](../reference/regulatory-decisions.md), following the proven `compliance_poc` `11a-issues` pattern:
- Keep `docs/rdd-issues.json` immutable as the frozen Foundation baseline (preserving `test_current_frozen_snapshot` and `test_missing_seed_and_unproved_closure_are_rejected` in `tests/tools/test_rdd_issues.py` unchanged).
- Append live Section 6 reconciliation columns (`live_disposition`, `live_evidence`, `live_residual`, `live_next_proof`, `counsel_review_required_before_production`, `live_setting_key`, `live_setting_evidence`, `live_setting_test`, `live_wire_scope`) to `docs/rdd-issues.csv` covering all 63 LOS seeds, update the before/after domain summary in `docs/rdd-issues.md`, and enforce both baseline and live column validation in `scripts/check_rdd_issues.py` + `tests/tools/test_rdd_issues.py`.
- Run the unchanged header gate and mark `20a-issues` `done`.

## Closure evidence

The unchanged gate passed. The checker accounted for 63 frozen and 63 live entries, and the native issue checker verified 153 files. The baseline JSON is byte-identical. The live ledger records setting bindings, exact source and test references, Foundation 1.1 wire limits, and the residual and next proof for each entry. Authority entries retain the counsel requirement.
