# Merge check

The normal merge path is `scripts/prit-04-merge.sh`. It calls the CI verifier
before the merge request. The verifier requires the current PR head, base and
GitHub test merge commit. It selects the newest pull request run for each named
workflow and requires successful jobs from the current attempt. It checks each
job against its GitHub Actions check run and its suite. It reads the pinned
checkout log for each job and requires the current test merge commit inside the
successful checkout step. Missing or ambiguous evidence blocks the merge.
A partial rerun must be replaced by a full rerun.

The verifier also checks other current check runs and commit statuses. It
requires success from the two trusted workflows. It accepts completed neutral
or skipped results from other check producers, as the prior merge path did.
It rechecks the workflow runs and other checks, then reads the PR again before
the merge request. The merge request carries the expected head SHA.

This is a client-side check. The base or a workflow attempt can change after
the last read and before GitHub performs the merge. The merge API constrains the
head SHA. The verifier uses the exact SHA from the pinned checkout log. An
unavailable log blocks the merge. GitHub reported no main branch protection or
active rules on 2026-12-12. Server-side strict checks or a merge queue can
constrain the base after an operator decision.

On 2026-12-12 the step gate passed. It ran `bash -n` on both shell files, all
26 tests in `tests/tools/test_prit_ci.py` and the nonempty record check. The
tests used mocked GitHub responses. The context check and Ruff lint and format
checks also passed.
