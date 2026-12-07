---
id: e00-wave-acceptance
status: done
depends_on: [e01-seed-consumer, e02-seed-agricultural]
touches:
  - plans/los-poc/drafts/acceptance/**
lane: none
gate: python3 tools/batch_wave.py check --wave plans/los-poc/waves/acceptance.json
agent: script
run: python3 scripts/dev.py run -- python tools/batch_wave.py run --wave plans/los-poc/waves/acceptance.json
claimed_by: script cli-default
claimed_at: "2026-12-04T22:48:21Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Get batch drafts of the 22 acceptance tests

This step sends one request for each acceptance test of specification section 11 to the Message Batches API. Each request gets the specification, the service code and the scenario data. The drafts land in `plans/los-poc/drafts/acceptance/`. A script does this step. The wave never blocks the plan: with no API key, or a cost over the cap, or a vendor error, the record says `no-draft` and the acceptance steps use an agent.

## Read first

- `tools/batch_wave.py` (the docstring).
- `plans/los-poc/waves/acceptance.json` and `plans/los-poc/waves/acceptance-instructions.md`.

## Change

- The driver runs: `python3 scripts/dev.py run -- python tools/batch_wave.py run --wave plans/los-poc/waves/acceptance.json`.
- If you are an agent and you see this step: run the same command. If it fails because the sandbox has no network or no key, do not write drafts by hand. Stop as blocked; the operator runs the command.

## Do not change

- The manifest and the instruction file.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `plans/los-poc/drafts/acceptance/record.json` names each unit of the manifest as `drafted` or `no-draft`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
