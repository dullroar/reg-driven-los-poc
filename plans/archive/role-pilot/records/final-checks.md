# Final checks of plan role-pilot

Step: `v02-sync-and-walk`. Date: 2026-12-08. Run each command from the root of the repository.

## The commands of the gate

| Command | Result on 2026-12-08 |
| --- | --- |
| `python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check` | Pass: the files are current. |
| `python3 scripts/gen_data_dictionary.py --check` | Pass: the document is current. |
| `python3 scripts/check_api_parity.py --docs` | Pass: 0 problems. |
| `python3 scripts/check_docs.py reader` | Pass: 0 problems. |
| `python3 scripts/check_docs.py walkthrough` | Pass: 0 problems. |
| `python3 scripts/check_catalog.py` | Pass: 0 problems. |
| `python3 scripts/check_parameters.py` | Pass: 0 problems. |
| `python3 scripts/check_rule_reads.py` | Pass: 19 rule files, 0 problems. |
| `python3 scripts/check_issues.py` | Pass: 94 issue files, 0 problems. |
| `python3 scripts/trace.py coverage --strict` | Pass: 129 of 129 done. |
| `python3 scripts/trace.py reqs --strict` | Pass: 194 done, 31 deferred. |
| `python3 scripts/check_ci.py` | Pass: 0 problems. |
| `python3 scripts/spec_sync.py check` | Pass: the specification matches the copy record. |
| `python3 scripts/dev.py run -- python tools/capture_screens.py --all` | Pass: each walk passed. |
| `python3 scripts/dev.py run -- python tools/capture_screens.py --check` | Pass: 0 problems. |
| `python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates` | Pass: 78 files, 0 problems. |
| `test -s plans/archive/role-pilot/records/final-checks.md` | Pass: this file. |
| `python3 test-cases/run.py` | Pass: 30 of 30 cases, 1120 API calls. |
| `python3 scripts/check_context.py` | Pass. |
| `python3 scripts/dev.py check` | Pass: lint, and 3111 tests in 16 minutes. |

## Counts

| What | Count |
| --- | --- |
| Automated tests | 3111 |
| System test cases | 30 |
| Operations of the API | 123 (119 used by the screens, 123 with an API test) |
| Walks | 8: 7 job aid walks and the walk `sample` |
| Images | 131: 130 for the job aids and 1 for the walk `sample` |

## Notes

- `docs/traceability.md` was already equal to `python3 scripts/trace.py matrix`.
- `data/reference/system_tables.csv` did not change. The data dictionary script found a description for each table and each column. Some of them are in `data/reference/system_tables.d/`.
- No walkthrough excerpt needed a new copy.
- Some images change from one run of the walks to the next. This step did not find the cause.
