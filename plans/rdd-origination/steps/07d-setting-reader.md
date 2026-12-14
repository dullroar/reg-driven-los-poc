---
id: 07d-setting-reader
status: pending
depends_on: [07e-reader-deltas]
touches:
  - src/los/suite_data.py
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - tests/test_rdd_setting_reader.py
lane: none
gate: python3 scripts/dev.py test tests/test_rdd_setting_reader.py tests/test_suite_projection.py tests/test_suite_import.py tests/deadlines/test_rdd_rights.py tests/reports/test_rdd_outcomes.py tests/workflow/test_rdd_rights.py && python3 scripts/check_rule_reads.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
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

None yet.
