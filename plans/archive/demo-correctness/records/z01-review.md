# Revision 4 review checks

Date: 2026-12-12. See the [revision step](../steps/z01-spec-revision.md) for the driver verification.

- `python3 scripts/check_catalog.py`: pass, 438 attributes, 38 entities and 69 code sets.
- `python3 scripts/check_parameters.py`: pass.
- `python3 scripts/check_issues.py --closed`: pass, 130 issue files and no open issue.
- `python3 scripts/gen_data_dictionary.py --check`: pass.
- `python3 scripts/check_context.py`: pass.
- `python3 scripts/trace.py coverage --strict`: pass, 218 markers covered.
- `python3 scripts/trace.py reqs --strict`: pass, 213 done and 27 deferred, out of 240 numbered requirements. Trace coverage is not proof of every branch.
- `UV_CACHE_DIR=/tmp/t14-shared-cache python3 scripts/dev.py test tests/test_catalog.py`: pass, 26 tests.
- `UV_CACHE_DIR=/tmp/t14-shared-cache python3 scripts/dev.py test tests/operations/test_registry.py`: pass, 16 tests.
- The combined API facts and registry test did not finish in this sandbox and was interrupted. The registry code and test assert field propagation, but this run does not supply a passing HTTP facts test.

The specification assigns 001–232 and 240–247; 233–239 are unassigned. It has AR-01 through AR-22, 45 named deadline IDs, G-01 through G-08 and AT-01 through AT-94. The list of deferred Part I requirements remains unchanged. The issue records retain partial implementation gaps that a requirement-level trace cannot express.

The [operator publication step](../steps/o01-gist.md) records the revision hash and publication status.
