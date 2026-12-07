# The specification folder

This folder holds the specification of the product and the record of how it changes.

## The three parts

| Path | What it is |
| --- | --- |
| `regulation-driven-loan-origination-requirements.md` | The specification. It says what the product must do. It is also a public gist. |
| `gist-sync.json` | The record of the last copy of the specification to the gist. Only the operator changes it. |
| `issues/` | One file for each gap, contradiction or unclear place that a step found in the specification. |

`CHANGELOG.md` lists each revision of the specification, newest first.

## How issues work

1. A step that finds a problem in the specification writes an issue file in `issues/`. The step builds the more restrictive reading and does not edit the specification.
2. The file is named `<step>-<topic>.md`. It starts with front matter: `id` (the file name without `.md`), `spec_ids`, `kind` and `status`.
3. `kind` is one of `gap`, `contradiction`, `error`, `unclear`, `improvement`.
4. `status` starts as `open`. An editor step closes it with one of these values:
   - `applied`: the specification changed.
   - `rejected`: the specification is right. The resolution says why.
   - `deferred`: the problem is real, but this project does not solve it. The resolution says who must.
5. A closed issue has a section `## Resolution` that says what changed and where.
6. Nobody deletes an issue file.
7. `python3 scripts/check_issues.py --closed` fails if an issue is still open or has no resolution.

## How the gist copy stays equal

The specification file is the source. The gist is a copy.

- Only the operator copies it: `python3 scripts/spec_sync.py push`.
- `python3 scripts/spec_sync.py check` fails when the file changed after the last copy.
- After a revision, the file differs from the copy. The operator pushes it and `gist-sync.json` records the new state.

## Rules for an edit

- Do not add, remove or renumber an ID, unless the code and a test for the new ID exist and carry its marker.
- Keep the marks **[V]** (checked against the text), **[U]** (not checked) and **[P]** (a policy value of the institution).
- A working answer of the proof of concept says "adopted for the proof of concept; counsel to confirm".
- Nothing here is legal advice.
