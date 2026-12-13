# YBS transfer record

The source is sibling commit `04769ee018c048758029502b0461c92fd1ddcf46`:
`plans/regaudit/reference/audits/ybs.md` and the approved YBS plan and spec.
The FCA [report description](https://www.fca.gov/bank-oversight/report-descriptions),
[YBS FAQ](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers)
and [BL-040](https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf)
provide the primary guidance. The definitions are adopted institution policy,
not statutory credit eligibility or proof of program compliance under
12 CFR 614.4165. No source finding is waived.

- **YBS-F01 — covered and dated.** The three parameters cite BL-040 and mark
  institution policy. The rows start 2024-01-01. Before that date there is no
  effective row and the result is indeterminate; see `test_bookletter_parameter_rows_start_in_2024`.
- **YBS-F02 — covered.** `_age` uses the actual birthday and the maximum is
  inclusive. `test_the_birthday_on_the_transaction_date_counts_as_reached` covers
  age 35 and the next birthday.
- **YBS-F03 — covered.** The adopted Small test uses normal gross cash farm
  income below $350,000, not sales or an inclusive threshold. Existing income
  boundary tests and the dated parameter test cover the 2024 start. The newest
  statement is only a normal-income proxy; see `audit-ybs-classification-evidence`.
- **YBS-F04 — fixed.** AR-14 uses the actual child loan consummation date when
  available, otherwise the planned date or current evaluation date. Parameters
  resolve on the same date. The actual-loan listener refreshes the determination
  before booking. The new rule and closing tests reproduce the planned-date error
  on the original rule and engine and pass with the change. Multiple inconsistent
  actual loan dates and a future actual date require review.
- **YBS-F05 — fixed with historical boundary.** A documented closely held sole
  obligor's own income can establish Small even when no individual owner supplies
  Young or Beginning. `test_closely_held_entity_small_income_does_not_require_a_material_owner`
  reproduces the old false result. The explicitly approved correction to
  `test_ybs_nonfarmer_influential_owner_does_not_qualify_entity` keeps the
  nonfarmer owner's Young and Beginning flags false, while the farmer entity's
  $100,000 income makes Small true. The new branch requires policy review before
  2026, consistent with the FAQ's forward-looking date. The open issue records
  material-interest criteria, incomplete owners and mixed-entity policy.
- **YBS-F06 — covered with reading.** `_is_farmer` uses owning agricultural land
  or agricultural production; scope requires supported title I/II producer
  authority and filing evidence. `e01-seed-consumer-ar14-consumer-loan` records
  the distinction between a farmer and a non-farmer rural-home borrower.
- **YBS-F07 — covered with scope.** AR-14 is a loan classification, not a
  statement about the association's program. A determined result can support
  its classification but does not prove compliance with 614.4165. Unresolved
  scope and flags remain visible and block booking; the issue records the boundary.
- **YBS-F08 — fixed by effective parameter.** Each parameter resolves at the
  loan date with its version recorded. The 2024 GCFI threshold is used only when
  effective; earlier cases require review. No simultaneous incompatible sales
  limit is cited as the applicable threshold.
- **YBS-F09 — sibling presentation outside LOS.** AR-14 describes its actual
  flags, aggregate income and date. It does not use the sibling attribution
  narrative. The primary-obligor and entity tests cover the relevant behavior.
- **YBS-F10 — covered with policy issue.** `not_ybs` means no YBS flag, not
  ineligibility for credit. Owner influence is a recorded material-interest
  input; its institutional definition and mixed entities remain open in the issue.
- **YBS-F11 — sibling prompt outside LOS.** No sibling agent or prompt is part
  of the LOS. The source no-step track rename is retained as a source disposition;
  LOS reports describe classification, not FCA loan eligibility.
- **YBS-F12 — bounded and open.** The local issue names the booked subset,
  projected/historical scope, missing owner and income evidence, and excluded
  program and portfolio questions. See also `e01-seed-consumer-ar14-consumer-loan`.
- **YBS-F13 — sibling source artifact outside LOS.** This transfer reads the
  pinned sibling audit and primary sources; it does not import the stale extract.
- **YBS-F14 — covered at LOS boundary.** The source parent owns its sample-loan
  update. LOS AR-14 deduplicates signed primary obligors, excludes guarantors and
  sums the actual obligors' incomes; joint tests remain protected.
- **YBS-F15 — covered and source artifact outside LOS.** The sibling model
  result is a parent-plan artifact, not a LOS determination. Missing dates,
  incomplete evidence and impossible chronology remain review results. The
  source's entity-kind and mixed-outcome questions remain in the issue. The LOS
  distinguishes individuals and entities but does not decide trust or succession
  treatment from a separate entity-kind fact.
- **YBS-F16 — regressions added.** Tests cover actual versus planned date,
  effective parameter history, unsupported pre-2026 entity interpretation,
  impossible birth and start years, year-only experience and the independent
  entity income. The real closing and booking test checks snapshot immutability.

The source owner adopted the 2024 definitions, the FAQ entity and primary-obligor
rules, and the 613.3000 producer reading, each with counsel caveats. The sibling
kept its determined-classification label and kept `Not Eligible` as a category
label, not a lending decision. Its three no-step dispositions for the shared
agent track, joint sample and old model result remain with that parent plan.

AR-14 is version 4. The closing-date fact creates a normal rule rerun and preserves
parameter version IDs in the new determination. The rerun is limited to that
request's AR-14; the normal all-rule run is unchanged. Before first booking,
the same scoped refresh also covers a loan consummated before this change. The
workflow regression shows the old booking path would freeze the stale version;
the refresh replaces it before snapshot. A refused booking rolls the refresh
back with the rest of the transaction. Existing snapshots are immutable.
The report continues to select booked loans by booking date. The catalog now names
the funding FCB or ACB as the recipient of annual association data; the bank
aggregates and reports to FCA. The filing date follows annual instructions, and
this LOS report is a booked-loan subset, not a complete filing. The approved API
catalog test correction keeps the separate HMDA receiver unresolved.

The full checkpoint passed 5,196 tests and 23 subtests, with seven web failures.
The YBS timing sentence contained wording prohibited by the existing screen style
check, and the web directory test still expected the old unverified YBS recipient.
The timing sentence now points to the same annual instructions, and the web test
checks the funding bank while retaining the separate HMDA and other receiver
assertions. All seven affected web cases and the 67-test YBS gate passed after
the repair. The earlier synthetic system run at `8ef6c77c` passed all 68 cases
across 3,341 API calls, and the demo prepared 29 files. On 2026-12-12 the
independent full recheck on the corrected scratch tree `1b0cef63` passed lint
and formatting, 26 catalog tests, 5,203 other tests and 23 subtests. This
checkpoint's repair landed as `20698056`. Tests used synthetic data and local
transport outside the sandbox.
