---
id: 22-story
status: done
depends_on: [21-joined-proof]
touches:
  - docs/executive-overview.md
  - docs/executive-briefing.pptx
  - docs/executive-briefing.md
  - docs/README.md
  - scripts/check_exec_brief.py
  - scripts/AGENTS.md
  - tests/tools/test_exec_brief.py
lane: none
gate: python3 scripts/check_exec_brief.py && python3 scripts/dev.py test tests/tools/test_exec_brief.py
requirements: [R4]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T14:42:55Z"
evidence: gate passed 2026-12-16 at tree ec43e8d48c73 (driver-verified)
---

# Create the executive overview and slide deck

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Create the actual executive overview and editable PowerPoint under docs, plus an accessible text outline. Explain RDD in one lender story, follow a fact to a sentence, test, decision and review, show both audiences, the role of the people, one resolved disagreement, measured evidence, limitations and a pilot decision. Use the verified cycle summary. Aim for six story slides and six visible appendix slides of three domains each, plus an umbrella and auditor explanation. Apply the complete directory rule in regimes.md to both documents. Use actual clickable primary links and full expansions under acronym headings. Provide readable type and high contrast, logical reading order and useful alt text. Render all slides, inspect for clipping, and fix before committing. Keep build assets and render scratch outside Git. Update both indexes.

## Acceptance

Check PPTX structure, text runs and external hyperlink relationships per visible heading against the released directory. A missing expansion, hidden appendix or mismatched hyperlink must fail. Record visual inspection and anchor coverage, and confirm both files are tracked. No legal certification or invented metrics.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The [overview](../../../../docs/executive-overview.md),
[editable briefing](../../../../docs/executive-briefing.pptx) and
[accessible outline](../../../../docs/executive-briefing.md) are tracked.
The checker validates the visible expansions and links for 18 domains,
TILA and the separate policy auditor. All 12 slides were rendered in
PowerPoint and inspected. Two clipped slides were corrected and rendered
again. The deck covers the March APOR evidence gap; the full joined
proof governs any broader release claim.

### Resolution directives · 2026-12-16

After `21-joined-proof` lands, update `docs/executive-overview.md` and `docs/executive-briefing.md` (and `docs/executive-briefing.pptx` only if slide numbers/claims change — re-rendering and checking modified slides if edited) to cite the verified `test-cases/results/cycle-11-summary.md` record while preserving explicit synthetic/non-legal-advice limits. Run the unchanged header gate and mark `22-story` `done`.

## Closure evidence

The briefing and overview cite the verified synthetic joined record and retain scope limits. The checker verified all 18 visible domain links, TILA and the separate policy auditor. All four briefing tests passed. PowerPoint rendered every slide. The updated evidence slide was inspected without clipping, and the other 11 slide XML entries and authority link relationships match the prior deck.
