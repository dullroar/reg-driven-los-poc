# Shared findings

Source: sibling revision `04769ee018c048758029502b0461c92fd1ddcf46`,
`plans/regaudit/reference/owner-decisions.md` and `spec.md`.
The suite conventions are not numbered audit findings.

- **S-1 — fixed evidence visibility; LOS mark differs.** DT-1 and
  `src/los/reports/regimes.py` use `attention` for indeterminate coverage.
  The reason retains the determination rationale. The compliance file retains
  structured missing fact references; the screen already labels them.
  The existing determination drill-down exposes details by ID.
  `test_indeterminate_reason_preserves_recorded_fact_and_missing_evidence`
  exercises a recorded adverse fact with unknown coverage. LOS P-16 and
  `docs/spec/issues/e01-regime-status.md` make a missed legal deadline or a
  passed gate milestone `out_of_compliance`, even with unknown coverage.
  That is a different institution mark, not the sibling's Potential Issue.
  The existing issue records the mark and its limits; no gate changed here.
- **S-2 — covered with a mark difference.** `tests/reports/test_regimes.py`
  `test_an_open_deadline_that_is_near_needs_attention` tests open deadlines
  inside and outside the warning lead. `test_a_missed_legal_deadline_is_out_of_compliance`
  tests the missed state. An open deadline outside the lead does not change the mark;
  one inside it is `attention`. A missed legal deadline is
  `out_of_compliance`. The compliance file now retains the subject, trigger,
  due date and note for each row, including open rows. The gate still blocks
  missing proof under DT-1. The calendar uses dates, not time-of-day instants.
- **S-3 — covered within LOS scope.** `test_missed_valuation_policy_target_does_not_mark_ecoa_out_of_compliance`
  distinguishes a class O policy target from a class M legal deadline.
  `test_joint_intent_demo_exception_does_not_give_a_green_reg_b_mark` names
  the approved demo exception and retains `attention`. The compliance file
  retains underwriting standard exceptions and override authority and reason;
  `test_the_five_parts_of_a_denied_loan` covers the decision record. LOS does
  not use the sibling Potential Issue label.
- **S-4 — covered by existing separation.** `data/reference/parameters/`
  stores dated parameter versions and source metadata; institution choices
  are identified by source. No threshold was changed in this shared step.
  `test_expired_threshold_makes_real_hpml_rule_indeterminate` uses an
  expired threshold row. AR-05 returns `indeterminate` and names the
  missing parameter. The regime steps verify each cited amount and date.
- **R1, R2, R7, R9, R11 — fixed evidence visibility and covered in part.**
  The report retains subject, determination, rationale, citation and deadline
  clock; it now includes missing evidence and trigger. It does not
  create a second evaluator. Per-regime authority and staff actions remain
  assigned to the regime steps. The existing report and workflow paths are
  used. `test_the_five_parts_of_a_booked_home_loan` exercises the file.
- **R12 — covered by the LOS controls and final plan step.** The step gate
  validates this shared change. The final step runs combined LOS validation.
- **R3–R6, R10, R13 — outside LOS scope.** Provider requests, narration,
  builder versions, sibling release and live model checks do not apply to
  this deterministic transfer. No live call was made.

The source's fixed page limits and text markers are sibling controls, not LOS
requirements. LOS statuses are institution marks and are not legal findings.

The two focused evidence regressions fail at baseline `59e9ac0` and pass
with this change. The exact step gate passed outside the sandbox on
2026-12-12: 331 tests passed and 130 issue files had no problems.
The sandbox API test stalled at its AnyIO worker boundary.

## Dashboard presentation follow-up

The full suite exposed four failures in `tests/web/test_text_dashboard.py`:
the dashboard showed raw fact references from the preserved rationale. All
four failed in the scratch checkout before this change. The dashboard now
uses the compliance-file text formatter on displayed reasons. The stored
reason and operation output do not change. The four dashboard cases and the
focused compliance-file screen tests passed together: 11 tests. The unchanged
common gate passed again after the presentation change.

The full suite passed on the repaired common checkpoint `0118e9a`
(2026-12-12). `LOS_TEST_PROCESSES=6 python3 scripts/dev.py check` passed
26 catalog tests, 4,965 other tests, and 23 subtests. The isolated checkout
had identical tracked files.
