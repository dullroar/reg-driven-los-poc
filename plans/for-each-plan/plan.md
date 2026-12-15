---
gist: "Read me when: you want to see the format of a plan. (Template only. Copy this folder to start a plan.)"
---

# Plan: <plan name>

This file is the high-level plan. The detail is in `steps/`.

## Approach

Describe the approach in a few short paragraphs. Name the main decisions and why.

## Steps

| Step | Goal | Depends on |
| --- | --- | --- |
| 01-first-step | <one sentence> | none |

## Parallelism

Name the steps that can run at the same time. They must not touch the same files.

## Test schedule

Give each step a gate that proves its change. Use the regression level in
[the repository declaration](../../test-levels.toml) after a group of merged
steps. Set `regression_every` in `loop.yaml` when the runner supports test
levels. Run the full level on the frozen plan head. Keep the plan's own
acceptance checks and the required hosted checks.

## Risks

- <Risk and how you handle it.>
