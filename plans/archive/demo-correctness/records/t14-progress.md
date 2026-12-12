# T14 checkpoint checks

Date: 2026-12-12. These checks prepared the candidate for driver verification.

- The five new HTTP cases pass together: 5 cases and 275 API calls. The complete cycle 8 suite passed 61 of 61 cases with 2,935 API calls. See the [run](../../../../test-cases/results/cycle-8-run.md) and [summary](../../../../test-cases/results/cycle-8-summary.md).
- The strict requirement trace passed: 213 built and 27 deferred.
- The strict acceptance trace passed with 218 done. Calculator, deadline, API and rule tests cover the previously unmarked cases. The final focused selection passed 97 tests.
- All eight browser walks passed and regenerated their images in the prior run. The image reference check passed after the walks. The terms check passed for 87 files.
- The reader and walkthrough checks passed after regenerating the trace matrix and repairing the excerpts. The proof page gives the measured totals for tests, API operations, system cases and application outcomes.
- The 77 focused tolerance, Appendix J, loan calculation and ATR tests passed. Ruff passed on the changed HTTP files. The context and whitespace checks passed.
- Local sockets were denied in the sandbox. The HTTP and browser runs passed with local socket access outside the sandbox. A temporary copy of the locked dependency cache avoided writes to the shared cache.

The driver passed the full gate and scope check. See the [checkpoint record](../steps/t14-checkpoint.md).
