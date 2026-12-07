---
id: s02-gist-sync-3
status: pending
depends_on: [s01-spec-revision-3]
touches:
  - docs/spec/gist-sync.json
lane: none
gate: python3 scripts/spec_sync.py check
agent: operator
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Operator: copy the revised specification to the public gist

Step `s01-spec-revision-3` changed the copy of the specification in the repository, or it found nothing to change. The public gist must stay equal to it. Only the operator can write to the gist: it needs the `gh` login.

## Action

1. Read the diff of `docs/spec/` from `main` to the plan branch. Check each change against the rule of direction in `s01-spec-revision-3.md`: a source supports it, it stays inside the regulation, it weakens no duty, and it does not only copy the code.
2. Give the owner each issue that `s01` deferred with `owner to decide`. The owner decides now or later. A decision now goes into the specification before the copy, in a new attempt of `s01` or by the operator.
3. If the specification changed: run `python3 scripts/spec_sync.py status`, then `python3 scripts/spec_sync.py push` in a worktree of the plan branch. Commit `docs/spec/gist-sync.json` on the plan branch.
4. If the specification did not change, the gate passes with no action.
5. Start the loop again.

## Done when

- `python3 scripts/spec_sync.py status` says `equal`.
- The gate passes.

## Record

Write the gate command, the result and the date here.

## Resume notes

(none)
