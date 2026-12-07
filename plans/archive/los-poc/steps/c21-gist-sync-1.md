---
id: c21-gist-sync-1
status: done
depends_on: [c20-spec-revision-1]
touches:
  - docs/spec/gist-sync.json
lane: none
gate: python3 scripts/spec_sync.py check
agent: operator
claimed_by: operator
claimed_at: "2026-12-04T21:59:05Z"
evidence: gate passed 2026-12-04 (operator step, driver-verified)
---

# Operator: copy the revised specification to the public gist

The specification lives in this repository and in a public gist. Step c20 changed the copy in the repository. Only the operator can change the gist, because that needs the GitHub login and a network.

## Action

- Read the diff of the specification on the plan branch: `git diff main...plan/los-poc -- docs/spec/regulation-driven-loan-origination-requirements.md`. You publish this text under your name.
- In the plan worktree, on the plan branch, run `python3 scripts/spec_sync.py push`. It refuses if the gist changed after the last recorded copy; then run `python3 scripts/spec_sync.py pull` in a scratch clone, merge by hand, and try again.
- Commit `docs/spec/gist-sync.json` on the plan branch: `git add docs/spec/gist-sync.json && git commit -m "plan(los-poc): specification copied to the gist"`.
- Start the loop again. The driver runs the gate and marks this step done.

## Done when

- `python3 scripts/spec_sync.py status` says `equal`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
