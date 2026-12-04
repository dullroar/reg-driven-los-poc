---
id: b00-wave-rules
status: done
depends_on: [a01-catalog, a03-institution, a09-rules-base]
touches:
  - plans/los-poc/drafts/rules/**
lane: none
gate: python3 tools/batch_wave.py check --wave plans/los-poc/waves/rules.json
agent: script
run: python3 scripts/dev.py run -- python tools/batch_wave.py run --wave plans/los-poc/waves/rules.json
claimed_by: script cli-default
claimed_at: "2026-12-04T17:54:31Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Get batch drafts of the 17 remaining rules and their tests

This step sends one request for each rule module and one for each rule test file to the Message Batches API, at half price. The drafts land in `plans/los-poc/drafts/rules/`. A script does this step; no agent is needed. The wave never blocks the plan: with no API key, or a cost over the cap, or a vendor error, the record says `no-draft` for each unit and the rule steps use an agent.

## Read first

- `tools/batch_wave.py` (the docstring).
- `plans/los-poc/waves/rules.json` and `plans/los-poc/waves/rules-instructions.md`.

## Change

- The driver runs: `python3 scripts/dev.py run -- python tools/batch_wave.py run --wave plans/los-poc/waves/rules.json`.
- If you are an agent and you see this step: run the same command. If it fails because the sandbox has no network or no key, do not write drafts by hand. Stop as blocked; the operator runs the command.
- The command is safe to run again. It continues a submitted batch from `drafts/rules/batch.json`, and it does nothing when `record.json` exists.

## Do not change

- The manifest and the instruction file.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `plans/los-poc/drafts/rules/record.json` names each unit of the manifest as `drafted` or `no-draft`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
