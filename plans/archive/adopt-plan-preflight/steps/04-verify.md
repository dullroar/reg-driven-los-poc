---
id: 04-verify
status: done
depends_on: [03-integrate]
touches:
  - plans/archive/adopt-plan-preflight/records/verify.json
  - plans/archive/adopt-plan-preflight/steps/04-verify.md
  - plans/AGENTS.md
lane: none
requirements: [R1]
agent: script
run: python3 plans/archive/adopt-plan-preflight/tools/child.py verify
gate: python3 plans/archive/adopt-plan-preflight/tools/child.py check-verify && python3 scripts/check_context.py
claimed_by: script cli-default
claimed_at: "2026-12-09T13:33:03Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Verify the installed checker

Run the clean fixture, both conflict fixtures, the repository plans and the driver probes. The operator passes `RALPH_RUNNER`.

## Resume notes

(none)
