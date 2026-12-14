---
id: 10-controls
status: pending
depends_on: [08-farm-values, 09-consumer-values, 07i-flood-order, 07k-escrow-evidence, 07l-review-wire-v11, 07m-flood-reader-inventory, 07n-ybs-experience-evidence, 10a-retention, 20b-poc-prep]
touches:
  - src/los/calendars.py
  - src/los/clock.py
  - src/los/deadlines/**
  - src/los/retention.py
  - src/los/notices/**
  - src/los/services/**
  - src/los/controls.py
  - src/los/reports/**
  - src/los/workflow/**
  - src/los/operations/**
  - src/los/web/forms.py
  - src/los/suite_data.py
  - src/los/rules/base.py
  - scripts/check_rdd_coverage.py
  - src/los/rdd_reader_deltas.json
  - scripts/project_rdd.py
  - docs/rdd-mapping.csv
  - docs/rdd-farm.csv
  - docs/rdd-consumer.csv
  - tests/test_rdd_controls.py
  - tests/test_calendars.py
  - tests/test_retention.py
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

None yet.
