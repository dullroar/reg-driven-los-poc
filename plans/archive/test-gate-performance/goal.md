# Reduce time spent on LOS test gates

## Ralph loop prompt

> Read `AGENTS.md`, this goal, and `plans/archive/test-gate-performance/plan.md`.
> Read the assigned step. Use its branch and worktree and stay within `touches`.
> Run its gate and record the command, date and result in `evidence`. Keep raw
> profiles outside Git. Record remaining work or a concrete blocker before stopping.
> Keep the protected checks and requirement coverage. Do not weaken a gate to pass it.

## Done when

- The baseline and final runs use the same host, worker count, dependency lock and representative inputs. Record the median of three comparable full runs, setup and call time by module, and CI job time if comparable. The final full gate is faster. Report the measured change and any remaining hotspot.
- A structural test counts work at the measured hot boundary and catches a return to per-call work. An isolation or invalidation test checks the reuse path as applicable.
- Each retired assertion has a retained test ID, its specification markers and the list of all dependent suites or gates. Each full entry point executes the common gate once before dependents on the same code and inputs. A failed or empty common gate fails the full gate. A change to a shared input cannot reuse a pass from another checkout or invocation.
- The normal full gate, serial check, both strict trace checks, API parity, system tests and context checks pass. Keep the `test` and `context` workflows and the normal PR merge checks. Preserve each distinct layer, role, scenario, boundary, failure mode, and data variant. Active plan gate changes require proof that the replacement runs the same assertions on the effective merge candidate.
