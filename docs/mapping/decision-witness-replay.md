# Scoped decision witness replay

`scripts/verify_rdd_decisions.py` runs the listed decision witnesses in separate
processes, sequentially, with bounded per-witness time and a private process
group. It requires the exact clean LOS revision, clean reviewer revision and
matching installed lock before and after the run. Each underlying script retains
its own assertions, synthetic assumptions and scope. The runner checks its output
shape and emits a sanitized digest, a per-decision partial state and explicit
remaining hold; a timeout, error or malformed result is a failure, never a pass.

Set `RDD_REVIEW_ROOT` to the absolute path of the clean paired Compliance
checkout, `RDD_REVIEW_REVISION` to its exact 40-character commit and
`RDD_REVIEW_PYTHON` to its pinned Python interpreter. Then run:

```sh
python3 scripts/dev.py run -- python scripts/verify_rdd_decisions.py --los-revision <exact-los-commit>
```

The runner uses the primary 1.1 suite lock shared by both checkouts and local
private loopback for those witnesses that book a loan. It does not publish,
call providers, change the portfolio verifier, or produce an acceptance or
coverage claim. D19 includes standalone synthetic calendar cases; D23 checks
redacted context and exchange isolation, not raw monitoring answers. Other
scripts also include partial or standalone controls. The per-row hold is not an
exhaustive account of all open requirements; the ledger and original full
acceptance gates remain authoritative.

For a focused replay, repeat `--only D13`, `--only D14`, `--only D15` or
`--only D18`; the original witness set need not be rerun. These entries run
existing real API and evidence tests with pytest and fail if any test is skipped.
D13 and D15 are LOS-only synthetic evidence. D14 combines local open/locked
register correction with the paired reviewer's LAR privacy rejection. D18
combines the local two-consumer actual-receipt projection with the paired
reviewer's decision-stage unavailable result; it is not a native delivery
finding. The runner supplies the exact pinned reviewer to those two tests and
keeps all four results partial.

The D06 witness replays private booked age on its original origination date
and compares the native unavailable result under the same lock. The outgoing
request omits age and birth date. The signed normal-year income assessment
remains open. The separate
[`verify_rdd_d19_receipts.py`](../../scripts/verify_rdd_d19_receipts.py)
booked run checks actual receipt provenance alongside D19's calendar cases.

D01 exercises operational completion, written dispatch on the decision day
and a later recorded receipt for one recipient. The standalone reviewer holds
mutations of the request, decision, recipient and notice version. Legal
completeness, legal notice timing and other recipients remain open.

D16 transfers the recorded LOS dollar amounts to a separate synthetic LLIM
calculation with explicit completeness assumptions. D21 and D22 exercise
local retention reporting and request-scoped stock pricing. Their results
retain the outstanding paired evidence and institutional facts.

D04 books the recorded withdrawal case through paper fallback. The
paired native rule still needs evidence to order the same-day events.
D17 reuses the underwriter's recorded terms and verifies that a one-cent
change stops approval. The native fractional path remains unavailable.
D20 replays the verified pricing inputs and distinct receipt scopes in
both authorized views.
