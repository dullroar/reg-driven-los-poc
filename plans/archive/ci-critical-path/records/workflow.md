# Test workflow

The candidate keeps the pull request, main push and manual dispatch events.
It keeps the read-only contents permission and the independent context and
image workflows. The existing direct controls and smoke commands run in order
in `controls`, after lint and locked dependency setup.

`prepare` collects the actual checkout inventory and runs the catalog serially.
It uploads the manifest and successful catalog result. Each isolated shard
runner downloads both, runs its assigned modules with four workers and uploads
its own result. The default has four shards. Change only `groups=4` to
`groups=2` in the layout step for the two-shard experiment. That setting
produces both the manifest group count and the matrix. The workflow never runs
both layouts by default. Each runner prints its available CPUs and image, and
prints the configured worker count. The hosted comparison must confirm actual
workers and performance.

The aggregate job retains the check name `test`. It starts after `prepare`,
`controls` and every shard reach a terminal state, even if a job fails or is
cancelled. Its first step requires explicit success from each dependency. Only
then does it download the inventory and shard artifacts and verify the exact
node inventory. All partition commands use the same GitHub checkout SHA, run
ID and attempt. Artifact names include run ID and attempt, and all runtime
files use the runner temporary directory. Each shard upload names its expected
file and fails if it is absent. Verification rejects missing and unexpected
shard files. No verdict is cached.

Rerun all jobs for a new attempt. A partial rerun cannot reuse proof from an
older attempt: the new artifact names and identity checks require fresh
inventory, catalog and shard evidence. The merge check must also require the
current aggregate and context results; this step does not change that script.

`check_ci.py` uses only the Python standard library. It accepts the reviewed
ordered workflow structure, with either supported group setting. Its strict
contract rejects added or moved commands, altered conditions, missing jobs,
changed permissions and artifacts, and other workflow edits. Intentional
workflow changes need a contract update and tests. The mutation tests exercise
these fail-closed cases. This is a static check of the workflow definition, not
a hosted Actions run. Step 05 must test the hosted graph, failure cases and
both layouts before adoption.
