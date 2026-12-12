# CI critical path verification

## Decision

Retain the landed full workflow. The four-shard median saved 162 seconds
and 31.7 percent. The plan requires at least 300 seconds and 50 percent.
The two-shard pilot also fell short in its comparison. The retained merge
guard requires the current `test` and `context` results.

## Comparison checkout

The authorized [scratch PR #14](https://github.com/dullroar/reg-driven-los-poc/pull/14)
compared the original and candidate workflows on one PR revision. That head was
`c537b29cdd88ccbac5fc318beb07fb48155ea781` and its base is
`33270603d53437356957e8a3c1bfac09a6f505e3`. The initial PR merge checkout is
`65a175ed04593e7863274ddc479ee8424841786b`. The GitHub commit API reports tree
`e1cfc400866b94307166f66dc765d674be4db9f6` for that merge commit. It is the
same tree as the scratch head, with the named base and head as parents. Against
plan candidate `d3df909acf326ac8c6381558969b052b47db6337`, the scratch tree
adds only seven comparison workflows. The lock SHA-256 is
`61f4764a81e1cccd453645d43376361a54236fa535e98ae56bf7c7d40dd3623e`.
Three baseline workflows and three four-shard workflows ran as independent
pairs on the same trigger. A two-shard pilot and two single-runner worker
calibration jobs ran on the same revision. The comparison includes concurrent
runner queue effects. Raw workflow metadata, logs and artifacts are retained
outside Git in the plan work directory.

## Fixture and unchanged inputs

On 2026-12-12, the representative API and web fixture sample
`tests/api/test_spec_ops.py tests/web/test_shell.py tests/test_runtime.py::test_seeded_fixture_templates_and_copies_are_isolated`
passed 21 tests serially in 6.88 seconds and with four xdist workers in
5.79 seconds. Both ran outside the sandbox. The logs are
`fixtures-serial.log` and `fixtures-four-workers.log` in the external
verification directory. The focused partition tests separately compared skip
and xfail reasons and phases in serial and parallel synthetic cases.

`git diff --exit-code 3327060 -- uv.lock scripts/dev.py .github/workflows/context.yml .github/workflows/image.yml`
passed on the experimental candidate. The experimental workflow and tests
remain available at `d3df909`. The partition and workflow step gates can be
reproduced at `d162f1c` and `728316c`, respectively.

The candidate local full gate ran outside the sandbox with four workers:
`UV_CACHE_DIR=/tmp/los-ci-uv-cache UV_NO_SYNC=1 LOS_TEST_PROCESSES=4 python3 scripts/dev.py check`.
It passed 26 catalog tests, 4,982 remaining tests and 23 subtests in 7:37.07
wall time. The external evidence is `local-check.log` and `local-check.time`.

## Hosted performance results

All three four-shard aggregates and the two-shard pilot passed. Each verified
5,008 node IDs, including 26 catalog nodes. The execution artifacts reported
zero skip or xfail outcomes. Each run reported 23 passed subtests. The three
monolithic baselines passed the same 5,008 tests and 23 subtests, with no
reported skips or xfails. The focused synthetic comparison covers skip and
xfail reasons and phases; these full runs had no such outcomes to compare.

Times below are seconds from workflow creation to successful aggregate job
completion, at GitHub timestamp precision. Runner minutes sum job elapsed
seconds divided by 60. Queue ranges measure scheduler wait from job creation
to start. Dependency wait appears in workflow elapsed time. All
workflows started on the same PR event, with concurrent jobs.

| Pair | Baseline run | Baseline time / queue / runner min | Four-shard run | Aggregate time / job queue range / slowest shard / runner min |
| --- | --- | --- | --- | --- |
| 1 | [baseline 1](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032485445) | 476 / 2 / 7.90 | [test](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032485386) | 304 / 2–3 / 259 / 13.87 |
| 2 | [baseline 2](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032485366) | 511 / 3 / 8.47 | [sharded 2](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032485392) | 349 / 2–3 / 302 / 14.32 |
| 3 | [baseline 3](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032485440) | 782 / 2 / 13.00 | [sharded 3](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032485372) | 369 / 2 / 332 / 15.57 |

The median fell from 511 to 349 seconds. Baseline 3 took 782 seconds, and the
four-shard runs ranged from 304 to 369 seconds.

The [two-shard pilot](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032485463)
completed in 338 seconds, with 2–3 seconds job queue, a 292-second slowest
shard and 10.13 runner minutes. It was 138 seconds faster than the first
baseline. The pilot supplies one exploratory pair.

All compared jobs used `ubuntu-latest` on the Ubuntu 26.04 image version
`20261129.15.1`. Four-shard runners reported four available CPUs and requested
four workers. The separate [calibration](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032485318)
confirmed creation of 2/2 and 4/4 xdist workers on four-CPU runners. Jobs took
647 and 476 seconds respectively. The remaining pytest tests took 627.66 and
451.90 seconds. Both passed 26 catalog and 4,982 remaining tests. The
calibration logs contain module durations. The original baseline used `auto`
and logged the test results at quiet verbosity.

The [manual dispatch](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49033016108)
ran on scratch head `c537b29cdd88ccbac5fc318beb07fb48155ea781`. Prepare,
controls, all four shards and aggregate passed. Verification reported 5,008
nodes and the shard logs reported 23 passed subtests. This dispatch verifies
the manual event wiring.

## Experimental merge proof

After all comparison jobs and the manual dispatch succeeded, the read-only
`require_pr_ci` helper returned success for PR 14 and head
`c537b29cdd88ccbac5fc318beb07fb48155ea781`. The experimental proof is in
`experimental-merge-proof.json` in the external verification directory.

## Fault probes

The [fault draft](https://github.com/dullroar/reg-driven-los-poc/pull/15)
introduced one fault on each revision. The aggregate job kept the same
definition as the successful experiment. The read-only merge guard ran on
each exact head while it was current. All four checks exited 1
with `workflow is not successful`.

| Fault | Exact head | Hosted result | Context |
| --- | --- | --- | --- |
| Cancelled shard | `837fe25a488ecfa17f9d032690055f9ff9c25331` | Shard 0 was cancelled before pytest and upload. The other shards and controls passed. The [aggregate](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032591447/job/150821928472) failed on the cancelled dependency. | [Passed](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49032591346) |
| Missing artifact | `2626e7c485ecb6f7eaafc9aa5ec6943a824e7e58` | All four shards passed. Shard 0 ran 1,030 nodes and omitted its upload. The [aggregate](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49033371857/job/150823612398) passed the dependency check and failed inventory verification. | [Passed](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49033371865) |
| Failed shard | `d05a0b07c36b19b03d9cfb12dd404fba3883f830` | Shard 0 passed pytest and uploaded its artifact, then its job failed. The other jobs passed and all artifacts were present. The [aggregate](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49033887020/job/150826069891) failed on the unsuccessful shard dependency. | [Passed](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49033887011) |
| Failed control | `e875530a722806a89a87882349ccb28c1cd94e97` | The original commands passed and the injected check failed the controls job. The catalog and all four shards passed and all artifacts were present. The [aggregate](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49034642270/job/150827742128) failed on the controls dependency. | [Passed](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49034642180) |

Raw job results, logs and merge guard responses are in `verification/faults`
in the external plan work directory.

## Retained monolithic candidate

The retained candidate is `1adff05d97929bd3f64e5626bcb724bf10ccad4a`. The
scratch PR advanced to head `f23ed586f678c9f998a75cf2ee6cc75a593d7f29`.
`git diff --exit-code 1adff05 -- .` passed in that checkout. Its PR base is
`33270603d53437356957e8a3c1bfac09a6f505e3` and its synthetic merge checkout is
`1cef3181cfca6ef4d231b9c8888a6563b2af0820`. The fresh
[context run](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49033966489)
passed. The fresh [test run](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49033966423)
passed in 535 seconds from trigger, including 2 seconds before job start. It
passed 26 catalog tests, 4,961 remaining tests and 23 subtests. The remaining
pytest tests took 514.47 seconds. Both job logs identify the synthetic merge checkout.
The context run completed in 29 seconds from trigger.

The read-only `require_pr_ci` helper passed for PR 14 and head
`f23ed586f678c9f998a75cf2ee6cc75a593d7f29`. A second call with the first
proof also passed, proving that the reviewed candidate and current checks stayed
stable across the two reads. The external evidence is
`retained-merge-proof.json` and `retained-merge-recheck.json`.

The retained candidate's complete step gate passed outside the sandbox with
four workers. It ran `python3 scripts/check_ci.py`, `python3 scripts/dev.py check`,
`python3 scripts/check_context.py` and the nonempty-record check. The full
check passed 26 catalog tests, 4,961 remaining tests and 23 subtests in
5:51.28 wall time. The raw check output and timing are `retained-check.log`
and `retained-check.time` in the external directory. The final `test`,
`context` and image workflows, `scripts/dev.py`, `uv.lock`, `check_ci.py` and
`test_check_docs.py` are byte-identical to `3327060`.

The retained workflow still declares `pull_request`, pushes to `main` and
`workflow_dispatch`. The [landed main run](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49029271614)
proves the identical default-branch push path. The image workflow file still
builds and smoke-tests the image before publishing it. GitHub reported
`protected=false` and an empty rules list for `main` after the tests. The
merge guard checks the base and candidate before the merge call. GitHub's
merge API pins the head SHA. A base update can race the final API call.
