---
id: 21-joined-proof
status: done
depends_on: [20a-issues]
touches:
  - test-cases/results/cycle-11-summary.md
  - test-cases/results/cycle-11-matrix.csv
lane: none
gate: python3 scripts/verify_rdd_join.py --live-local --check-record
requirements: [R3]
agent: operator
claimed_by: operator
claimed_at: "2026-12-16T14:42:49Z"
evidence: gate passed 2026-12-16 at tree 4235d6d4d3cc (operator step, driver-verified)
---

# Witness the paired demonstration at a frozen revision

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Operator only. Supply the clean matching Compliance checkout, isolated Python environment and browser prerequisites to the driver. Run python3 scripts/verify_rdd_join.py --live-local --record on the plan branch. Inspect both screens and the five-person tour. Review the per-domain matrix for mapped duties, limitations, positive, changed and missing variants, skipped comparisons and unexplained differences. Include exact revisions or immutable input tree hashes, bundle, counts, elapsed time and redacted evidence. Commit only the stable summary and CSV. Gate replays and compares semantic results, ignoring run timings. Reconcile all 386 baseline IDs, their children and later deltas. Record policy portions addressed, actual before/after counts and outstanding blockers, without double counting. Compare 18 canonical entries and the separate auditor across both products.

## Acceptance

Real HTTP and both real role projections reproduce identical decision digests and appropriate text. All 18 domains and the separate audit are represented, zero unexplained differences on comparable facts. Genuine conflicts and noncomparable evidence appear separately. No unexpected writes. Block on any missing external prerequisite. Verify outcomes for all 25 decision families in their applicable readers, with shared case IDs. Account for each remaining supported-scope gap and every named probe.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

### Paired check after the snapshot step · 2026-12-15

The unchanged live-local gate ran against LOS `df5199e6` and
Compliance `b6d89505` with matching lock bytes. It reproduced native
results for all 18 domains and a like-for-like comparison. The paired
strict check passed for the Compliance supported-reader scope. The
gate then reported `the full case run must exercise D01 through D25
in the native readers`. The current portfolio producer emits four
partial decision rows (D03, D04, D06, and D20). It does not consume the
separate bounded decision witnesses. Those witnesses retain their own
scope and evidence holds. A passing witness does not close an unproved
decision or a missing applicable-reader case.

The unchanged gate gave the same result on mapping checkpoint `2b150255`
with Compliance `b6d89505` in a detached clean checkout. The mapping
changes preserved the observed native results and comparison. The
all-family check remains open.

Keep this step pending. Resume after the dependencies pass. Add the
portfolio producer and focused tests to the step scope before changing
them. Bind each decision to same-pair evidence from its applicable
reader, retain any scope limits, and rerun the unchanged live-local
gate. No unscoped witness artifacts were recorded for this run.

The bounded [HTTP proof](21a-poc-proof.md) and
[Chromium proof](21b-poc-browser.md) replay on the pinned local
Compliance reviewer. The scoped driver requires `--scope poc` and
uses a staged consummation and executed terms. The original gate still
requires the five-person tour, the remaining comparable duties, and
the paired auditor comparison. The current record reports each held
slot. It records the actual HPML spread and beginning farmer
experience findings.

The [March booked witness](21c-march-booked.md) now takes the
fictional home purchase through normal booking and verifies five
signed-in roles in Chromium. Both native sides classify the
same projected spread, and the native auditor records the absence
of other agents. The full gate still owns the other domain
comparisons and proof for all 25 decision families.

The [local portfolio](../../../../test-cases/results/cycle-11-portfolio-summary.md)
checks 386 frozen issue identities and reproduces role commitments, the
native HPML result and the difference between intake receipt and the sixth
TRID item in a booked counteroffer. Its matrix shows the domains that ran and
the missing native evidence. Full joined acceptance requires the completed
Compliance offline gate and separately evidenced outcomes for all 25 decision
families. The LOS strict migration check belongs to [final LOS acceptance](24-accept.md).

In an earlier replay, the scoped portfolio returned 13 native domain
results. The unscoped gate ran the portfolio and stopped on missing native
outcomes for HMDA, HVCRE, TERR, VMI and YBS. An earlier staged witness
records a separate positive YBS result. The complete operating portfolio
still needs a YBS case supported by normal recorded workflow evidence.

### Further joined evidence

The 1.1 replay returned native results for all 18 domains and checked
386 issue identities. Its dispositions include explicit missing evidence.
The counteroffer and withdrawal replays add actual decision and delivery
events. The source-backed supplementary probes cover [D03 combined
notices](../../../../scripts/verify_rdd_d03.py), [D07 direct owners](../../../../scripts/verify_rdd_d07.py),
[D08 valuation revisions](../../../../scripts/verify_rdd_d08.py),
[D09 escrow evidence and stale terms](../../../../scripts/verify_rdd_escrow_account.py),
[D11 flood notice](../../../../scripts/verify_rdd_flood.py),
[D12 pledged contents](../../../../scripts/verify_rdd_flood_contents.py),
[D18 scoped score-notice receipts](../../../../docs/mapping/d18-score-notice.md),
[D19 disclosure clocks](../../../../scripts/verify_rdd_d19.py),
[D23 monitoring isolation](../../../../scripts/verify_rdd_d23.py), and
[D25 dated HVCRE cases](../../../../scripts/verify_rdd_hvcre_dates.py).
The probes name the reader results and outstanding decisions for each case.

A separately frozen 1.2 replay uses the same portfolio and the exact
Foundation 1.2 lock. The booked home carries its recorded application
receipt to the VMI coverage reader. The synthetic March application
reports collection coverage with restricted collection evidence.
The default bundle remains 1.1 for the protected fixture check.
The 1.2 path is exercised through the independent installed bundle.
See the [dated assumptions](../../../../docs/rdd-demo-assumptions.md).

The unscoped operator gate still requires strict Compliance
reconciliation and all 25 decision families to pass in their
applicable readers.

The paired portfolio and the five-role March browser witness reran at
LOS `f6c1b2a3f76ec2c8f12ed6adbd075dea6d513640` with clean Compliance
`382b2019776bbfa24fc20d657ef122c9c7318613`. The unscoped command
reached the Compliance strict gate and stopped at the VMI domain
dispatch comparison
`27a82ad3e5934823d5acb0717420f89f6c82a89d755440e99c2fb456a9021df0`
in `compliance_common/review.py` at that pinned revision.

### Additional scoped replays

The [territory replay](../../../../scripts/verify_rdd_territory_peer.py)
records a compliance-reviewed peer search and a prior written notice to
the matched peer. It reaches the native partial-territory notice result
in the fictional charter scenario. Concurrence remains unknown.

The [HPML resale replay](../../../../scripts/verify_rdd_d10.py) separates
the normal booked home from the historical source-date price witness.
The percentage boundary and one cent above it were checked in the
native reader. The test retains the absence of the two appraisals above
that boundary as unknown.

The [flood notice replay](../../../../scripts/verify_rdd_flood.py) carries a
matched actual borrower receipt on both the nine-day and ten-day
cases. The native rule still needs notice content and servicer evidence.
The [MLA replay](../../../../scripts/verify_rdd_mla_people.py) carries only
the scoped borrower references for complete fictional checks. The
underlying status and method stay local, and the residential mortgage
exception has its own proof.

The [D15 worksheet screen](../../../../docs/mapping/d15-recorded-scope.md)
adds the dated aggregate-credit measure and independent review on the
LOS. The legacy native exchange has no matching evidence field.

The optional Foundation 1.3 [normal booking](../../../../scripts/verify_rdd_hpml13.py)
and [price boundary](../../../../scripts/verify_rdd_hpml13_boundary.py) ran
against clean Compliance `ca35a1c98f6e820ff413239852293fad8c7760f6`
from LOS `d910caa4443384c731628a3e3cb70e76d93b93e6`.
The real booking carried its verified county limit through both roles.
The higher-balance source evidence reached pricing in both cases, and
their G-03 blockers remained visible. The scaffold produced the two
native pricing outcomes with the recorded assumptions.

The primary 1.1 portfolio at LOS `57f49e60` and clean Compliance
`2ef4e9fb141e3de42e675bd0561fcc7d4e85adb1` returned native results for
all 18 domains and accounted for 386 issue identities. Both roles agreed
on their decision commitments. The booked counteroffer showed two
different-scope comparisons, for TRID and ECOA.

The [scoped decision runner](../../../../docs/mapping/decision-witness-replay.md)
ran 16 partial witnesses at LOS
`b7ef63076d1346940a17d033db20511a6e245ed5` against that clean reviewer.
All 16 passed their own assertions. This includes the separate reporting,
correction, delegated worksheet and per-recipient score-notice cases.
The added [booked receipt witness](../../../../scripts/verify_rdd_d19_receipts.py)
ran from that LOS revision against clean Compliance
`1c7080fb8fb1b2e1451a05630a3516cf25fbeec3`. The two actual receipt sources
are distinct and the native Closing Disclosure timing rule is satisfied
for the synthetic loan. Later disclosure lineage remains open.

LOS `8a8ea2ff` and clean Compliance
`1e069a49c605dcb7adf181a5a6ea279253fe7878` repeated the scoped
portfolio on the primary 1.1 release. With the request-local verified
catalog, the replay completed under the original reviewer timeout while
the LOS regression suite was running with four workers. The 18 native
domains, 386 issue identities, separate auditor and both role views
reproduced the scoped dispositions. The portfolio artifacts carry the
exact reviewer revision and LOS input hash.

The 25-family partial inventory returned 23 successful witnesses at
LOS `8a8ea2ff8ac1cc1c7038f6eb2fef62cd4c6a1571` with the same reviewer.
D04 and D20 required the existing scoped fixture reference key. The
two repaired entries passed independently at
`59952fffca84cced75bf29fa4e5d60f3f98a2755`. Each witness retains its
hold and evidence scope. The original all-family joined gate still
requires full applicable-reader proof at a single eligible pair.

The separate [March browser replay](../../../../test-cases/results/cycle-11-march-booked.md)
passed at LOS `6efd093e` against clean Compliance
`67f9445379e149df482c535f30322a984f100695`. The workflow passed 141
HTTP assertions before both authorized browser views reproduced
the same commitments. The underwriter, approver and closer saw
HTTP 403 on the review. The default APOR hold, the isolated
synthetic case and the auditor's missing-agent result were visible.

### Resolution directives · 2026-12-16

Apply Section 7.2 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- The paired Compliance plan (`compliance_poc` `plan/rdd-review`) is complete (all 46 steps `done`) at clean revision `d2acf62e278770b4838cbf4b6a55901f3522ad56` with identical `suite.lock.json` SHA-256 `9cb23b7a47e86d4ea260634ff69b21ecdff5207c5ab7271e383309c3b189f020`.
- `20-tour` wires the real same-pair D01–D25 witness suite into `scripts/verify_rdd_portfolio.py` and `20a-issues` reconciles all 63 LOS seeds.
- The five-person booked Chromium tour is already proved by [21c-march-booked](21c-march-booked.md) (`scripts/verify_rdd_march.py`); replay it if needed at the final revision without building a duplicate harness.
- After `20a-issues` is `done`, supply `RDD_REVIEW_ROOT` (clean paired `compliance_poc` checkout), `RDD_REVIEW_REVISION=d2acf62e278770b4838cbf4b6a55901f3522ad56`, and `RDD_REVIEW_PYTHON` (its pinned Python interpreter), run `python3 scripts/verify_rdd_join.py --live-local --record`, commit `test-cases/results/cycle-11-summary.md` and `test-cases/results/cycle-11-matrix.csv`, verify the unchanged gate `python3 scripts/verify_rdd_join.py --live-local --check-record`, and mark `21-joined-proof` `done`.

## Closure evidence

The unscoped record passed on clean LOS revision `df4f7260d2013d160bc4d78322778108a9b2d94f` and clean Compliance revision `d2acf62e278770b4838cbf4b6a55901f3522ad56`. The shared Foundation lock has SHA-256 `9cb23b7a47e86d4ea260634ff69b21ecdff5207c5ab7271e383309c3b189f020`.

The record contains 18 native domains, a like-for-like comparison, strict Compliance coverage, 386 issue identities and 25 verified witnesses with all residual holds. An earlier preflight reported one D09 child failure without a retained diagnostic. A direct replay passed both escrow scenarios. The integrated record passed the same full acceptance checks.
