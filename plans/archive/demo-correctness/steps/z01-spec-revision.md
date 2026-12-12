---
id: z01-spec-revision
status: done
depends_on: [t14-checkpoint]
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/CHANGELOG.md
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/institution
  - data/reference
  - tests
  - docs/data-dictionary.md
  - docs/glossary.md
  - plans/archive/demo-correctness/records
lane: none
gate: python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_issues.py && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_context.py && python3 scripts/dev.py check && python3 scripts/check_issues.py --closed && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && test -s plans/archive/demo-correctness/records/owner-to-decide.md
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T10:36:04Z"
evidence: gate passed 2026-12-12 (driver-verified)
---

# Close revision 4 of the specification from the issue files of the run

## Why

The code steps wrote issue files where the specification was wrong, silent or unclear. The specification leads the code. This step puts each finding into the specification, inside the limits of the regulations.

## Read first

- Each issue file in `docs/spec/issues/` with the status `open` or `deferred`.
- `plans/archive/demo-correctness/records/issue-dispositions.md` and `plans/archive/demo-correctness/records/claims-sweep.md`.
- The reference notes in `plans/archive/demo-correctness/reference/` that an issue names.
- `docs/spec/CHANGELOG.md`: the entry of revision 4.

## Change

- The rule of direction: change the specification when an issue shows a real defect of its text, a regulation source, or an institution decision. Never change it only to match what the code does. Code that differs from the specification with none of these reasons is a code defect: write it in `plans/archive/demo-correctness/records/code-defects.md` and repair it here if the repair is small.
- Apply each open issue, or reject it with the reason, or defer it with the reason.
- Write `plans/archive/demo-correctness/records/owner-to-decide.md`: each issue that stays deferred because the owner or counsel must decide, in plain words: what the question is, why it matters, the options and the working reading that the product uses now. A reader with no other file must understand each row.
- Make `docs/spec/deferred.csv` true: each row is a requirement that the product does not build.
- Finish the entry of revision 4 in `docs/spec/CHANGELOG.md`. Update the section "What changed in this version" and the closing counts of the specification.
- Keep the catalog equal to sections 3 and 4.
- Do not copy the specification to the gist. Step `o01-gist` does that.

## Done when

- No issue is `open`. Each closed issue has a `## Resolution` section.
- Each ID of the specification has code and a test, or a row in `deferred.csv`.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- On December 12, 2026, the [revision review checks](../records/z01-review.md) found no open issue. The [owner and counsel record](../records/owner-to-decide.md) lists 42 deferred items. Three prior deferrals had direct implementation evidence and were applied. The strict traces passed for 218 coverage IDs and 240 numbered requirements, with 27 requirements deferred.
- The [code and evidence follow-ups](../records/code-defects.md) record the unsupported paths that need a later change. The publication step needs the exact reviewed revision and the deferred issue record.
- On December 12, 2026, the driver ran the gate above on `c7b0e3e`. All 4,947 tests and 23 subtests passed. The catalog, parameters, issue, data dictionary, context, trace, scope and secret checks passed. The driver merged the revision at `06ab4f6`.

## Resume notes

(none)
