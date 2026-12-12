# V01 final checks

2026-12-12. Revision 4 SHA-256 is `299ac65d5e2451a595d3897407afeffd3d38d6be20fc9b766d8d192f7a2638eb`. The driver ran the full unchanged gate on candidate `459758e`, regenerated the screenshots and merged them at `30e4ae5`. The product code is the same as at `fd4c360`. This step adds HTTP regressions and reader guidance. The [reconciliation](./v01-reconciliation.md) records the expected results and evidence limits.

## Verification commands

| Command | Result |
| --- | --- |
| `python3 scripts/dev.py check` | Pass. Ruff lint and formatting passed. 4,947 tests and 23 subtests passed in 16 minutes 49 seconds. |
| `python3 scripts/check_catalog.py` | Pass with 438 attributes, 38 entities and 69 code sets. |
| `python3 scripts/check_parameters.py` | Pass. |
| `python3 scripts/check_rule_reads.py` | Pass with 24 rule files. |
| `python3 scripts/check_issues.py` | Pass with 130 issue files. |
| `python3 scripts/check_api_parity.py --docs` | Pass with tests for all 211 operations. |
| `python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check` | Pass. |
| `python3 scripts/gen_data_dictionary.py --check` | Pass. |
| `python3 test-cases/run.py` | Pass with 68 of 68 cases and 3,326 calls. The report run named its fresh database with `--db` and wrote [cycle 9 evidence](../../../../test-cases/results/cycle-9-run.md) with `--report`. |
| `python3 scripts/trace.py coverage --strict` | Pass with 218 done. |
| `python3 scripts/trace.py reqs --strict` | Pass with 213 built and 27 deferred. |
| `python3 scripts/dev.py run -- python tools/capture_screens.py --all` | Pass. Seven role walks and the sample each began with a new demonstration. |
| `python3 scripts/dev.py run -- python tools/capture_screens.py --check` | Pass with zero reference problems. |
| `python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates` | Pass across 87 files. |
| `python3 scripts/check_docs.py reader` | Pass. |
| `python3 scripts/check_docs.py walkthrough` | Pass. |
| `python3 scripts/check_context.py` | Pass. |
| `python3 scripts/spec_sync.py check` | Pass. The local status record matches the specification. The operator record covers the independent gist fetch. |
| `python3 scripts/check_issues.py --closed` | Pass. The issue index has no open status. Deferred paths are tracked. |
| `test -s test-cases/results/cycle-9-summary.md` | Pass. The summary links to the generated report and reconciliation. |
| `test -s plans/archive/demo-correctness/records/final-checks.md` | Pass. |

## Browser evidence

The nine-stop automated tour passed again on a fresh fictional database. It exercised the Loan Officer and compliance work lists, AR-05 lineage and source, the fee gate and closing conditions, the sent LE and CD on one request, the confirmed denial, the restricted monitoring log and the live API reference. The browser checks used local loopback. No external material was submitted.

| Expected at point of use | Evidence |
| --- | --- |
| The header shows the demo date of March 3, 2027. | [Compliance Specialist dashboard](../../../../docs/job-aids/images/compliance-specialist/03-dashboard.png). |
| A red mark shows the reason, duty and next action. The trace identifies the source. | [Dashboard reasons](../../../../docs/job-aids/images/compliance-specialist/04-reasons.png) and [determination lineage](../../../../docs/job-aids/images/compliance-specialist/08-lineage.png). |
| The fee stop identifies why the action is blocked and what evidence is needed. | [Blocked fee](../../../../docs/job-aids/images/loan-officer/11-fee-stopped.png). |
| The register download holds draft status while filing fields or edits need review. | [HMDA download](../../../../docs/job-aids/images/compliance-specialist/17-hmda-download.png) and CB-03 in the generated HTTP report. |

The tour labels the disclosure layout and appraisal revision limit at the relevant stops. The Compliance Specialist job aid gives the refusal act and explains draft HMDA and external acknowledgment. Screenshot references and browser text or actions were checked automatically. Human usability remains unverified.
