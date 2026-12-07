---
id: f00-wave-review
status: done
depends_on: [e08-traceability, d04-web-compliance-panels, d05-web-decision-closing, d06-web-admin, h09-headless-scenario]
touches:
  - plans/los-poc/drafts/review/**
lane: none
gate: python3 tools/batch_wave.py check --wave plans/los-poc/waves/review.json
agent: script
run: python3 scripts/dev.py run -- python tools/batch_wave.py run --wave plans/los-poc/waves/review.json
claimed_by: script cli-default
claimed_at: "2026-12-04T23:32:31Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Get batch reviews of the code against the specification

A second reader finds what the author can not see. This step sends one review request for each of seven areas to the Message Batches API. Each request gets the specification and the code of the area, and returns a list of findings: places where the code does not do what the specification says. A script does this step. With no draft, the review steps do the review themselves.

## Read first

- `tools/batch_wave.py` (the docstring).
- `plans/los-poc/waves/review.json` and `plans/los-poc/waves/review-instructions.md`.

## Change

- The driver runs: `python3 scripts/dev.py run -- python tools/batch_wave.py run --wave plans/los-poc/waves/review.json`.
- If you are an agent and you see this step: run the same command. If it fails because the sandbox has no network or no key, stop as blocked; the operator runs the command.

## Do not change

- The manifest and the instruction file.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `plans/los-poc/drafts/review/record.json` names each unit of the manifest as `drafted` or `no-draft`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
