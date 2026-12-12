# Reader document verification

Date: 2026-12-12.

- Updated the reader documents for revision 4 and the current deferred list. The disclosure tour uses the booked home application A-2027-0014 and one credit request. The notice row labels that say “summary sheet” are the current screen labels; the job aids also state the content and layout limit.
- `python3 scripts/trace.py matrix > docs/traceability.md`: regenerated; no change to the tracked matrix.
- `python3 scripts/trace.py reqs --strict`: 213 built and 27 deferred, of 240. `python3 scripts/trace.py coverage --strict`: 218 done. `python3 scripts/trace.py ids`: 22 AR, 45 DL and 18 N IDs. `rg -c '^N-' data/reference/notices.csv`: 21.
- The proof page retains the test, HTTP, application and operation measurements from checkpoint T. This documentation change does not alter those measurements.
- `python3 scripts/check_docs.py reader`, `python3 scripts/check_docs.py walkthrough` and `python3 scripts/check_context.py`: pass.
- `python3 scripts/dev.py test tests/tools/test_check_docs.py tests/web/test_t13_disclosure_screens.py tests/api/test_t13_disclosure_screens.py`: 16 passed with local socket access outside the sandbox.
- `PYTHONPATH=. python3 scripts/dev.py run -- python tests/browser/disclosure_keyboard_check.py`: pass with local socket access outside the sandbox. At width 1280, the automated walk follows the sent complete Loan Estimate through tolerance to the sent complete Closing Disclosure of the same request. The sandbox attempt could not open a local socket. This is not human testing.
- The driver passed the full gate with 4,947 tests and 23 subtests. An independent browser replay passed all nine tour stops on a new fictional database. The [reader step](../steps/z02-reader-documents.md) records the merge.
