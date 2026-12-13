# HMDA transfer

Source: sibling revision `04769ee018c048758029502b0461c92fd1ddcf46`,
HMDA audit, plan, specification and issue review. The audit is a model reading,
not legal review. The source no-step entries F01, F04, F05, F06, F19 and F20
concern shared artifacts; they do not waive the regime work. The LOS uses its
own register, filing and monitoring paths. `audit-hmda-transfer-boundaries`
records the open interpretations and authoritative sources.

- **HMDA-F01 — covered in part; open.** `hmda_fig_format.py` and
  `hmda_cost_fields.py` distinguish evidenced `NA`, missing facts and exempt
  claims. `test_hmda_fig_cost_field_validity_edits_distinguish_empty_zero_and_not_applicable`
  checks this distinction. All source interpretation cases are not modeled;
  a permitted `NA` without its basis is not inferred. See the issue.
- **HMDA-F02 — covered and strengthened.** `hmda.income_thousands` rounds
  relied-on income in thousands, including negative values. The actual pinned
  FIG field 57 is alphanumeric, so the old numeric formatter did not reject a
  signed value; `test_locked_export_preserves_negative_income_in_thousands`
  confirms -12,500 becomes -13 after lock. V654 was not implemented; new
  `test_v654_*` cases reproduce that gap and check signed integers, NA and
  affordable units. `test_signed_income_does_not_allow_negative_other_numeric_fields`
  protects other fields. The 2026 and 2027 FIGs give the rule.
- **HMDA-F03 — covered.** `hmda.check_uli` and FIG V609 require two numeric
  suffix characters. `test_uli_letter_suffix_is_rejected_by_register_and_fig_export`
  checks both register validation and formatted output. A NULI needs separate
  exemption evidence; no blanket exemption is assumed.
- **HMDA-F04 — fixed in part.** `test_reverse_mortgage_unknown_is_not_false_or_automatic_na`
  failed before the change: the rate spread was numeric with an unknown reverse
  fact. FIG field 59 now stays open when that status is decisive. True gives
  evidenced NA, false can give the numeric spread, and an independent Reg Z
  exclusion can still give NA. `test_locked_reverse_scope_does_not_change_after_live_fact_edit`
  checks the locked value. Two existing numeric-spread tests now explicitly
  record false and retain their numeric assertions; their earlier fixture did
  not establish the condition. Other conditional fields retain their own
  evidence checks.
- **HMDA-F05 — covered.** AR-08 reads both agricultural purpose and each
  securing dwelling's primary agricultural use. `tests/rules/test_ar08.py`
  includes `test_agricultural_property_uses_each_securing_dwelling` and
  `test_agricultural_property_excludes_even_with_unknown_purpose`. AR-02
  distinguishes a farm with a dwelling from a farm with only a barn.
- **HMDA-F06 — covered in part.** The issue links the CFPB official
  interpretation and Appendix B. `docs/spec/` and the source audit are not a
  local pin of the entire sibling supplement. Remaining interpretation-driven
  conditional fields and source currency need review; do not claim complete
  supplement coverage.
- **HMDA-F07 — open.** The institution reporter parameters carry an
  institution decision. The LOS does not independently determine whether an
  ACA satisfies nondepository branch and MSA tests. The source answer is a
  counsel-confirmation question; the issue does not claim MSA coverage.
- **HMDA-F08 — covered in part.** `hmda_fig_monitoring.py` uses applicant and
  co-applicant slots and the recorded channel; `test_fig_monitoring_roles_keep_choices_text_and_observation_separate`
  and `test_fig_monitoring_unobserved_remote_refusal_is_not_in_person_refusal_or_unknown`
  exercise separate collection/observation cases. Appendix B asks for more than
  an export cell. No new intake collection rule is inferred from this transfer.
- **HMDA-F09 — covered in part.** FIG has four denial-reason positions;
  `hmda_fig_rows.py` maps the recorded decision reasons. The source cites the
  official interpretation; this work does not reclassify institution policy or
  prove every reason selected. `test_hmda_filing_golden_rejects_mutations`
  exercises the filing validator.
- **HMDA-F10 — outside LOS.** The sibling scope-note wording is not
  an LOS artifact. The issue states the LOS filing and validation limits.
- **HMDA-F11 — outside sibling catalog; covered in part.** The LOS has its
  own FIG layout and named gap reasons, and does not import the sibling
  catalog. Conditional cells are tested in `test_hmda_fig_cost_field_validity_edits_distinguish_empty_zero_and_not_applicable`.
- **HMDA-F12 — covered in part.** `hmda_fig_monitoring.py` separates race,
  ethnicity and sex by party; the role/observation test above covers them.
  Income comes from the institution's relied-on financial statement, not the
  sibling loan-officer routing. Full Appendix B intake duties remain separate.
- **HMDA-F13 — covered in part; open.** The issue cites primary Regulation C,
  Appendix B and dated FIG sources. The sibling authority export and duplicated
  quotation errors do not exist as LOS artifacts. This does not certify all
  LOS field citations.
- **HMDA-F14 — covered in part.** Institution reporter status is parameter
  evidence; AR-08 explains the recorded outcome. FIG export reports gaps and
  pending edits instead of asserting complete compliance. The sibling evaluator
  wording is not imported.
- **HMDA-F15 — fixed at lock; interpretation open.** The baseline API test
  `test_fiduciary_withdrawal_needs_review_before_quarter_lock` reproduced a
  silent successful lock. G-08 now holds the non-originated fiduciary exclusion;
  matching request-specific EV-16 and derived loan evidence establish an
  origination. A sibling-only EV-16 does not. Separate exclusion and documented
  compliance-review tests preserve those paths. AR-08 intake and independent
  Regulation B collection stay unchanged. The documented exclusion is free text
  and can repeat the unresolved claim; counsel review remains open.
- **HMDA-F16 — covered in part.** The LOS derives FIG multifamily fields from
  `collateral.residential_units`, not a separate `is_multifamily` flag.
  `test_selected_site_built_and_structured_address` and V654 numeric affordable
  unit test exercise that projection. Independent validation of a supplied
  multifamily flag is outside this model.
- **HMDA-F17 — covered in part.** V609 tests the digit suffix; a NULI or
  `Exempt` needs independent evidence, as in `test_score_exemption_needs_independent_evidence`
  and `_uli_valid`. The sibling pack and sample settings are not LOS data.
  Remaining unimplemented published edits remain visible as not run.
- **HMDA-F18 — covered in part.** New tests cover negative income, unknown
  reverse status, a fiduciary final action and county prefix conflict. Existing
  monitoring tests preserve missing co-applicant and remote refusal distinctions.
  Tests do not establish every unmodeled preapproval, optional field or address
  interpretation; the issue keeps these as review limits.
- **HMDA-F19 — fixed in part, scope limited.** `property_cells` retains the
  selected collateral county and its fact-version lineage; the locked export
  retains it after a live edit. The 2020 Census state-prefix table supports a
  partial conflict check (`V716-prefix`). Full V716 remains not run: it does
  not verify county existence, address, census tract, population or MSA.
  `test_locked_export_reports_state_county_conflict_with_unchanged_transmittal`
  checks the frozen FIG row and the transmittal.
- **HMDA-F20 — outside LOS.** The sibling's trace command and import path are
  not LOS artifacts. LOS uses its own gate and trace scripts.

## Named source issue dispositions

Institution criteria, voluntary reporting, preapprovals, timing order,
partial-exemption counts, quarterly recording, identifier duties, unpinned
formats and origination pointers remain separate institutional or scope review;
the LOS issue records the limits. The source's applied decisions on purchase
exclusions, business/home purpose, action codes, non-natural-person and
no-co-applicant sentinels, observation mode, denial reasons, rate spread,
partial exemptions, manufactured homes and affordable units are not blanket
waivers. LOS evidence is covered only by the cited paths and tests above;
unsupported cells stay missing or not run. The source changes its fiduciary
application result to review required, and does not decide counsel's reading.
The source sample-loan county correction and shared registry edits are not LOS
artifacts. No source-fetch waiver applies.

## Screen wording checkpoint

The full HMDA checkpoint at `50ba0c2e` passed 5,105 noncatalog tests and
failed two screen-text tests. Three FIG validation messages used a word that
these screens prohibit. The messages now describe the postal abbreviation and
geographic prefix in the screen's terms. The stored data, edit markers,
finding fields and validation checks are unchanged.

On 2026-12-12, both affected screen tests passed after the wording change.
The unchanged HMDA gate passed 70 tests and checked 141 issue files with no
problems. Lint, context and whitespace checks passed. The API and screen tests
used the offline cache outside the sandbox.

The repaired checkpoint at `9464c950` passed the full check on 2026-12-12,
with lint and formatting, 26 catalog tests, 5,107 other tests and 23 subtests.
The synthetic HTTP run at `50ba0c2e` passed all 68 cases across 3,328 API
calls. The later patch changed only display wording and the audit record.
Both runs used the offline dependency cache outside the sandbox.
