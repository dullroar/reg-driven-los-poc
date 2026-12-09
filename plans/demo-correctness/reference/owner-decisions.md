# Owner decisions of 2026-12-09

The owner read a list of work that was not done and not planned. The owner decided each item on 2026-12-09. This file is the record. Steps of plan `demo-correctness` follow it. Do not change it in a step.

A decision of the owner is institution policy for the proof of concept. It is not legal advice. Counsel must confirm each one before real use. In the specification, mark the text of a decision **[P: owner decision 2026-12-09; counsel to confirm]**.

## The decisions

| ID | Item | Decision of the owner | Steps |
| --- | --- | --- | --- |
| D-1 | Two requirements are marked "done" with no code: 077 (closing-cost tolerance calculation) and 177 (tax ID encrypted and masked). | Correct the two claims in the first step. Step `t04-tolerance` then builds the tolerance calculation. The encryption of the tax ID stays not built: it is security work (D-13). | `s01-spec`, `a01-spec-decisions`, `t04-tolerance` |
| D-2 | AR-05 answers `indeterminate` for the higher-priced mortgage loan (HPML) status when only the second-appraisal part is not decided. | Report the HPML status as soon as the rate spread decides it. Show the second appraisal as pending until its facts are on file. | `a01-spec-decisions`, `a07-hpml-status` |
| D-3 | Evidence of joint intent is checked only at consummation (G-05). | Check it at the credit decision gate (G-03) also. | `a01-spec-decisions`, `a08-joint-intent` |
| D-4 | The lock of the HMDA quarter (G-08) reads two facts and ignores the workflow state. | Correct it in this plan, with the HMDA steps. | `a01-spec-decisions`, `a05-hmda-lock` |
| D-5 | A consumer home loan waits on a repayment source that cannot change its collateral evaluation type (AR-13). | Limit the repayment-source test to business loans. | `a01-spec-decisions`, `a09-evaluation-type` |
| D-6 | An edit of the purpose allocation does not ask for a new purpose analysis (AR-01). | The edit must ask for a new purpose analysis. | `a01-spec-decisions`, `a10-purpose-analysis` |
| D-7 | After a denial or a withdrawal, seven deadline rows have no decided status: DL-17, DL-26, DL-27, DL-28, DL-29, DL-33 and DL-34. | Set each status from its own regulation. The statuses can differ. | `a01-spec-decisions`, `a03-denied-rows` |
| D-8 | Flood escrow: how to join the results of several collateral links, and the exception codes. | Build it with the flood step in this plan. | `a01-spec-decisions`, `a04-flood-escrow` |
| D-9 | Older follow-ups: YBS on consumer loans, a seeded decision with no delegation, completion events for seven deadline rows, version IDs on locked register rows. | Do them in this plan. | `a02-spec-followups`, `a06-register-lineage`, `a11-ybs-delegation`, `a12-completion-events` |
| D-10 | Shared closing costs across loans that close together, and a duty that opens again after a change. | Do them in this plan. | `a02-spec-followups`, `a13-shared-costs`, `a14-duty-recurrence` |
| D-11 | TRID content: the content of the Loan Estimate and the Closing Disclosure, the tolerance calculation, the APR of irregular loans, the escrow estimate. | Do it in this plan, after all other work. | `t01` to `t10`, `t13` |
| D-12 | Ability to repay is "not specified" in the specification, and the product computes no debt-to-income ratio. | Do it in this plan, with TRID. | `t02-spec-atr`, `t11-dti`, `t12-atr-qm` |
| D-13 | Security: authentication, encryption, role-based access review. | Do not do it. Ignore it for now. | none |
| D-14 | The 15 ideas for the screens in `plans/archive/role-pilot/records/container-audit.md`. | Do them in this plan. | `d01` to `d05` |
| D-15 | No person has tried the roles. | People test the product now. Their feedback comes in a separate plan after this one. This plan makes no claim that a person tried a task. | `v01-retest` |
| D-16 | Guarantees, the branch model, industry codes, HVCRE reclassification, the risk-rating scale. | In scope. Do them in this plan. | `b01` to `b07` |
| D-17 | The regimes that the specification set aside. | Bring in RESPA if it is still current, and the Military Lending Act. The others stay out of scope for now: OFAC screening, the SAFE Act, the Servicemembers Civil Relief Act, state law, CECL, the Call Report, FATCA, the general ledger, real connections to other systems, a portal for applicants, loan servicing. | `c01` to `c07` |

## How the owner wants the plan run

- Use `ralph-looper`. Do not use the `/loop` command of Claude Code.
- Prefer Anthropic agents. Each step has `agent: claude` and `fallback: claude`.
- Prefer agents that run in real time. This plan has no batch wave.
- The cost figures that the steps report do not limit the plan.

## Working readings that the orchestrator proposed

The owner agreed to the direction of each item. Where the owner gave no detail, the orchestrator proposed the reading below. Each one is **[P]** until the owner or counsel changes it. A specification step can make a reading more restrictive when the regulation text in `reference/` demands it, and must then say so in an issue file.

| Decision | Working reading |
| --- | --- |
| D-3 | Evidence of joint intent must exist at the time of application. Evidence with a later date does not meet the condition of the gate. The gate names the problem. An approved override is the only way past. |
| D-4 | G-08 counts a final action from the recorded action facts. When the action facts and the workflow state of an application disagree, the lock is refused with a reason that names the application and the disagreement. A final action with no AR-08 determination is refused with a reason that names the missing determination. The seed data must agree with itself. |
| D-6 | When the purpose allocation changes after a purpose analysis is on file, the analysis is stale. AR-01 answers `indeterminate` until a named person confirms the analysis or records a new one. The product opens a task for that person. |
| D-16 | The risk-rating scale has 14 grades for the probability of default. A table maps each grade to a class of the Uniform Classification System. The 5-grade code set goes. |
