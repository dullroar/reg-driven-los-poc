# Agent contract

This repository is `reg-driven-los-poc`. It is a proof of concept of a loan origination system (LOS) for a Farm Credit System direct lender.
The data model, the rules, the workflow and the screens come from one regulation-driven specification, which is in `docs/spec/`.

## Standing rules

1. **No private data in tracked files.** Do not put PII, secrets, keys, tokens, passwords, personal paths or private host names in a file that Git tracks, because the repository can become public and its history keeps deleted text. This includes memory, plans, docs, logs and examples. Use placeholders. Keep working files outside the repository (see `~/repo-work` below).
2. **Start all work on a branch.** Do not commit to `main` directly, because a change reaches `main` only through a PR whose checks pass. This applies in a Git worktree too. A worktree does not replace a branch: create the branch first, or create the worktree with a new branch (`git worktree add -b <branch> <path>`).
3. **Write documents in Simplified Technical English** (ASD-STE100), or close to it. Use short sentences, one idea in each, active voice, simple words and consistent terms. The readers are technical and worldwide. Many do not read English as a first language. This rule applies to all Markdown and other English text.
4. **Do not push, publish or force-push** without authorization from the user, because other people can see a push and you cannot fully undo it. When the user says "PR it" or runs `/prit`, that is authorization to push the current branch, open a PR, merge it and delete the merged branch. See `docs/prit.md`. It does not cover other branches or force-push.
5. **Do not weaken the controls.** They are the evidence that a change is safe, so a weaker control hides the problem. You may run the local checks at any time. CI runs them in all cases. Do not change or disable the controls, the pin (`scripts/controls-requirements.txt`), `controls.toml` or the workflows to make an unrelated task pass. The driver checks the gate and `touches` of each step. A change to the gate or a file outside `touches` fails the step. For routing, see `docs/routing.md`.
6. User instructions come first. If sources conflict, use this order: user, this file, the named plan, `docs/`, `memory/`, code and tests, old notes.

## Context

`memory/`, `plans/` and `scripts/` each have a generated `AGENTS.md` index. Its header holds the rules of that folder. `docs/` is for humans and has an index that you edit by hand: `docs/README.md`.

1. Read `memory/AGENTS.md`, `plans/AGENTS.md` and `scripts/AGENTS.md`.
2. Open only the files whose "Read me when" or "Run me when" line matches your task.
3. Stop when you know the decision, the files, the limits and how to verify.

A memory file starts with this front matter. The index is built from it.

```yaml
---
gist: "Read me when: <the situation in which an agent needs this file>"
---
```

### Plan rules

- A step file has front matter: `id`, `status`, `depends_on`, `touches`, `lane`, `gate`. A step is done only when its `evidence` is recorded.
- Give each step its own worktree and branch where steps can run in parallel.

### Generated indexes

Run `python3 scripts/build_indexes.py` after any change to a memory, a plan or a script.
CI uses the pinned `context.index-freshness` control to reject stale indexes.
Run `python3 scripts/check_context.py` for the context checks.
See [test-levels.toml](./test-levels.toml) for the full local gate.

## This project

The shared release directory is `suite_data/contracts/directory.json`: 18
entries and a separate policy auditor. It is distinct from the legacy LOS
dashboard groups. Start reader setup at `GETTING_STARTED.md`; see
`docs/rdd-demo-assumptions.md` for scoped synthetic evidence and release limits.

### Tools

- Run every project tool through `python3 scripts/dev.py`: `check` (lint and all tests), `test [paths]`, `fmt`, `lint`, `los [args]`, `run -- <command>`. The script calls `uv` with the locked dependencies. Do not call `uv`, `pip` or `pytest` directly. Do not change `pyproject.toml` or `uv.lock`: a new dependency is an operator action.
- Python 3.12. `Decimal` for money, rates and ratios, never `float`. Ruff formats and lints, with a line length of 120.

### Layout

| Path | Purpose |
| --- | --- |
| `docs/spec/` | The specification, the record of its copy to the gist, the issue files and the list of deferred IDs. |
| `docs/institution/` | The working answers to the questions that the specification leaves to the institution. |
| `data/reference/` | The catalog, the parameters, the calendars and the rule tables, as CSV. |
| `data/seed/` | The demonstration scenarios, as CSV. |
| `src/los/` | The product. The layers and their import rules are in the design of the plan (`architecture.md`). `operations/` is the one way in; `api/` and `web/` are clients of it. |
| `tests/` | The tests. Each test that proves a specification ID carries `pytest.mark.spec("<ID>")`. |
| `tools/` | Tools for the operator and the plan driver: `batch_wave.py` sends draft work to a batch API. |
| `test-cases/` | The system test through the HTTP API: plan, cases, synthetic data, results. Run it again after each fix; see `test-cases/README.md`. |

### The product works with no screens

- Each thing that a client can do is one operation: a function in `src/los/operations/` with `@operation`. The HTTP API (`src/los/api/`) gives one route to each operation. The screens (`src/los/web/`) call operations and import nothing else from the product.
- A screen that needs new data or a new act gets a new operation first, with a test in `tests/api/` that uses no screen. `python3 scripts/check_api_parity.py` proves the rule; do not go around it.

### The specification decides

- `docs/spec/regulation-driven-loan-origination-requirements.md` says what the product must do. Read only the sections that your task names; the file is large.
- Code that carries out a specification ID names it: `@implements("AR-05")` on the function, a `spec_id` cell in a CSV row, `pytest.mark.spec("AR-05")` on the test. `python3 scripts/trace.py coverage` shows what is missing.
- If the specification is wrong, silent or unclear, write an issue file in `docs/spec/issues/` and build the more restrictive reading. Do not edit the specification in a step that does not name it in `touches`.
- The specification is also a public gist. Only the operator copies it: `python3 scripts/spec_sync.py push`. `python3 scripts/spec_sync.py check` fails when the file changed after the last copy.
- Nothing in this repository is legal advice. No lawyer reviewed the specification or the institution decisions.

## Validation

Run the smallest check that proves your change. For any change to Markdown, memory, plans or scripts, run `python3 scripts/check_context.py`.
