---
gist: "Read me when: you start, continue or review the plan that repairs the findings of system test cycle 1 (systest-fix-1)."
---

# Plan: systest-fix-1

This file is the high-level plan. The goal and the loop prompt are in `goal.md`. The detail of each step is in `steps/`. The findings are in `test-cases/results/2026-12-07-summary.md`.

## Approach

The system test in `test-cases/` takes synthetic loan files through the HTTP API. Its first cycle found ten defects. This plan gives each defect one step. Each step starts with a regression test that fails because of the defect, then repairs the code. The test stays.

The main decisions:

- **One finding, one step.** A step is small, and its record says which finding it closed. Two findings that change the same files are in one lane and run one after the other.
- **The specification decides, and it does not change here.** Where a fix needs a reading that the specification does not give, the step writes an issue file with the status `deferred` and builds the more restrictive reading. The owner decides the issue later and copies the specification to the gist.
- **The system test is the final judge.** The last agent step (`v01-system-retest`) removes the environment fix ENV-1 and the workarounds from `test-cases/`, runs all cases on a database loaded from the repository, and writes the cycle 2 record. It does not change an expected result.
- **The gates are the existing scripts.** No step adds a check script.

## Steps

| Step | Goal | Finding | Depends on | Done by |
| --- | --- | --- | --- | --- |
| `s01-flood-escrow` | Record the escrow result of AR-16, so that N-07 can go out and DL-29 can be met | SYS-D01 | none | agent |
| `s02-flood-coverage` | Make the flood insurance condition compare the policy amount with the required coverage | SYS-D02 | s01 | agent |
| `s03-notice-address-and-admin` | Give the reference data the institution address and the seed a second administrator | SYS-D03 | none | agent |
| `s04-purpose-analysis-stale` | Stop a purpose analysis from deciding AR-01 after the purpose allocations change | SYS-D04 | none | agent |
| `s05-denial-without-exception` | Let a denial for an unmet standard go through without an exception | SYS-D05 | none | agent |
| `s06-party-relationship-operation` | Add an operation that records a relationship between two parties | SYS-D06 | none | agent |
| `s07-notice-incompleteness` | Let N-02 (notice of incompleteness) be previewed and sent, and close the cure period | SYS-D07 | s01 | agent |
| `s08-notice-applicability` | Refuse to send a notice that does not apply, such as a Loan Estimate for an exempt loan | SYS-D08 | s07 | agent |
| `s09-birth-date-future` | Refuse a date of birth in the future | SYS-D09 | none | agent |
| `s10-docs-and-questions` | Correct the two documents and record the four questions for the owner | SYS-D10, O1 to O4 | s06 | agent |
| `v01-system-retest` | Remove ENV-1 and the workarounds, run the system test, write the cycle 2 record | all | s01 to s10 | agent, else operator |
| `v02-audit` | Operator: read the cycle 2 record and the issue files, approve | all | v01 | operator |

## Parallelism

- `s01`, `s03`, `s04`, `s05`, `s06` and `s09` touch different files and can start together. With 3 jobs the driver runs 3 at a time.
- `s02` follows `s01`: both change the flood acceptance test, and the coverage check reads the escrow work.
- `s07` follows `s01` (both change `src/los/notices/content.py`). `s08` follows `s07` (both change `src/los/operations/notices.py`).
- `s10` follows `s06` (both change `docs/api.md`).
- `v01` waits for every fix step. It is the only step that changes `test-cases/`.

## How to run the plan

1. The plan needs the product of plan `los-poc` on the branch that the driver starts from. Start from a clean `main` that has both.
2. Start the driver from the `ralph-looper` repository:
   `ralph-looper --repo <path to this repository> --plan systest-fix-1 --agent claude --jobs 3`
3. `loop.yaml` sets Sonnet at medium effort, 4 attempts for each step, USD 15 for each step and USD 150 for the plan.
4. Step `v01` starts a local API server on a free port. If the loop sandbox refuses a socket, the step records that under "Resume notes" and the operator runs `python3 test-cases/run.py` by hand.
5. The plan can stop at any time. Each step records its state in its own file.

## Risks

- **A fix changes the result of an older test.** Each gate runs `python3 scripts/dev.py check`. A step that must change an older test says why in its record, with the specification text.
- **The seed fixture.** The tests of code use a fixed copy of the seed in `tests/fixtures/seed/`. Step `s03` changes `data/seed/` only. The fixture stays as it is unless a test needs the second administrator.
- **The specification is silent** on the staleness of a purpose analysis (s04) and on the comparison of coverage at the condition (s02). Those steps write an issue file and build the restrictive reading.
