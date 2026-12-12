# V01 checks and remaining work

2026-12-12. This is an incomplete retest record, not a release approval. The [reconciliation](./v01-reconciliation.md) gives the remaining HTTP assertions and public-interface limits. The specification and sync record were not changed. The specification SHA-256 is `299ac65d5e2451a595d3897407afeffd3d38d6be20fc9b766d8d192f7a2638eb`. The base revision was `fd4c360fb2b591581c170ea3270e622d8c5d3f0b`. The images in this candidate were generated from that product revision.

## Independent checks

| Command | Result |
| --- | --- |
| `python3 scripts/dev.py check` | Interrupted at 98% after slow progress. Lint and formatting passed; the test suite has no final result. The orchestrator must rerun it. |
| `python3 scripts/check_catalog.py` | Pass: 438 attributes, 38 entities, 69 code sets. |
| `python3 scripts/check_parameters.py` | Pass. |
| `python3 scripts/check_rule_reads.py` | Pass: 24 rule files. |
| `python3 scripts/check_issues.py` | Pass: 130 issue files. |
| `python3 scripts/check_api_parity.py --docs` | Pass: 211 operations have API tests. |
| `python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check` | Pass. |
| `python3 scripts/gen_data_dictionary.py --check` | Pass. |
| `python3 test-cases/run.py --db /tmp/v01-cycle9.sqlite3 --report test-cases/results/cycle-9-run.md` | Pass: 62 cases and 2,972 calls. The report does not cover all required results. |
| `python3 scripts/trace.py coverage --strict` | Pass: 218 done. |
| `python3 scripts/trace.py reqs --strict` | Pass: 213 done and 27 deferred. |
| `python3 scripts/dev.py run -- python tools/capture_screens.py --all` | Pass: seven role walks and the sample, each with a new demonstration. |
| `python3 scripts/dev.py run -- python tools/capture_screens.py --check` | Pass: zero reference problems. |
| `python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates` | Pass: 87 files. |
| `python3 scripts/check_docs.py reader` | Pass. |
| `python3 scripts/check_docs.py walkthrough` | Pass. |
| `python3 scripts/check_context.py` | Pass; rerun after the final edit. |
| `python3 scripts/spec_sync.py check` | Pass: local record matches specification. This does not publish or fetch a gist. |
| `python3 scripts/check_issues.py --closed` | Pass: no open issue. Deferred issues remain. |
| `test -s test-cases/results/cycle-9-summary.md` | The summary exists but says the retest is incomplete. |
| `test -s plans/demo-correctness/records/final-checks.md` | This record exists but does not establish completion. |

The HTTP and browser commands used local loopback access and a temporary dependency cache. The initial sandbox attempts could not create a socket. The separate nine-stop tour passed with `PYTHONPATH=.` and the provided temporary harness. The tour checked the reason and lineage paths, the closing gate, disclosure content and API reference. It did not test human usability.

The tour identifies the disclosure layout as modeled at stop 6. The HMDA download page labels an incomplete file as draft and not ready for submission. The dashboard states that a green mark covers the checks performed. The screenshot check verifies references, not the full semantic content of every image. Human usability remains unverified.

## Next actions for the orchestrator

1. Resolve the appraisal revision authoring and institution-year trigger decisions in the two deferred A16 issue records. Keep the protected existing expectations and controls. Add public HTTP evidence only when the product can author the required events.
2. Complete the numbered follow-up assertions and the changed-result inventory in the reconciliation. Add black-box cases for each uncovered result, without replacing an existing expected result.
3. Run the full HTTP suite again and replace the partial cycle 9 report and summary. Repeat the walks and screenshot checks after any product or document changes.
4. Run every unchanged command in the V01 gate on the finished candidate. Update this record with final results, date and image revision. Only then mark the step complete.
