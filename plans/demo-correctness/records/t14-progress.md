# T14 checkpoint: work in progress

Date: 2026-12-12. This record is not completion evidence.

- The five new HTTP cases pass together: 5 cases and 275 API calls. The complete cycle 8 suite passed 61 of 61 cases with 2,935 API calls. See the [run](../../../test-cases/results/cycle-8-run.md) and [summary](../../../test-cases/results/cycle-8-summary.md).
- The strict requirement trace passed: 213 built and 27 deferred.
- The strict acceptance trace did not pass: 198 of 218 done. The missing rows are AT-61, AT-65, AT-68, AT-70 through AT-80, AT-84, AT-87 through AT-89, AT-93 and AT-94. Compare each complete row with the tests before adding a marker.
- All eight browser walks passed and regenerated their images in the prior run. The image reference check passed after the walks. The terms check passed for 87 files.
- The reader and walkthrough checks passed after regenerating the trace matrix and repairing the excerpts. Regenerate the matrix again after changing the tests.
- The 77 focused tolerance, Appendix J, loan calculation and ATR tests passed. Ruff passed on the changed HTTP files. The context and whitespace checks passed.
- Local sockets were denied in the sandbox. The HTTP and browser runs passed with local socket access outside the sandbox. A temporary copy of the locked dependency cache avoided writes to the shared cache.

Next: prove the 20 complete acceptance rows and regenerate the matrix. Run the targeted checks in the step again. The full Ralph gate and scope check remain for the orchestrator. Do not mark the step done before those checks pass.
