# Batch waves: how the batch tool works and what it cost

This plan used a batch API for part of its drafting. This page says how the tool works. It also reports, for each wave, what it made and what it cost. The numbers come from the record file of each wave. They are facts of this one plan, not a forecast.

## How the tool works

The tool is `tools/batch_wave.py`. It sends one *wave* of independent requests to the Message Batches API. The vendor charges half price for a batch. The answer can take hours.

- A wave is a JSON manifest. It names the model, a cost cap, the files that all requests share and a list of units. One unit is one request: an ID, the plan step it belongs to, a prompt, context files and the paths that the answer may write.
- The shared files go once, as a cached system prompt. This lowers the cost of each unit.
- `estimate` prints the number of requests and a cost estimate. It needs no key and no network.
- `run` submits the wave, waits, stores the drafts and writes `record.json`. A wave that cannot run (no key, over the cost cap, vendor error) still ends with exit 0. Each unit then has the state `no-draft` and a reason. The plan uses agents for those units.
- `check` needs no key and no network. It checks that the record covers each unit and that each drafted file exists in an allowed path.
- `apply --step STEP` copies the drafts of the units of one step to their final paths. It exits 0 only when every unit of the step had a draft.
- The key comes from the environment or from a key-store command. The tool never writes or prints it.

The drafts are tracked files. A draft is never trusted. The step that imports a draft has a gate. On the first attempt a script applies the drafts and runs the gate. If the gate passes, the step is done with no agent. If the gate fails, an agent repairs or replaces the draft.

## The waves

All four waves ran on 2026-12-04 with the model `claude-opus-5-5`. The cost is the figure in the record file of the wave.

| Wave | Units | Drafted | No draft | Cost (USD) |
| --- | --- | --- | --- | --- |
| rules | 34 (a module and a test file for each of 17 rules) | 34 | 0 | 5.66 |
| acceptance | 22 (one test for each of AT-01 to AT-22) | 22 | 0 | 3.71 |
| review | 7 (one review for each area of the code) | 2 | 5 | 3.45 |
| docs | 8 (seven walkthrough pages and the walkthrough index) | 7 | 1 | 1.57 |
| **Total** | 71 | 65 | 6 | 14.38 |

### Units that passed the gate with no agent

The step files record this only in part. Where a step file says nothing, this page does not claim a pass.

- **rules.** No step file says that a rule draft passed as it was. Seven step files say the draft was repaired: AR-05, AR-06, AR-07, AR-10, AR-12, AR-16 and AR-18. The causes were small: a lint error, a long line, a missing test parameter, and (for AR-12 and AR-18) a logic fix. The other ten steps left the draft note unfilled. So the number of rule units that passed with no agent is not known from the records.
- **acceptance.** 16 of 22 tests passed as they were: AT-01 to AT-05 and AT-21 (six), AT-07, AT-08, AT-09 and AT-20, and AT-10, AT-11, AT-12, AT-13, AT-16 and AT-17. AT-06 was repaired by a fix in the code, with no change to its assertions. For AT-14, AT-15, AT-18, AT-19 and AT-22 the step files do not say.
- **review.** The wave is not a gate wave. A draft is a list of findings, and an agent checks each finding. See below.
- **docs.** No step file says that a page passed with no agent. The draft of the index page had links that work only in its own folder, so it was removed. An agent finished the walkthrough step.

### The review wave

Five of the seven units ended with `no-draft`, because the answer reached the token limit (`max_tokens`). The agents of those five review steps did a direct review with no batch findings. The two drafts that exist gave 17 findings for the FCA rules and 19 for the API. The review step then checked each one. For the FCA rules, 13 were confirmed, 1 rejected, and 4 specification issues came out. For the API, 15 were confirmed, 3 rejected and 1 specification issue was recorded.

### The docs wave

One unit, the page on restricted data, had no draft: the reply had no file block. An agent wrote that page.

## What it cost, and a reading of it

The four waves cost 14.38 USD in all. The rules wave was the largest, with about 421,000 output tokens. The acceptance wave read about 4.7 million tokens from the cache. This shows why the shared prompt is cached.

The tool paid off where the task has a firm gate and a clear unit: a rule module with its tests, an acceptance test. It paid off less where the answer is long and open (the review wave) or where facts must be checked against the repository (the docs wave). Plan for a repair step after each wave. Do not count a draft as done until its gate passes.
