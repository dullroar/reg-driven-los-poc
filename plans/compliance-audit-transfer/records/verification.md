# Integration verification

On 2026-12-12 the joined audit-transfer integration used synthetic data and the offline dependency cache. The source inventory covers 346 findings across 18 sibling regimes plus the auditor; the LOS catalog has 15 live regimes. Source findings and LOS catalog entries are different counts.

The two cycle-10 HTTP cases passed with 187 checks across 144 API calls. C10-01 checks two request-scoped regime determinations, the examiner's rate-spread source against independent determination lineage, and the same loan's consummation event and fact. The HMDA cross-report comparison is not run without a locked Q2 register. C10-02 identifies the request's missing RESPA transaction basis and leaves unavailable comparisons not run. The separate examiner API regressions cover locked HMDA comparisons and clock behavior. See [the cycle summary](../../../test-cases/results/cycle-10-summary.md).

The unchanged step gate is:

```sh
python3 scripts/dev.py check && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/check_api_parity.py --docs && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/check_context.py && python3 scripts/spec_sync.py check && test -s plans/compliance-audit-transfer/records/verification.md
```

The independent full synthetic HTTP run passed 70 of 70 cases across 3,483 API calls. Its public `applications.list` returned 99 system applications, including 7 booked and 12 denied. Fresh joined demo preparation and list returned 29 applications.

Two independent runs found the same two protected examiner-screen text failures.
The display repair in `11a17ba4` resolved the loan name, used readable empty-state
labels and used the standard term “credit request.” Both protected tests and
eight adjacent browser and API tests passed independently. The exact integration
rerun passed lint and formatting, 26 catalog tests, 5,207 other tests and
23 subtests. The full test suite and HTTP runner use synthetic data outside the
sandbox because the local test transport stalls at its AnyIO worker boundary
inside the sandbox.

Local joined checks completed:

- `python3 scripts/trace.py coverage --strict`: 218 of 218 implementation tags covered.
- `python3 scripts/trace.py reqs --strict`: 240 requirements; 213 done and 27 explicitly deferred.
- `python3 scripts/check_api_parity.py --docs`: 214 operations, all with API tests; no problems.
- `python3 scripts/check_issues.py`: 151 issue files; no problems.
- Focused `test-cases/run.py --only C10-01 C10-02` using an isolated temporary database: 2 cases passed.
- `python3 scripts/check_context.py`: index, plan, link, secret and forbidden-artifact checks passed after integration documentation; `git diff --check` also passed.

After the display repair, the unchanged gate's HTTP run again passed all 70
cases making 3,483 API calls. The next context check passed. The gate exited 1
at `python3 scripts/spec_sync.py check` because the public sync record still
holds the revision 4 digest. The final nonempty-record check passed when run
separately.

The revision 5 specification SHA-256 is
`dca9b77084cf14d14d70c01454f96c523828b0ac445a75ea7ee9012038c93d29`.
The public gist matched revision 4 at version `bcac8abe2d5c` in the baseline
read-only check. Publishing revision 5 requires the operator workflow in
`AGENTS.md`. Step 22 remains pending on that publication and verification
of the unchanged gate. Archive the plan after the gate passes.
