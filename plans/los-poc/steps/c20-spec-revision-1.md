---
id: c20-spec-revision-1
status: done
depends_on: [c13-closing, c14-reports, c15-retention, c17-services-review, a03-institution, b02-ar02-dwelling-flags, b04-ar04-trid-coverage, b05-ar05-hpml, b06-ar06-reg-b-notice-regime, b07-ar07-reg-b-appraisal-and-monitoring, b08-ar08-hmda, b09-ar09-fca-eir-disclosure, b10-ar10-eligibility-class, b11-ar11-scope-of-financing, b12-ar12-territory, b13-ar13-collateral-evaluation-type, b14-ar14-ybs, b15-ar15-lending-limit, b16-ar16-flood, b17-ar17-fcra-adverse-action, b18-ar18-risk-based-pricing, b19-ar19-hvcre, h04-api-compliance, h05-api-decision, h06-api-closing, h07-api-reports, h08-api-admin, h09-headless-scenario, d04-web-compliance-panels, d05-web-decision-closing, d06-web-admin]
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/issues/**
  - docs/spec/CHANGELOG.md
  - docs/spec/README.md
lane: integration
gate: python3 scripts/check_issues.py --closed && python3 scripts/dev.py check && python3 scripts/check_context.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T20:45:32Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Apply the open specification issues to the specification (first revision)

The build steps found gaps, contradictions and unclear places in the specification and wrote one issue file for each. This step is the editor: it changes the specification so that the next reader does not meet the same problem. The specification is the product of this project as much as the code is.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: all of it. It is long; read Part II in full and the parts of Part I that the issues name.
- Every file in `docs/spec/issues/` with `status: open`.
- `docs/institution/decisions.md`.
- `plans/los-poc/architecture.md`: section 15.

## Change

- For each open issue, decide: `applied` (you change the specification, as proposed or in a better form), `rejected` (the specification is right; say why) or `deferred` (a real problem that this project does not solve; say who must solve it). Group issues that name the same place.
- Edit the specification. Keep its style: short sentences, tables, the marks **[V]**, **[U]**, **[P]**. A working assumption of the code that no source verified stays marked **[U]**; an institution answer stays marked **[P]** with the words `adopted for the proof of concept; counsel to confirm`. Do not present an assumption as law.
- New attributes that the rules needed (`data/reference/attributes.d/*.csv`): add them to the tables of section 3 with their class and requirement ID. New parameters: add them to section 1.
- Part III: for each question that `docs/institution/decisions.md` answers, add the working answer and its source under the question. Do not delete a question.
- Do not add, remove or renumber an ID (AR, DL, G, N, IC, AT and the others, and the requirement numbers), with one exception: you may add a new ID when the code and a test for it already exist and carry its marker. `python3 scripts/trace.py coverage` must show no new `missing` ID because of your edit; compare its output before and after.
- Add a line for each change to the section `What changed in this version` of the specification, and write `docs/spec/CHANGELOG.md` (newest first: date, issue IDs, one line for each change). Write `docs/spec/README.md` if it does not exist: what the three files of the folder are, how issues work, how the gist copy is kept equal (`scripts/spec_sync.py`).
- In each issue file: set `status` to `applied`, `rejected` or `deferred` and add a section `## Resolution` with what changed and where. Never delete an issue file.
- Do not change code in this step. If an accepted change makes the code wrong, write a new issue file `docs/spec/issues/c20-spec-revision-1-<name>.md` with `kind: improvement`, `status: deferred` and a `## Resolution` that names the follow-up; list these in the record for the review steps.

## Do not change

- All code and data. `docs/spec/gist-sync.json` (the operator updates it after the copy to the gist).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `python3 scripts/check_issues.py --closed` passes: no issue is open.
- The specification still parses: `python3 scripts/trace.py ids` gives the same counts as before, plus the IDs that you added on purpose.
- The gate passes.

## Record

Gate: `python3 scripts/check_issues.py --closed && python3 scripts/dev.py check && python3 scripts/check_context.py`. Result: passed (38 issues closed, 1589 tests passed), 2026-12-04.

Deferred follow-ups for the review steps: add `preprinted_waiver_form` to the code set `document.document_type`; add a value for `institution_address` and a second administrator to the demonstration data; add `data/reference/entities.d/h05a-decision-services.csv` and fix the entity count in `tests/test_catalog.py`; write the service functions for the h05 operations.

## Resume notes

Orchestrator, 2026-12-04. Four attempts blocked here, for a cause outside the worker. The spec work was complete; the gate failed only in `check_context.py`, control `plans.graph.touch-overlap`: this step (`docs/spec/issues/**`) and the API steps `h04` to `h08` (each writes `docs/spec/issues/<step>-*.md`) were ready at the same time. The orchestrator added `h04` to `h09` and `d04` to `d06` to `depends_on` (they also write issue files and would be ready at the same time), so this step now also applies the issues that the API and screen steps write.

The work of the earlier attempts is at the tag `keep/c20-partial` (one commit: specification, `CHANGELOG.md`, `README.md` and 32 closed issue files). Start with `git cherry-pick keep/c20-partial`. Then close the issue files that the steps `h04` to `h09` and `d04` to `d06` added since (`python3 scripts/check_issues.py --closed` lists them), update the specification and `CHANGELOG.md` for them, and run the gate.
