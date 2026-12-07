---
id: s01-spec-revision-3
status: pending
depends_on: [v01-system-test, g06-reader-documents]
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/issues/**
  - docs/spec/CHANGELOG.md
  - docs/spec/README.md
  - data/reference/system_tables.d/s01-spec-revision-3.csv
  - tests/api/operation_roles.d/s01-spec-revision-3.csv
lane: none
gate: python3 scripts/check_issues.py --closed && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py check && python3 scripts/check_context.py
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Apply the specification issues of this plan to the specification (third revision)

The steps of this plan wrote an issue file when the specification and `reference/decisions.md` did not give a reading. Each step built the more restrictive reading and continued. This step is the editor. It keeps the specification current with what the plan found, so that the next reader does not meet the same problem.

## The rule of direction

The specification drives the design and the code. The code does not drive the specification.

- Change the specification only when one of these supports the change: a regulation source (cite it), a decision of the institution (`plans/role-pilot/reference/decisions.md`, `docs/institution/`), or a real gap, contradiction or error in the specification text that an issue file shows.
- Each change stays inside the regulation. Never remove or weaken a duty ("must") of the specification. Never widen a choice that a regulation does not give.
- Never change the specification only because the code does a thing in a different way. If the code differs from the specification and no source supports the code, the code is wrong: write a code follow-up issue (see below). Do not edit the specification to match it.
- An issue that needs a decision of the owner (a legal reading where the sources do not agree, or a policy of the institution that `decisions.md` does not give) is `deferred`, with `owner to decide` and the options in its `## Resolution`. Do not decide it for the owner.

## Read first

- `plans/archive/los-poc/steps/c20-spec-revision-1.md`, section "Change": the rules of a specification revision (the marks **[V]**, **[U]**, **[P]**, no new or renumbered ID, Part III answers, the change log, the follow-up issues). They all apply here, with the rule of direction above.
- Each file in `docs/spec/issues/` with `status: open`. `python3 scripts/check_issues.py --closed` lists them.
- `docs/spec/CHANGELOG.md` and `docs/spec/README.md`.
- `plans/role-pilot/reference/decisions.md` and `docs/institution/`.
- In `docs/spec/regulation-driven-loan-origination-requirements.md`: the sections that the open issues name, section 7.4 (roles of the acts) and Part III.

## Change

1. Run `python3 scripts/trace.py ids` and `python3 scripts/trace.py coverage` and keep the output, to compare after the edit.
2. For each open issue, decide `applied`, `rejected` or `deferred`, by the rule of direction. Group issues that name the same place.
3. Read section 7.4 against `plans/role-pilot/reference/role-matrix.md` and the roles of decision D-1. The roles are decisions of the institution. If 7.4 now names fewer roles than the product enforces, or a role does an act that 7.4 does not allow, add the role or the act to 7.4 as a working answer of the institution (mark **[P]**, `adopted for the proof of concept; counsel to confirm`). Do not change a separation of duties that 7.4 or section 10 demands.
4. Part III: for each question that a decision of this plan (D-1 to D-8) answers, add the working answer and its source under the question. Do not delete a question.
5. Edit the specification. Add a line for each change to `What changed in this version`. Add an entry `Revision 3 (<date>)` to `docs/spec/CHANGELOG.md` (newest first; the issue IDs for each line). Update `docs/spec/README.md` only if a fact in it is now wrong.
6. In each issue file: set `status` and add `## Resolution` (what changed and where, or why not). Never delete an issue file.
7. If an applied change makes the code wrong, do not change code. Write `docs/spec/issues/s01-spec-revision-3-code-followups.md` with `kind: improvement`, `status: deferred` and one item for each follow-up.
8. Run `python3 scripts/trace.py ids` and `python3 scripts/trace.py coverage` again. The counts are the same, plus the IDs that you added on purpose. No ID is newly `missing`.

If no issue is open, change nothing but the record of this step.

## Do not change

- All code, tests, data and test cases. `docs/spec/gist-sync.json` (step `s02-gist-sync-3` changes it).
- `docs/traceability.md` (step `v02-sync-and-walk` makes it current).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `python3 scripts/check_issues.py --closed` passes: no issue is open.
- The change log has an entry for this revision, or the record says that no issue was open.
- The gate passes.

## Record

Write the gate command, the result and the date here. List: the issues applied, rejected and deferred (with the count of each); each issue deferred for the owner, with its question in one line; the code follow-ups.

## Resume notes

(none)
