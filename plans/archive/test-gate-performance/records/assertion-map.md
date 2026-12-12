# Assertion map

Audited on 2026-12-12 at `0f76589cfe423400aef82373a219fa4e82b972ca`.
The baseline is `b88ad3bd5de612fee1425f4543cf4039b6d05543`.
No assertion retirement or replacement is accepted. The replacement and removal
sets are empty. Similar inputs do not prove that two layers fail together.
No test or marker is moved or renamed by this map.

## Candidate comparisons

Node IDs below are relative to the repository root. A blank marker means no
`spec` or `operation` marker on that test or its module. Each retained ID is
itself. These examples identify the contracts that prevent consolidation;
they are not a claim that all other tests were compared pairwise.

| Candidate IDs | Inputs and assertions | Layer, markers and reason to keep |
| --- | --- | --- |
| `tests/test_catalog.py::test_real_catalog_loads`; `tests/api/test_catalog.py::test_entities_list_parents_children_and_restricted` | Real reference catalog: restricted flags and parents; HTTP `u-officer`: serialized children, parents and restricted flags. | Loader versus HTTP operation. The latter has `operation(catalog.entities, catalog.entity, catalog.code_set)`. It detects routing and serialization faults. |
| `tests/test_catalog.py::test_real_form_groups`; `tests/api/test_catalog.py::test_entity_gives_the_form_group_of_each_attribute` | Real catalog groups on party, credit request and others; HTTP `u-officer` gets first, later and system groups including address. | Loader versus HTTP, same operation markers. The HTTP response and its extra entity are distinct. |
| `tests/test_catalog.py::test_real_catalog_codes`; `tests/api/test_catalog.py::test_code_set_lists_codes` | Loader checks Tri order, missing codes, HMDA mapping and AppStatus count; HTTP gets party kind and its code set. | Different data, assertions and layer. HTTP has the catalog operation markers. |
| `tests/test_catalog.py::test_unknown_names_raise_key_error`; `tests/api/test_catalog.py::test_entity_unknown_is_404`; `tests/api/test_catalog.py::test_code_set_unknown_is_404` | Small catalog raises `KeyError`; HTTP `u-officer` gets 404 and `not_found` for each resource. | Loader exception versus two HTTP error contracts. HTTP has catalog operation markers. Keep all. |
| `tests/test_catalog.py::test_unknown_type_fails`; `tests/tools/test_check_scripts.py::test_catalog_bad_row_fails[2-Float-unknown type]` | Synthetic `Str` raises `CatalogError`; separate checker reports `Float` in a complete synthetic tree. | Product loader versus direct control. Inputs and error channels differ. Keep control negative tests, including other parametrized bad rows. |
| `tests/test_catalog.py::test_code_with_unknown_code_set_fails`; `tests/tools/test_check_scripts.py::test_catalog_code_attribute_needs_a_code_set` | Loader raises for `Missing`; independent catalog checker reports `NoSuchSet` in a synthetic full tree. | Product loader versus static control, distinct error path. |
| `tests/db/test_schema.py::test_party_relationship_parents_point_to_party`; `tests/db/test_schema.py::test_key_table_has_a_foreign_key_for_each_parent`; `tests/test_catalog.py::test_real_catalog_loads` | Catalog parent names, parent-table mapping including invalid ID, and SQLite insert rejection for missing parent. | Catalog, schema mapping and database enforcement are distinct. Schema module carries `spec(F-2)`; catalog test has no spec marker. |
| `tests/api/test_openapi.py::test_each_operation_is_in_the_document`; `tests/api/test_openapi.py::test_each_operation_is_described_in_full[<operation>]`; `tests/operations/test_registry.py::test_discovery_runs_once_and_live_registration_remains`; `scripts/check_api_parity.py` | OpenAPI set equality and per-operation descriptions, roles, security and responses; live discovery and dynamic call; static decorator, route, call and operation-marker checks. | Documentation, runtime registration and static parity are different contracts. OpenAPI cases have no explicit spec or operation marker; registry test has none. Parity is an independent direct control. Each operation parameter must remain. |
| `tests/test_catalog.py::test_bad_group_row_fails[party,ghost,first\n-unknown attribute]`; `tests/test_catalog.py::test_bad_group_row_fails[party,name,soon\n-the group must be first, later or system]`; `tests/test_catalog.py::test_bad_group_row_fails[party,name,first\nparty,name,later\n-defined two times]` | Unknown attribute, invalid group and duplicate group rows; each matches its own diagnostic. | Same loader, three failure modes and inputs; no markers. Keep all three. |
| `tests/tools/test_check_scripts.py::test_parameter_value_forms[<type>-<value>-<valid>]` | Fourteen valid and invalid forms, including money precision, dates and unknown type. | Direct parameter control, distinct types and boundaries. No markers. Keep each parameter. |
| `tests/test_params.py::test_change_by_one_user_alone_is_refused`; `tests/test_params.py::test_approved_change_keeps_old_version_for_earlier_dates` | Same parameter; same-user approval fails versus second-user approval and date/version history. | Different roles and failure modes. Both carry `spec(IC-7)`. Keep both. |
| `tests/test_spec.py::test_registry_gets_each_id`; `tests/test_spec.py::test_second_mark_of_the_same_function_adds_nothing`; `tests/test_spec.py::test_implements_with_no_id_raises` | Synthetic IDs, repeated mark and absent ID. | Registration, idempotence and failure paths; no markers. Strict trace commands inspect real project coverage and do not replace these unit tests. |

The catalog module's marked nodes are: `test_application_has_the_two_assigned_users`
(`028`), `test_application_number_is_a_derived_attribute` (`001`),
`test_decision_and_pricing_record_the_report_that_they_used` (`173`, `174`),
`test_decision_has_a_basis_and_a_narrative` (`042`), and
`test_preprinted_waiver_is_a_catalog_code` (`DL-R3`). They have no operation
markers. The other catalog nodes have no spec or operation markers. The exact
IDs, including the three parameter IDs, are in `map-common.log` in the
external plan work directory.

## Catalog checks as the first stage

The orchestrator accepted the whole existing `tests/test_catalog.py` as the
first-stage candidate on 2026-12-12. It preserves every assertion and test ID.
It checks real reference data, synthetic loader errors and catalog markers.
Run it once before the rest on every invocation of `scripts/dev.py check`:

```sh
python3 scripts/dev.py test tests/test_catalog.py
python3 scripts/dev.py test --ignore=tests/test_catalog.py
```

These show the selection, not a replacement for the runner implementation.
The runner must preserve lint first, `LOS_TEST_PROCESSES=1` serial behavior,
and the existing `-n` setting for the remainder. It must stop on any nonzero
first-stage exit, including pytest's empty collection exit 5. Do not use a
prefix-based `-k` exclusion. The exact-file ignore includes new tests in all
other files. New tests in the catalog file join the first stage. `dev.py test`
with explicit targets remains unchanged. No cached pass may cross invocations,
checkouts or input changes.

This is an ordering proposal, not evidence that it speeds a successful gate.
The first process adds startup cost and does not remove duplicate assertions.
Step 05 must measure that cost and retain the split only if its stated timing
condition passes. The first stage must run on the same effective checkout and
inputs as the remainder. The plan's instruction to move equivalent assertions
has no applicable retirement here; do not infer permission to remove evidence.

The only accepted step 05 edits for this proposal are `scripts/dev.py`, a new
`tests/tools/test_dev.py` for runner tests, and this map. The catalog file is
selected unchanged. No workflow, direct control, targeted test or other source
file needs an edit. Tests for the runner must prove exact order, failure and
empty-group propagation, one invocation of each group, serial and parallel
arguments, targeted test forwarding, and inclusion of a new test outside the
catalog file. A catalog mutation such as changing a required real parent or
code in a disposable copy must make the first stage fail and prevent the
remainder from starting; restore the copy before the normal check. Never
mutate the original reference files in a shared checkout.

Direct dependents: the test workflow's `python3 scripts/dev.py check`; this
plan's step 05 and normal and serial step 06 checks; `ci-critical-path` step
05; `compliance-audit-transfer` step 22. All call the same full entry point.
The step 02 targeted gate calls `tests/test_catalog.py` directly and remains
self-contained. Other targeted `dev.py test` calls, direct `check_catalog.py`,
`check_parameters.py`, strict trace checks, API parity, and system journeys
remain independent and unchanged. They cannot assume a prior common pass.

## Collection and measurement

The following commands used `UV_OFFLINE=1`, the locked environment and the
same checkout. The exact logs are `map-nodeids.log`, `map-common.log` and
`map-remainder.log` in the external plan work directory. Compare node-ID
lines as multisets, not only counts.

```sh
python3 scripts/dev.py test -o 'addopts=--strict-markers --import-mode=importlib' --collect-only -q
python3 scripts/dev.py test -o 'addopts=--strict-markers --import-mode=importlib' --collect-only -q tests/test_catalog.py
python3 scripts/dev.py test -o 'addopts=--strict-markers --import-mode=importlib' --collect-only -q --ignore=tests/test_catalog.py
```

Full collection has 4,954 unique IDs. First stage has 26; remainder has
4,928. Their intersection, missing IDs, extra IDs and duplicate counts are
zero. The baseline `nodeids.log` has 4,947 unique IDs. No baseline ID is
missing; the seven additions are four `tests/api/test_spec_ops.py` trace-cache
tests, `tests/operations/test_registry.py::test_discovery_runs_once_and_live_registration_remains`,
and the two `tests/test_runtime.py::test_seeded_fixture_templates_and_copies_are_isolated`
parameters for API and web. These are expected changes after the baseline.
This proves collection at this revision, not execution or future collection.

For step 05, compare split and unsplit full checks on the same warm host, lock,
test code, and worker count. Measure pytest startup with an empty test directory
and its expected exit 5. Time the catalog stage. In a disposable checkout,
measure the catalog failure from process start to nonzero exit and confirm that
the remainder does not start. Compare the failure signal with the unsplit check.
The step 06 three-run median checks the full performance change against the
landed baseline.

## Driver and PR boundaries

The Bash Ralph driver's `run_gate` executes the saved step gate in the step
worktree. `verify_step` checks the unchanged step contract, runs the gate,
checks scope and secrets, commits, and then merges with `git merge --no-ff`
into the plan worktree. It does not rerun the gate after merge. The plan branch
may have advanced, so the merged tree can differ from the tested step tree.
A result from the step tree does not prove the effective merge candidate.
Run any required full verification on the actual resulting checkout.

The test workflow runs `dev.py check`, then separate direct controls and smoke
commands on its checkout. The context workflow runs its own controls. Pull
request checks and main push checks are separate invocations and may use
different revisions. `prit-04-merge.sh` compares the local and PR head SHAs,
reads checks for that head, and requests a SHA-pinned squash merge; it does not
run pytest. It permits a `none` check state, while branch protection may still
apply. A PR merge candidate can differ from the head if the base differs. Do
not reuse results across these boundaries or remove any control on that basis.

## Step 04 verification

On 2026-12-12 the exact step gate passed with exit 0:

```sh
test -s plans/test-gate-performance/records/assertion-map.md && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict
```

Coverage reported 218 of 218 done. Requirements reported 213 done and 27
deferred of 240. `python3 scripts/check_context.py` also passed. The step
front matter is unchanged; the driver records its own gate evidence there.

## Step 05 verification

On 2026-12-12 the catalog stage was kept. The exact step gate passed with
exit 0 on the candidate checkout. It ran lint, 26 catalog tests, 4,935
remaining tests and 23 subtests, then both strict trace checks. Coverage
reported 218 of 218 done; requirements reported 213 done and 27 deferred of
240. The catalog module and its assertions did not change.

Ordinary full collection had 4,961 unique node IDs. The catalog stage had 26
and the remainder had 4,935. Their intersection, missing IDs, extra IDs and
full-collection duplicate counts were zero. The remainder included all seven
new runner test cases. The runner tests also check lint first, exact stage
order and one invocation each, exit 1 and exit 5 from the first stage, serial
and parallel settings, and direct test argument forwarding.

With offline locked dependencies, ten workers, the warm host cache and the
same candidate tests, the first pair took 188.70 seconds unsplit and 253.48
seconds split. A reverse-order pair took 235.99 seconds split and 260.08
seconds unsplit. In that second pair, split used 793.11 seconds user CPU and
58.29 seconds system CPU; unsplit used 792.89 and 56.86 seconds respectively.
The direction changed between pairs. These results do not establish speed
equivalence or a repeatable slowdown in isolation. The final step measures
three full checks against the landed baseline. No worker distribution setting
changed. Empty pytest startup took 0.17 seconds and returned the expected exit
5; the real catalog stage took 0.46 seconds and passed.

A disposable checkout with a required catalog parent removed failed the split
check in 0.59 seconds with exit 1, before the remainder started. A comparable
unsplit check with `-n 10 -x` exited 2 after 30.71 seconds, with test failures
and errors. In a separate verbose unsplit run, the first visible failure was
at 25.22 seconds and the process exited 2. The catalog was restored and its
tests passed in the disposable checkout. The active checkout was not mutated.
An initial sandboxed unsplit run was interrupted after its workers waited
without progress; it is not a timing result. Raw logs and collection lists
are in the external plan work directory under `step05/`.
