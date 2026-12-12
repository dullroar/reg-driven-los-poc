# Test partition

Measured on 2026-12-12. The checkout was `60b0f22` with the step 02 files
uncommitted. The ordinary collection used `python3 scripts/dev.py test` with
`--collect-only -q` and the project marker and import options. It found 4,966
unique node IDs in 436 modules. This includes five new partition tests. The
landed baseline had 4,961 IDs in 435 modules. The manifest inventories for
both layouts matched the ordinary collection exactly, including parameters.

| Layout | Catalog | Shard node counts | Shard weight sums, seconds |
| --- | ---: | --- | --- |
| Two shards | 26 | 2,318; 2,622 | 499.61; 499.73 |
| Four shards | 26 | 951; 1,640; 1,156; 1,193 | 249.81; 249.84; 249.85; 249.84 |

The table in the script retains the 107 measured modules with sums of at least
one second. They account for 92.3% of the measured module sums. Other modules,
including new modules, receive 0.26 seconds, the median across all 435 baseline
modules. The source and limits of these local four-worker sums are in the
[baseline](./baseline.md). The partition sorts by decreasing weight, then by
module path. It puts each module in the least-weight group, with the lowest
index as the tie-break. Collection alone decides membership. These sums are
estimates, not shard wall times. The likely stragglers are the web text
compliance, reports administration, decision and applications modules. The
four-shard layout places one of these in each shard. The two-shard layout puts
compliance and applications together, and reports administration and decision
together. Hosted timings must test these estimates.

`prepare` writes a manifest with the full collected inventory, group membership,
checkout SHA and run identity. `run` executes the catalog first and requires its
successful artifact for each shard. It passes module paths as separate pytest
arguments. A pytest plugin records every setup report on the controller, plus
skip and xfail reasons and phases. A failed pytest command, empty report,
duplicate setup or mismatch to the assigned IDs cannot produce a successful
artifact. `verify` checks the manifest's disjoint union and every expected
artifact against the supplied identity and current checkout. It rejects missing
and extra shard artifacts. A new run or attempt needs a separate artifact
directory. The workflow must pass the same SHA, run ID and attempt to every
command and transfer the manifest and catalog evidence to the shard jobs.

The catalog command passed all 26 tests and wrote its execution artifact. The
focused tests exercised real collection and serial and two-worker execution of
parameterized, skipped and xfailed tests, including a module fixture. Both
execution modes reported the same reasons and phases. They also exercised
failed pytest, a missing module, changes to inventory, deterministic fallback,
invalid identities, missing and extra artifacts and duplicate or unexpected
execution reports. These small runs do not establish hosted timings or compare
the outcomes of the full suite. Step 05 must make that comparison.
