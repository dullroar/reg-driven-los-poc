---
id: 25-release-review
status: done
depends_on: [24-accept]
touches:
  - docs/rdd-acceptance.md
  - docs/README.md
lane: none
gate: python3 scripts/verify_rdd_join.py --live-local --check-record && python3 scripts/check_exec_brief.py && test -s docs/rdd-acceptance.md && python3 scripts/check_context.py
requirements: [R4]
agent: operator
claimed_by: operator
claimed_at: "2026-12-16T15:16:56Z"
evidence: gate passed 2026-12-16 at tree dc32a9b66689 (operator step, driver-verified)
---

# Check all five business artifacts and the paired setup

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Operator only. Use local clean checkouts for the same releases. Follow both GETTING_STARTED guides from scratch and exercise each standalone launch and the paired launch. Check the three README files, executive overview and all visible slides against the foundation directory. Click each primary link, verify regulator, law and paragraph, check the separate audit policy, and confirm both POC READMEs link directly to both LOS artifacts. Make a short dated acceptance note with exact revisions, acquired sources, working routes, real findings, unresolved publication links and exclusions. Add the note to the docs index. Do not publish.

## Acceptance

Inspect every slide render. Repeat the five-person walk. No broken local target, hidden restriction, undocumented skipped test or unanswered material discrepancy. Label external links awaiting publication, verify local equivalents and withhold release claims until confirmed.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The [local acceptance note](../../../../docs/rdd-acceptance.md) records
the slide render, official link checks and dated alternatives. Fresh local
standalone launch reached the LOS role-selection page. The Compliance
offline guide was replayed from a clean archive with its own interpreter.
The wider joined proof, strict holds and pending release links keep
this step open.

### Resolution directives · 2026-12-16

Apply Section 7.3 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- After `24-accept` is `done`, update `docs/rdd-acceptance.md` (and link it in `docs/README.md` if needed) against the final clean integrated LOS revision and completed clean Compliance revision `d2acf62e278770b4838cbf4b6a55901f3522ad56`.
- Record the verified strict LOS coverage (0 held setting rows, 0 held reader groups), verified strict Compliance coverage, verified 18-domain + D01–D25 joined record, full suite + 70-case HTTP pass, clean local standalone and paired launch checks, and slide inspection.
- Keep pending external publication links, synthetic-data exclusions, and `counsel_review_required_before_production: true` explicitly labeled without blocking on remote GitHub publication. Run the unchanged header gate (supplying the pinned Compliance env vars) and mark `25-release-review` `done`.
