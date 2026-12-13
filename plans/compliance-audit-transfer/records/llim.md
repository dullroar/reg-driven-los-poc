# Lending limit transfer

Source: sibling revision `04769ee018c048758029502b0461c92fd1ddcf46`,
LLIM audit, plan, specification and issue review. The audit is a model reading,
not legal review. The sibling source follow-up reverses the 2026-12-10
no-grandfather default for qualifying pre-2012-07-01 commitments, subject to
counsel confirmation. It keeps a failed permission distinct from a proved
limit excess and limits abundance of caution to a guarantee. No source finding
is waived by the source-fetch record.

- **LLIM-F01 — fixed in part; portfolio reconciliation open.** AR-15 derives
  totals from party `existing_exposure`, attributed exposure and commitments.
  No separate file-total field drives the calculation. A 15m scoped guarantee
  asserted included in a 10m provider exposure gave `within_limit` at baseline.
  `test_included_guarantee_conflict_is_visible_and_blocks_provider_decision`
  records that exact case through the guarantee API, reads the AR-15 conflict
  and verifies G-03 stops the offer. `audit-llim-portfolio-boundaries` records
  the missing independent portfolio total and inventory.
- **LLIM-F02 — outside origination; open duty.** AR-15 and G-03 evaluate a
  proposed offer, not a board plan for a past violation when no loan is made.
  The source decision retains that independent 614.4360(c) duty. The issue
  records the limit; an authorized denial is not blocked by this offer gate.
- **LLIM-F03 — covered in part; review open.** A disputed inclusion is an
  explicit conflict, not a proved legal shortfall. `test_valid_same_terms_exception_is_not_an_included_exposure_conflict`
  checks a supported exception before the new comparison. The LOS does not
  compare a separate filed total against each excluded portion; see the issue.
- **LLIM-F04 — covered in part.** AR-15 returns an amount outcome, not a
  standalone merger-permission violation. G-03 uses the determination for an
  offer. Merger permission is not modeled and stays outside this origination
  path; a failed permission is not itself an over-limit total.
- **LLIM-F05 — covered in part; portfolio completeness open.**
  `test_missing_exposure_cannot_clear_the_lending_limit` holds when a known
  related party's exposure is missing. A query with no relationship rows is
  not proof of a complete inventory; the issue records that unmodeled gap.
- **LLIM-F06 — fixed in part.** Scoped liability needs coverage amount or
  percentage and current exposure versions. `test_guarantee_rejects_unproven_coverage_without_a_partial_record`
  checks the API; the new conflict tests compare the actual included liability
  to the provider amount. Unknown is not treated as zero.
- **LLIM-F07 — outside origination.** Merger renewal and its end date are not
  an AR-15 permission path. The source decision requires the extension end
  within one year and retains counsel questions; see the issue.
- **LLIM-F08 — outside origination; open historical boundary.** The source
  changes its earlier owner default for qualifying commitments before
  2012-07-01. AR-15 has no advance-on-old-commitment permission model and does
  not decide that exception. Historical balances are still needed in the
  recorded portfolio exposure. See the issue and 614.4361(b).
- **LLIM-F09 — covered in part.** `_guarantee_liability` reads
  `same_terms_evidence` only on `enhancement_type == guarantee` and verifies
  dates and current protected-exposure version. `test_guarantee_same_terms_requires_scoped_complete_proof`
  tests both valid and failed assertions. The source's guarantee-only reading
  remains for counsel confirmation; no analogous blanket co-maker exception
  was added.
- **LLIM-F10 — open input scope.** `existing_exposure` is a portfolio-query
  stand-in. The product does not prove inclusion of every loan or commitment
  under 614.4350, including guarantees given and similar obligations. The
  issue requires an authoritative portfolio inventory rather than an
  invented duplicate total.
- **LLIM-F11 — covered in part.** Control and supported interdependence each
  attribute related exposure; scoped guarantee liability is separately read.
  `test_guarantee_independent_control_precedes_unproved_interdependence` and
  `test_guarantee_typed_interdependence_requires_review_below_threshold_does_not`
  preserve the independent paths and the narrower unsupported-evidence hold.
  The source's designation and inclusion labels are not LOS rule outcomes.
- **LLIM-F12 — outside LOS transaction boundary.** A new origination is the
  AR-15 entry. Historical purchased interests can be included in the recorded
  exposure aggregate, but loan-sale/purchase permission is not evaluated.
- **LLIM-F13 — open input semantics.** AR-15 reads ownership, voting,
  receipts and commingling facts, but does not independently verify each
  defined term or the complete related-party inventory. The issue records the
  source and owner/counsel decisions needed; no missing fact is presumed zero.
- **LLIM-F14 — open scope.** `audit-llim-portfolio-boundaries` states the
  portfolio, transition, merger, violation-plan and board concentration-policy
  limits. FCA risk classification and borrower grading are separate from the
  lending-limit result; neither is inferred from the other.
- **LLIM-F15 — fixed in part.** The included-guarantee conflict now reports
  actual recorded and computed amounts and no false missing-fact path. A
  genuinely absent related exposure remains a named missing fact. The source's
  violation-plan dates are outside this origination route.
- **LLIM-F16 — covered in part; history open.** Parameters remain dated
  regulatory and institutional reference data. AR-15 reports its computed
  amounts and limit. The source pack's former 2021 date is not an LOS pack;
  historical applicability and transition remain open in the issue.
- **LLIM-F17 — covered in part.** Existing tests cover limit boundaries,
  missing related exposure, guarantee scope and duplicate guarantees. The new
  tests cover aggregate included claims, exact duplicate scope, valid exception
  and independently proved over-limit lower bounds in both borrower orders.
  No claim is made that unmodeled servicing cases were executed.
- **LLIM-F18 — outside origination.** The source requires a plan date no
  earlier than violation identification and distinguishes the 90-day period.
  AR-15 has no violation-plan event or permission; the issue records that duty
  as outside the current route.

## Source issues and lineage

The source issues on grandfathering, merger extension, separate exclusions,
charged-off amounts, FCA action, full portfolio inclusions, excluded borrowers,
board limits and loan/commitment terms are not blanket waivers. They remain
subject to the source decisions and the LOS boundaries above. The earlier source
no-grandfather default was replaced by the 2012 transition decision. The source
continues to count one obligation once and full control or independent
interdependence can attribute the related loan; this step does not relax those
checks. The direct-lender association is the modeled lender; bank look-through
and other lender limits remain outside scope.

AR-15 changed from implicit version 1 to version 2. A new run supersedes the
prior current determination, while prior determinations and locked snapshots
remain historical evidence. Existing overrides attach to the prior
version and do not transfer automatically.

The G-03 offer blocker retains `AR-15_INDETERMINATE` for an included-exposure
conflict and presents the recorded conflict rationale, including both amounts,
instead of describing the known conflict as a missing fact. The ordinary API
regression verifies the recorded guarantee, determination and blocker text.
The exact step gate passed 46 tests and the issue check; the adjacent guarantee,
relationship and G-01–G-04 checks passed 87 tests. Lint, context and whitespace
checks passed. The separate rule-read check reports the unchanged dynamic
parameter call in `ar05_hpml.py:276` from HEAD, outside this step.

The synthetic HTTP run at `d4b7b30a` passed all 68 cases on 2026-12-12
across 3,341 API calls. It ran against a local-only API outside the sandbox
with the offline dependency cache.
