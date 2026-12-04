---
id: g02-gist-sync-2
status: pending
depends_on: [g01-spec-revision-2, c21-gist-sync-1]
touches:
  - docs/spec/gist-sync.json
lane: none
gate: python3 scripts/spec_sync.py check
agent: operator
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Operator: copy the final specification to the public gist

The second specification revision changed the copy in the repository. The operator copies it to the gist, as in step c21.

## Action

- Do the actions of `plans/los-poc/steps/c21-gist-sync-1.md` again: read the diff, run `python3 scripts/spec_sync.py push` in the plan worktree, commit `docs/spec/gist-sync.json` on the plan branch, start the loop again.

## Done when

- `python3 scripts/spec_sync.py status` says `equal`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
