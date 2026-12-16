---
id: 24-accept
status: done
depends_on: [23-readers]
touches:
  - test-cases/results/cycle-11-summary.md
lane: none
gate: python3 scripts/import_rdd.py --check && python3 scripts/project_rdd.py --check && python3 scripts/check_rdd_coverage.py --strict && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_catalog.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_issues.py && python3 scripts/check_docs.py reader && python3 scripts/check_exec_brief.py && python3 scripts/spec_sync.py check && python3 scripts/build_indexes.py --check && python3 scripts/check_context.py && python3 scripts/check_rdd_issues.py
requirements: [R4]
agent: script
run: python3 scripts/dev.py check && python3 test-cases/run.py
claimed_by: script cli-default
claimed_at: "2026-12-16T15:07:31Z"
evidence: gate passed 2026-12-16 at tree 75cf248952f1 (driver-verified)
---

# Run the LOS suite against the joined baseline

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Driver script uses a disposable synthetic database for the existing full tests and HTTP workflow. Recheck the merged tree. A sync failure belongs to the operator. No worker can push the public gist or change the sync record.

## Acceptance

All earlier tests, guides, generated files and controls remain current. Compare failures with the joined evidence and fix in the owning step. Never reuse a historical run.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

### Reader gate preflight · 2026-12-15

The exact step gate ran on `df5199e6` and stopped at
`python3 scripts/check_docs.py reader`. Four lines in the committed
traceability matrix differ from `python3 scripts/trace.py matrix`.
The import, projection, strict coverage, parameter and rule-reader
checks passed before that stop. The traceability update belongs to
[23-readers](23-readers.md). Rerun the entire unchanged gate after that
step and the joined proof are complete.

The imported controls and snapshot work remain verified. The full
18-command check passed on partial mapping checkpoint `2b150255` in
501 seconds. It ran 26 catalog tests and 6,227 remaining tests with
20 skips and 23 subtests. The comparison retained all 6,196 snapshot
baseline test IDs and added 77. The five mapping gates passed those
77 tests together. Their acceptance remains open where the required
native evidence is missing. The full joined gate still fails as
recorded in [21-joined-proof](21-joined-proof.md).

Preflight regression on `0c73bde164f2b772a20f416fdacc6956e6eae0a3`
with Foundation 1.1 passed lint and the catalog gate. The full pytest
run returned 5,374 passes, 55 failures and one setup error. All 56
failing or erroring test IDs reproduced with the same result category
on the pre-repin plan revision `81806dbd00dbd2af1ad9e1485fe3b5d8ad0f98bf`.
The affected suites include HPML pricing, closing, seed scenarios,
container packaging, issue crosswalk and web copy.

The existing HTTP harness ran separately with fresh synthetic databases.
Both revisions passed 66 of 70 cases with 3,479 calls. Both failed the
same checks in `HP-05`, `DC-D04`, `DC-F02` and `CB-03`. The original
gate still requires an eligible post-join checkout and a clean full run.

The scoped HTTP and Chromium PoC checks replayed on the inputs at
`a570e189de683b94920f080823c9e3482922b9d3`. Lint passed. The full
pytest run gave 5,391 passes, 55 failures, one skip, one setup error
and 23 passed subtests. The exact 55 failure IDs and setup error ID
matched the preflight. The fresh local HTTP harness passed 66 of 70
cases with 3,480 calls. Each case had the same result and check
counts as before, including `HP-05`, `DC-D04`, `DC-F02` and `CB-03`.

The independent import, projection, parameter, catalog, rule-read,
trace, API parity, generated API and dictionary, issue, reader and
context checks passed. The local spec-sync record agrees with the
tracked specification. Strict coverage reports 418 held setting
rows and six held reader groups. The executive brief checker is a
deliverable of [22-story](22-story.md). Keep full acceptance pending.

The synthetic March plan revision
`7a787d352294323e4a5af5786d370ed767d8b02a` passed lint and
`scripts/dev.py check`, with 5,448 pytest passes, one skip,
23 passed subtests and a separate 26-pass catalog check. The
fresh local HTTP harness passed all 70 cases in 3,493 API calls.
The [March booked proof](21c-march-booked.md) and the original
scoped proofs replayed on the common Foundation release. Strict
reader coverage still reports 418 setting rows and six reader
groups on hold. The original full acceptance remains pending.

The later frozen LOS revision `0007b901af970963de5e71e24e030fa7b1a57d39`
passed lint, 26 catalog checks, 5,533 pytest tests and 23 subtests.
One existing review test skipped. The normal HTTP run at the preceding
runtime checkpoint passed all 70 system scenarios with 3,493 API calls.
Focused checks on the later farm and MLA integration passed 140 tests.
The local strict coverage check reports 412 held setting rows and six
reader groups. The full acceptance status remains pending.

The frozen Foundation 1.1 checkpoint
`9e9010786f78967d4e8d81c1ff535a77a5a05d96` passed `scripts/dev.py check`.
Lint and the 26 catalog checks passed. Pytest recorded 5,603 passes,
five skips and 23 passed subtests. A later runtime revision added
stock-adjusted EIR, dated HVCRE, individual notice-receipt and escrow
evidence. The exact current joined replay is recorded in
[21-joined-proof](21-joined-proof.md).

The revision `f6c1b2a3f76ec2c8f12ed6adbd075dea6d513640` passed all
70 HTTP scenarios on a fresh synthetic database, with 3,492 API calls.
The isolated AT-08/09 run later exposed an initialization dependency.
Its first direct reference load left the APOR table empty until the
calculator module had been imported. The built-in loader now registers
when reference loading is imported. All four isolated AT-08/09 tests
pass with the configured fixture APOR and their original assertions.

The frozen revision `f1641c063f0e4c074662bf85ff468e19cc76fb3d` passed
`scripts/dev.py check` with 5,615 pytest passes, six skips, 23 passed
subtests and 26 catalog passes. The later D15 worksheet and optional
county-limit exchange have separate focused evidence.

The subsequent `34a5225457c864452a0dc866c5caa7d2597cb5fb` runtime passed
all 70 HTTP workflow scenarios on a fresh database, with 3,496 calls.
The projected calendar checkpoint added exact legal-date verification for
all three released years. Its focused projection, native calendar and
TRID mapping suite passed 32 tests. The local inventory reports 370
unconverted setting evidence rows and six held reader groups. This
checkpoint leaves the strict and joined acceptance gates pending.

The full check at `f97f78a594dd605aae08e51f6d11ece756d45f91`
exposed two missing entries in the operation role matrix. The run
recorded 5,638 passes, one failure, 19 skips and 23 passed subtests
before the idle worker was interrupted. The D15 worksheet and review
writes now list underwriter and compliance in the existing role-matrix
extension. The status read also lists examiner. The protected
equality assertions and existing roles are preserved.

The full check at `8a8ea2ff8ac1cc1c7038f6eb2fef62cd4c6a1571`
passed 26 catalog checks, 5,645 pytest tests and 23 subtests, with
19 reported skips. The test runner used four workers. It measured the
booked-role web case at 282.44 seconds in that run. The focused
follow-up checks each distinct navigation URL once per reader role
and maintains the page reads and access assertions. A separate run
of that node completed in 38.09 seconds. The conditions differ, so
these timings do not measure the change in full-suite runtime.

The following reader and workflow changes used focused tests for the
affected projection, dated policy selection, API roles and receipt
mapping. Shared review changes used matched-pair replay. The canonical
full checks remain the acceptance gate for a frozen eligible revision.

### Pause checkpoint · 2026-12-14

The clean runtime at `cb49dbfab0f5775c1e1dee0e42da462141be066c`
binds the P-5 thresholds, the internal deadline warning lead, annual
FIG overview metadata for 2026 and 2027, and the locked originator
proposal policy. The focused combined slice passed 25 tests. The
unchanged strict command reports 350 held setting evidence rows and
six held local reader groups. The groups are exact whole-file receipts
and need proof beyond any one of these setting bindings. The clean
offline Compliance handoff at [21-joined-proof](21-joined-proof.md)
remains pending strict reconciliation.

### After the performance work · 2026-12-14

Runtime revision `11707df0277be75b4d25d915a633c79abc8c9cb2` keeps the
Foundation 1.1 bundle pinned to `af2ac41293de11b5ca9efdbb37f753f1e1826935`.
The driver verified three Sonnet steps on the plan branch.

- [08c](08c-d16-warning.md) projects the released P-9 warning into the
  existing AR-15 parameter path. Its gate passed 82 tests.
- [08d](08d-d16-warning-proof.md) corrects the lower-bound test setup.
  The test requires the missing borrower fact and the lower-bound marker.
  It checks that the warning changes and the legal limit and outcome stay
  the same. Its gate passed 82 tests.
- [10b](10b-scorecard-projection.md) projects four P-15 settings. A
  disposable change to each row changes the expected recommendation.
  The existing HTTP scorecard and decision checks ran. Its gate passed
  101 tests.

The catalog and review regression on that runtime passed 227 tests,
including the local role and scope test against clean reviewer revision
`75f0ce3cc731b75a2ad58362a5bdfd22cc2bdbba`, bound to the same lock.
Fourteen tests skipped. They require the optional 1.2 or 1.3 review
contract. Lint, release import, projection, parameter, rule-read and
catalog checks passed.

`python3 scripts/check_rdd_coverage.py --strict` exits 1 with 344 held
setting evidence rows and six held local reader groups. The start point
had 350 held setting rows. The picker has no ready step. The five
blocked policy steps retain their gates and protected expectations.

The known D16 base covers March 2027 only. Resume [08a](08a-farm-policy.md)
with applicable lending-limit authority and the required charter and
finance evidence. [08b](08b-collateral-policy.md),
[09a](09a-mortgage-policy.md), [09b](09b-notice-policy.md) and
[09c](09c-product-policy.md) record their source and native evidence gaps.
The full join also needs the completed Compliance reconciliation on the
same release. Keep the full acceptance step pending.

### Resolution directives · 2026-12-16

After `23-readers` resolves the 4 stale traceability rows and 5 walkthrough excerpts, run the unchanged `run` command (`python3 scripts/dev.py check && python3 test-cases/run.py`) and the unchanged 18-command `gate` on the clean merged revision without overwriting `test-cases/results/cycle-11-summary.md`, then mark `24-accept` `done`.
