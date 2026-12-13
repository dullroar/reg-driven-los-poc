---
gist: "Read me when: you need to apply the current compliance_poc audit findings to the loan origination system."
---

# Apply the sibling compliance audit to LOS

Use the December 11 frontier-model findings and their follow-up plans as the input. The [transfer register](./reference/findings.md) records the shared work and one row for each of the 18 regimes plus the auditor. It lists likely gaps, work the LOS already has, and starting points for focused regression tests. Use the [goal](./goal.md) for completion and approved scope.

## Completion

All 22 steps passed their gates. The [integration record](./records/verification.md)
records the final verification and public specification revision. Step metadata
retains the original gate commands and file paths. Commit `dc04192a` has the
plan at its execution path for exact replay.

## Method

1. Pin the sibling audit inputs and compare the cited cases against the landed demo-correctness baseline. Start with the gaps called out in the register. Read the per-regime plan for disposition and the associated finding for the probe and basis. Use existing inputs and normal LOS entry points.
2. Apply the common result and evidence rules first. Work through the regime steps in their listed order. Each step must produce a disposition for all its source findings and fix each reproduced in-scope gap. A finding that the LOS already handles needs the test or other evidence that shows it.
3. Run the auditor step after the regimes. It tests consistency across the LOS projections and their facts. Run the integration gate after the fixes and update the specification and audit evidence.

## Steps

| Step | Scope |
| --- | --- |
| [01-inventory](./steps/01-inventory.md) | Verify source revisions and candidate LOS paths. |
| [02-common](./steps/02-common.md) | Align results, timing, evidence and authority across regimes. |
| [03-atr](./steps/03-atr.md) through [20-ybs](./steps/20-ybs.md) | Fix the verified LOS gaps from the 18 regime plans. |
| [21-auditor](./steps/21-auditor.md) | Find missing evidence and conflicts across projections. |
| [22-integrate](./steps/22-integrate.md) | Join the fixes, verify the full system and record remaining decisions. |

The steps run in order because several regimes share the specification, data catalog, deadline rules and integration tests.
