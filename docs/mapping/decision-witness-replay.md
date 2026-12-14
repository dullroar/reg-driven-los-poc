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
