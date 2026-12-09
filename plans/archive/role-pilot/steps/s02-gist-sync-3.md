---
id: s02-gist-sync-3
status: done
depends_on: [s01-spec-revision-3]
touches:
  - docs/spec/gist-sync.json
lane: none
gate: python3 scripts/spec_sync.py check
agent: operator
claimed_by: operator
claimed_at: "2026-12-08T19:22:58Z"
evidence: gate passed 2026-12-08 (operator step, driver-verified)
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

2026-12-08, operator (orchestrator). Reviewed the diff of `docs/spec/` from `main` against the rule of direction of `s01-spec-revision-3`: each change has a source, stays inside the regulation and weakens no duty. Checked the citations of section 3.5 against 12 CFR part 614 (§ 614.4255 "Independence requirements"; § 614.4250(a)(7); § 614.4260(b)) and corrected their tags and wording. The owner decided the ten issues that `s01` deferred (all recommendations accepted); the decisions are in the specification with the tag "owner decision 2026-12-08", the issue files are `applied`, and the code follow-ups are items 10 to 17 of `docs/spec/issues/s01-spec-revision-3-code-followups.md`. One wording was widened before the push so that AR-17 reads a flagged report of any party, not only of a borrower. Open for a later decision: the status after a denial of DL-17, DL-24, DL-26 to DL-29, DL-33 and DL-34, and whether `fca_borrower_rights` applies to each application (7.5).

`python3 scripts/spec_sync.py push`: new gist version 80319ddbbd0b. `python3 scripts/spec_sync.py status`: equal. Gate `python3 scripts/spec_sync.py check`: ok.

## Resume notes

(none)
