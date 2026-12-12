---
id: 03-integrate
status: done
depends_on: [02-install]
touches:
  - .github/workflows/context.yml
  - docs/plan-preflight.md
  - docs/README.md
  - plans/archive/adopt-plan-preflight/steps/03-integrate.md
  - plans/AGENTS.md
lane: none
requirements: [R1]
gate: python3 plans/archive/adopt-plan-preflight/tools/child.py check-integrate && python3 scripts/check_context.py
claimed_by: claude cli-default
claimed_at: "2026-12-09T13:32:53Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Run the checker in CI

## Change

- In `.github/workflows/context.yml`, run `python3 scripts/plan_preflight.py --all`. Keep all existing triggers, jobs and steps. Pin each new action to a full commit SHA.
- Write `docs/plan-preflight.md`. Give the command `python3 scripts/plan_preflight.py plans/<plan>`. Link it from `docs/README.md` if that file exists.
- Refresh the generated indexes if `scripts/build_indexes.py` exists.

## Resume notes

(none)
