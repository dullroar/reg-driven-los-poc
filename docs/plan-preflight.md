# Plan preflight

The plan preflight finds problems in a plan before the plan runs. It looks for steps that touch the same files and for steps that share a lane. Steps that run at the same time must not do either.

## Check one plan

```
python3 scripts/plan_preflight.py plans/<plan>
```

Replace `<plan>` with the name of the plan folder.

## Check all plans

```
python3 scripts/plan_preflight.py --all
```

This checks each `plans/*/` folder that has a `steps/` folder. It skips `plans/archive/`.

## Show harmless findings

Add `--notes` to see overlaps and shared lanes that do no harm.

## CI

The `context` workflow runs `python3 scripts/plan_preflight.py --all` on each pull request and each push to `main`. The workflow fails if the checker finds a problem.
