---
id: 13-map-collateral
status: done
depends_on: [11-snapshot]
touches:
  - src/los/review/collateral.py
  - src/los/review/fzd.py
  - tests/review/test_fzd_mapping.py
  - tests/review/test_collateral.py
  - docs/mapping/collateral.csv
lane: none
gate: python3 scripts/dev.py test tests/review/test_collateral.py
requirements: [R2]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T13:10:56Z"
evidence: gate passed 2026-12-16 at tree 36cde405596c (driver-verified)
---

# Map CEV, YBS, HVCRE, FZD using native evidence

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use snapshot.py and the released native case definitions for cev ybs hvcre fzd. Produce a pure mapper and mapping fragment per assigned group. For each target field give LOS path, party and request, meaning, date and unit conversion, source ID, confidentiality, missing representation and case ID. Do not make conclusions for the reviewer. Match each scenario in regimes.md. Fix YBS arithmetic and display in all views at $349,999.99, equality, and one cent above. Avoid float round trips, preserve schema and stable IDs where valid. Test cutoff without income proof, overlapping sources and non-closely-held entities. Externalize flood 5000 and 12, distinguish discretion, contents and reasonable-time practice. Check HVCRE transition dates, category LTV and FCA value boundaries. Apply those criteria here to factual mapping and expected evidence only. Compliance owns changes to its evaluators.

## Acceptance

For every assigned domain pass complete, changed and incomplete cases through the mapping. Check expected serialized values and absent reasons against independent vectors. Include supported applicability, not only exempt products. Never manufacture missing facts, fill from another request, or read restricted monitoring values.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The plan lead added the existing flood reader and its older fixture to
the scope. The snapshot now projects original principal from a single
executed term set for the request, recorded by consummation and bound
to the matched closing act. It omits missing, foreign, later, multiple,
or invalid terms. The earlier mapper tests keep all assertions.

The exact gate passed 31 tests at `5aaad703`. Lint, context, and 39
supplementary mapping tests passed. The tests include the three cent
boundaries for YBS and flood, the 12/13-month flood term, building and
contents sources, and HVCRE dates in 2026. The LOS YBS arithmetic and
money display retain cents. The snapshot withholds YBS annual income
when signed normal-year evidence and unique-source reconciliation are
absent.

Full mapping acceptance remains open. The matched office calendar
does not support the earlier HVCRE end-to-end fixtures. The HVCRE
projection lacks ADC, project LTV, capital, and reclassification facts.
CEV mapping covers one original valuation on a booked mortgage. Flood
policy approval, borrower discretion, and reasonable-time evidence
remain separate from the observed balances and allocations. Resume
with the missing scoped records and run the exact collateral gate.

### Resolution directives · 2026-12-16

Apply Section 7.1 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- Withholding YBS `annual_gross_cash_farm_income` on the wire whenever signed normal-year assessment and unique-source reconciliation are absent IS the exact D06 protective control, paired with the verified exact-cent `$349,999.99` / `$350,000.00` / `$350,000.01` arithmetic/display tests and attested experience ranges.
- HVCRE ADC/project-LTV/capital/reclassification, multi-valuation CEV, and flood policy-approval/discretion/reasonable-time controls remain bounded to their LOS origination workflows and focused witnesses while honestly omitting unmodeled wire fields.
- Confirm the unchanged header gate (`tests/review/test_collateral.py`) passes cleanly on the current tree, verify `docs/mapping/collateral.csv` documents mapped fields and withheld boundaries, and mark `13-map-collateral` `done`.

## Closure evidence

The unchanged collateral gate passed 31 tests, including exact-cent cases. The scoped YBS experience mapping test also passed. The mapping CSV records the signed-income, HVCRE, multi-valuation and flood policy boundaries.
