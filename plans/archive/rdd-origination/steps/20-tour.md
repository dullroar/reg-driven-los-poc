---
id: 20-tour
status: done
depends_on: [19-screen]
touches:
  - test-cases/cycle11_rdd.py
  - test-cases/run.py
  - test-cases/cases.py
  - test-cases/data.py
  - test-cases/flows.py
  - test-cases/harness.py
  - test-cases/README.md
  - data/demo/portfolio/**
  - tests/review/test_join.py
  - tests/browser/rdd_review_check.py
  - docs/demo-script.md
  - docs/job-aids/**
  - docs/run-with-docker.md
  - launch/**
  - Dockerfile.demo
  - .dockerignore
  - scripts/verify_rdd_join.py
  - scripts/verify_rdd_portfolio.py
  - scripts/verify_rdd_decisions.py
  - scripts/verify_rdd_flood.py
  - scripts/verify_rdd_flood_contents.py
  - scripts/verify_rdd_hvcre_dates.py
  - test-cases/cycle4_clock_register.py
  - test-cases/cycle5_credit.py
  - tests/tools/test_decision_witness_runner.py
  - scripts/AGENTS.md
lane: none
gate: python3 scripts/dev.py test tests/review/test_join.py && python3 scripts/verify_rdd_join.py --fixtures && python3 scripts/check_api_parity.py --docs
requirements: [R3]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T14:11:53Z"
evidence: gate passed 2026-12-16 at tree a1c983f01062 (driver-verified)
---

# Prove the cases through normal operations and the real reviewer

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Build a repeatable offline harness with --fixtures for local checks and --live-local for a real subprocess, synthetic database, normal HTTP operations and a visible-flow browser test in headless mode. Reuse C10-01 and C10-02, 16-hpml, 09-booked-farm, 13-flood-no-insurance and 17-over-lending-limit. Add narrowly scoped synthetic cases for gaps. Bind each to selected request IDs and the release. Test every domain in regimes.md, the five-person tour, a counteroffer and the one-cent example. Keep the old HTTP suite intact. Make the local paired launch easy and document the standalone Docker behavior. Refresh scripts index. Exercise real successor delivery, catch-up year end, and corrected open versus locked originator claims. Teach --live-local to join both issue ledgers to the release, compare D01–D25 reader evidence and validate both role projections against all canonical IDs and citations. Use disposable ledgers for --fixtures. Require real ledgers at the join.

## Acceptance

The fixture check detects an omitted domain, all-unknown mapping, hidden failure, false match or invalid link. A real run must additionally check role parity, stale rerun, cold latency, stopped helper, viewing rights and no LOS writes. No paid endpoint or mock acceptance at the operator join. A stale disposition, fake fulfillment by policy, omitted domain, inherited result or unreported residual must fail.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

`--fixtures` checks the authenticated bundle and rejects missing domain
entries, unchanged/native fixture outcomes, hidden unavailable results,
false comparison proofs and invalid input links. The live portfolio also
exercises a booked mortgage, a denial before and after its notice, an
accepted counteroffer, and local helper failure. The
[portfolio matrix](../../../../test-cases/results/cycle-11-portfolio-matrix.csv)
enumerates actual case results and remaining domain holds. The original
tour still requires the remaining probe and decision outcomes in both readers.

### Resolution directives · 2026-12-16

Apply Section 7.2 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- `scripts/verify_rdd_portfolio.py`, `scripts/verify_rdd_decisions.py`, and `tests/tools/test_decision_witness_runner.py` are now in `touches`.
- Expose a reusable same-pair runner helper from `scripts/verify_rdd_decisions.py` (preserving its CLI and all assertions in `tests/tools/test_decision_witness_runner.py`) and call it from `scripts/verify_rdd_portfolio.py:observe()` so the unscoped joined run executes all 25 real applicable-reader witnesses (`D01`–`D25` in `WITNESSES`) sequentially in isolated subprocesses against the exact clean LOS + Compliance pair and identical `suite.lock.json`.
- Record `"status": "verified"` for a decision ONLY when its live witness exits 0 and passes `_validate_output(kind, stdout)` with zero pytest skips; record `"status": "failed"` on any error, timeout, skip, or unexpected output so `require_full_acceptance(report)` fails loudly.
- Preserve each decision's `witness`, `evidence_scope` (`SCOPES.get(decision, "paired_applicable_readers")`), and verbatim residual `hold` in `render(report)` without hiding scope boundaries. Keep `render(report)` strictly deterministic (omit volatile durations, temp paths, or non-deterministic stdout hashes) so `--live-local --record` and `--live-local --check-record` match byte-for-byte.
- Include `scripts/verify_rdd_decisions.py` and the witness script files in `input_hash()` so edits to any witness invalidate committed records.
- Keep `require_full_acceptance(report)`'s four invariants unchanged, add focused unit tests in `tests/review/test_join.py` covering D01–D25 verification and failure/skip rejection, run the unchanged `20-tour` gate, and mark `20-tour` `done`.

## Closure evidence

The unchanged tour gate passed. The unscoped portfolio runs the 25 live witnesses in separate processes, validates their outputs and keeps their evidence scope and residual holds. D11 verifies the nine- and ten-day boundary. D12 verifies the missing-contents hold before recording a separate explicit nonpledge. D25 retains the historical role and underwriting holds, tests both standalone date boundaries and verifies an actual March 2027 booking. The HTTP fixtures record fictional inquiry context and retain the original HMDA submission dates.
The clean synthetic HTTP preflight passed all 70 cases with 3,499 API calls.
