---
id: 07d-setting-reader
status: done
depends_on: [07e-reader-deltas]
touches:
  - src/los/suite_data.py
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - tests/test_rdd_setting_reader.py
lane: none
gate: python3 scripts/dev.py test tests/test_rdd_setting_reader.py tests/test_suite_projection.py tests/test_suite_import.py tests/deadlines/test_rdd_rights.py tests/reports/test_rdd_outcomes.py tests/workflow/test_rdd_rights.py && python3 scripts/check_rule_reads.py
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T02:35:43Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Read a dated setting from the matched LOS release

Farm and consumer rule readers need one authenticated path to select a
dated setting. The generic selector accepts already verified rows.
The borrower-rights reader has the only current authenticated path
and its verification is tied to that domain.

Reuse the known database binding, exact lock and manifest, and existing
typed date selector. Expose the shared read for the admitted LOS projection. Preserve the
existing borrower-rights path during the independent year-end work.
Step 10 can adopt the shared verification at its deadline writer. A setting for another consumer, a missing row, a mismatched
bundle, a different unit or selector, or unknown evidence must not
produce a configured value. Preserve supported historical behavior
at existing callers. Keep a setting key and dated row identity
available for native evidence and later reader reconciliation.
Implement no additional policy branches in this step.

Prove authority and failure through a normal bound runtime, including
same-length package content tampering, capability limited to the LOS
consumer, an out-of-window date, and a previously supported dated
borrower-rights row. Preserve the established importer and notice
assertions. Use the sealed source and no provider calls.

## Resume notes

The reader compares the database-bound lock, manifest identity, LOS projection and configuration bytes on each call. It requires an admitted LOS key, matching type, unit and selector, and one known dated row. It returns a typed value and release, row, source and window identity. It does not cache file metadata or write determinations. Existing D02 code is unchanged.

For an 08 or 09 rule, call `ctx.setting(key, unit=..., selector=..., value_type=..., as_of=...)`. On `None`, raise `MissingFact("setting", key, "verified_dated_row")` or keep the affected decision in review. When selected, use `selected.value` and attach `selected.bundle_id`, `selected.key`, `selected.row_id`, `selected.source`, `selected.as_of`, `selected.start`, `selected.end`, `selected.unit` and `selected.selector` to the resulting evidence. `ctx.setting_reads` also retains successful selections across dated contexts; it is not yet persisted by the engine.

Local focused setting tests cover real text, integer, decimal and boolean rows, exact date boundaries, unbound and mismatched releases, wrong consumer, and same-length tampering with restored modification times. The exact gate's test phase had 47 passes and one inherited failure: `tests/test_suite_projection.py::test_inventory_detects_new_source_and_strict_refuses_unconverted` reports an unclassified preexisting `ar05_hpml.py` rule literal. The reader does not edit AR-05 or the scanner. The lead must reconcile the frozen census and rerun the unchanged gate on the host before promotion.
