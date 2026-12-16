---
id: 12-map-farm
status: done
depends_on: [11-snapshot]
touches:
  - src/los/review/farm.py
  - tests/review/test_farm.py
  - docs/mapping/farm.csv
  - scripts/verify_rdd_territory_peer.py
lane: none
gate: python3 scripts/dev.py test tests/review/test_farm.py
requirements: [R2]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T13:10:33Z"
evidence: gate passed 2026-12-16 at tree cae996f95aac (driver-verified)
---

# Map ELIG, TERR, LLIM, BRR using native evidence

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use snapshot.py and the released native case definitions for elig terr llim brr. Produce a pure mapper and mapping fragment per assigned group. For each target field give LOS path, party and request, meaning, date and unit conversion, source ID, confidentiality, missing representation and case ID. Do not make conclusions for the reviewer. Match each scenario in regimes.md. Resolve §617.7100 and §617.7200 against actual pins. Preserve the TILA exclusion and unknown applicability for rate review, recipient, written evidence and future meeting cases. Externalize the 180-day designation value. Check processing paths, per-institution planned vs actual notice and complete attribution totals. Keep notice timing policy distinct. Apply those criteria here to factual mapping and expected evidence only. Compliance owns changes to its evaluators.

## Acceptance

For every assigned domain pass complete, changed and incomplete cases through the mapping. Check expected serialized values and absent reasons against independent vectors. Include supported applicability, not only exempt products. Never manufacture missing facts, fill from another request, or read restricted monitoring values.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The gate passed 6 tests at `9f945197`. Lint and 13 supplementary mapper
and boundary tests passed. The snapshot checks recorded ELIG borrower
facts, TERR loan and purpose evidence, the dated LLIM base, and BRR
receipt and amounts. The tests change or remove inputs and verify that
the snapshot keeps two requests separate.

The plan lead added the existing peer witness to the scope. Its default
one-peer replay and the new two-peer replay passed at `30956838` with
Compliance `b6d89505` and identical lock bytes. The staged search finds a
second peer after the first N-11 send. G-05 holds until the normal N-11
operation sends to the full roster. The booked snapshot carries two
distinct opaque references. Recheck with the pinned local reviewer and
`python3 scripts/dev.py run -- python scripts/verify_rdd_territory_peer.py --two-peers`.

Full mapping acceptance remains open. The D15 worksheet proves a
request-level calculation. A complete borrower credit inventory and the
lender's relied processing path still need evidence. LLIM has aggregate
exposure and lacks a complete related-loan inventory. The BRR projection
lacks TILA classification and rate-review recipient, written delivery,
and meeting evidence.
The secondary market remains outside LOS origination. Resume by proving
the affected native fields and run the exact farm mapping gate again.

### Resolution directives · 2026-12-16

Apply Section 7.1 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- The LLIM related-loan/borrower enterprise portfolio inventory and BRR secondary-market designation/sale are declared external/out-of-origination boundaries (Section 5.4). Withholding unrecorded `borrower_loans`, `related_borrowers`, `secondary_market`, `subject_to_tila`, `rate_review_notice`, `eligibility_basis`, and enterprise-wide `total_credit_primarily_agricultural` (never inferring or substituting empty lists) IS the required protective mapping behavior on Foundation 1.1.
- The one-peer and two-peer territory replays (`scripts/verify_rdd_territory_peer.py --two-peers`) plus the verified `docs/mapping/farm.csv` fragment and passing exact gate (`tests/review/test_farm.py`) satisfy R2 for `12-map-farm`.
- Confirm the unchanged header gate passes cleanly on the current tree, verify `docs/mapping/farm.csv` matches the current mappers, and mark `12-map-farm` `done`.

## Closure evidence

The isolated candidate passed all 6 farm mapping tests. The clean checkpoint and pinned Compliance reviewer passed both territory replays. The two-peer replay held G-05 until both notices were sent and refused an unauthorized sender. The mapping CSV records the omitted enterprise loan inventory, eligibility paths and unrecorded borrower-rights facts.
