---
gist: "Read me when: you need to cut the Actions test wall time while keeping the full LOS merge and release checks."
---

# Shorten the Actions test workflow

Split the full pytest suite across a small set of hosted runners. Keep a single aggregate `test` result. Run no more workers in a runner than its CPU and fixture behavior can support. Measure the end-to-end change before adopting the split. Apply the measured application and fixture improvements from the [test-gate performance plan](../archive/test-gate-performance/plan.md) independently. Use the same post-fix tree for both sides of a CI comparison when those improvements land first.

## What the runs show

| Evidence | Duration | Meaning |
| --- | --- | --- |
| [PR #10 test run](https://github.com/dullroar/reg-driven-los-poc/actions/runs/48363955891) | 32m32s job, 31m59s lint and tests | The suite occupied 98% of the job. |
| [Push to main](https://github.com/dullroar/reg-driven-los-poc/actions/runs/48370717502) | 36m20s job, 36m04s lint and tests | The suite occupied 99% of the job. |
| [PR #11 test job](https://github.com/dullroar/reg-driven-los-poc/actions/runs/48982841474/job/150659492491) | 56m31s job, 56m13s lint and tests | The xdist run passed 4,947 tests and 23 subtests. Dependency installation took two seconds. |
| [PR #11 context](https://github.com/dullroar/reg-driven-los-poc/actions/runs/48982841504) | About 40 seconds including queue | This workflow already runs separately. |

The two completed historical runs used the older serial `dev.py check`. Use them to locate the bottleneck. Establish the effect of sharding against the same-code xdist baseline from the landed code. The hosted Linux runner provides four CPUs for a public repository. Measure queue time and the slowest shard as well as worker time. [GitHub-hosted runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)

The image workflow runs on a version tag or manual dispatch. No image runs appeared in the repository history available when checked. Its dependency layer is already separate from the application copy, and the workflow smoke-tests the built image before publishing it. Retain that release sequence. Current evidence puts checkout, dependency installation, cache tuning and image changes outside the performance work.

The `main` branch reported `protected: false` and no active branch rules on 2026-12-12. The project normally uses `scripts/prit-04-merge.sh`. It checks the PR SHA but can continue with no checks and accepts neutral/skipped results. Preserve `test` and `context` names and make the merge script require explicit success from both jobs on the current PR run. If the owner also wants GitHub to enforce them, the operator can apply that decision after the new check appears and passes. [GitHub required check behavior](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)

## Steps

| Step | Goal | Depends on |
| --- | --- | --- |
| [01-baseline](./steps/01-baseline.md) | Measure the job and build a suite inventory on the landed checkout. | None |
| [02-partition](./steps/02-partition.md) | Balance the full suite and verify exactly-once collection. | 01 |
| [03-workflow](./steps/03-workflow.md) | Run the partition in parallel and require complete evidence. | 02 |
| [04-merge-check](./steps/04-merge-check.md) | Make the normal PR merge path fail when expected evidence is absent. | 03 |
| [05-verify](./steps/05-verify.md) | Measure the gain and test workflow failures before adoption. | 04 |
