---
id: g01-spec-revision-2
status: done
depends_on: [f01-review-rules-consumer, f02-review-rules-fca, f03-review-deadlines, f04-review-workflow, f05-review-data-controls, f06-review-notices-web, f07-review-api]
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/issues/**
  - docs/spec/CHANGELOG.md
  - docs/spec/README.md
lane: integration
gate: python3 scripts/check_issues.py --closed && python3 scripts/trace.py coverage --strict && python3 scripts/dev.py check && python3 scripts/check_context.py
claimed_by: claude sonnet
claimed_at: "2026-12-05T01:21:31Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Apply the open specification issues to the specification (second revision)

The acceptance, control and review steps wrote more specification issues. This step applies them, in the same way as step c20.

## Read first

- `plans/los-poc/steps/c20-spec-revision-1.md`: the rules of a specification revision. They all apply here.
- Every file in `docs/spec/issues/` with `status: open`.
- `docs/spec/CHANGELOG.md`.

## Change

- Do what step c20 says, for the issues that are open now.
- Also read the issues that c20 closed as `deferred` with a follow-up for code: if the follow-up is done, say so in the `## Resolution`.
- Add a short section near the top of the specification, after `What changed in this version`: `Proven by a reference implementation`: one paragraph that names this repository as a proof of concept that builds Part II, says what it defers (`docs/spec/deferred.csv`), and says that the institution answers in Part III are working assumptions.
- After your edit, `python3 scripts/trace.py coverage --strict` must still pass.

## Do not change

- All code and data. `docs/spec/gist-sync.json`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- No issue is open.
- The change log has an entry for this revision.
- The gate passes.

## Record

Gate: `python3 scripts/check_issues.py --closed && python3 scripts/trace.py coverage --strict && python3 scripts/dev.py check && python3 scripts/check_context.py`. Result: passed (65 issues closed, 1798 tests passed), 2026-12-04.

Decisions: 26 issues closed (19 applied, 5 deferred, 1 rejected counting e02; see each `## Resolution`). Code follow-ups are in `docs/spec/issues/g01-spec-revision-2-code-followups.md`. New table 7.4 (roles of the acts) and the party role `territory_notice_institution` are working assumptions.

## Resume notes

(none)
