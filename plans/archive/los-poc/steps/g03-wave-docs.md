---
id: g03-wave-docs
status: done
depends_on: [g01-spec-revision-2]
touches:
  - plans/los-poc/drafts/docs/**
lane: none
gate: python3 tools/batch_wave.py check --wave plans/los-poc/waves/docs.json
agent: script
run: python3 scripts/dev.py run -- python tools/batch_wave.py run --wave plans/los-poc/waves/docs.json
claimed_by: script cli-default
claimed_at: "2026-12-05T01:28:42Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Get batch drafts of the walkthrough pages

The walkthrough pages teach how a regulation becomes code, one thread at a time. This step asks the Message Batches API for a draft of each page, with the specification and the code as context. A script does this step.

## Read first

- `tools/batch_wave.py` (the docstring).
- `plans/los-poc/waves/docs.json` and `plans/los-poc/waves/docs-instructions.md`.

## Change

- The driver runs: `python3 scripts/dev.py run -- python tools/batch_wave.py run --wave plans/los-poc/waves/docs.json`.
- If you are an agent and you see this step: run the same command. If it fails because the sandbox has no network or no key, stop as blocked; the operator runs the command.

## Do not change

- The manifest and the instruction file.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `plans/los-poc/drafts/docs/record.json` names each unit of the manifest as `drafted` or `no-draft`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
