---
id: 23-readers
status: done
depends_on: [22-story]
touches:
  - README.md
  - GETTING_STARTED.md
  - docs/README.md
  - docs/architecture.md
  - docs/what-this-proves.md
  - docs/regulatory-reporting.md
  - docs/extending.md
  - docs/institution/rdd-decisions.md
  - docs/traceability.md
  - docs/walkthrough/**
  - docs/spec/README.md
  - AGENTS.md
  - CLAUDE.md
  - memory/**
  - scripts/AGENTS.md
  - scripts/check_docs.py
  - scripts/trace.py
  - tests/tools/test_check_docs.py
  - tests/tools/test_trace.py
  - tests/tools/test_reader_contract.py
  - tests/tools/test_rdd_crosswalk.py
lane: none
gate: python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_exec_brief.py && python3 scripts/dev.py test tests/tools/test_check_docs.py tests/tools/test_reader_contract.py && python3 scripts/build_indexes.py --check && python3 scripts/check_context.py
requirements: [R4]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T14:57:15Z"
evidence: gate passed 2026-12-16 at tree 1a08a2b03bc2 (driver-verified)
---

# Separate WHY from setup and refresh agent context

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Write a plain WHY and full linked directory, tour, synthetic-data limits and direct overview, deck, foundation and Compliance links. Move commands, uv, local and paired launch, configuration promotion, clocks, opt-out, offline fallback, diagnosis and reset warning into GETTING_STARTED. Show the request and response in a small Mermaid sequence diagram. Explain 15 vs 18 plus policy auditor and draft reports. Migrate the existing check_docs.py quick-start and headless requirements to GETTING_STARTED with equal or stronger tests. Keep MIT, legal warning, links and architecture checks. Refresh the trace matrix with scripts/trace.py matrix, fix stale numeric range descriptions and preserve example excerpts. Review manual indexes, agent contract, both memories and CLAUDE forwarding. Regenerate indexes. Use the canonical 18-entry list, plus the separate auditor policy. Align AGENTS, memory, indexes, current docs and any counts with the checked release. Distinguish legacy group counts, known limitations, policy decisions and actual tests. Link the current issue and policy evidence. Preserve dated historical records.

Point the institution decision guide to the release's decision record. Keep the
interpretation tests checking the same 63 seed identities and step owners after
the plan moves to the archive. Use the frozen issue inventory and recognize the
active and archived locations for step ownership evidence.

## Acceptance

Check the entire directory, setup commands and links. A dropped required command, wrong citation, missing direct deck link, stale count, private path or bad index fails. Validate a fresh local setup with the new guide. Keep earlier job aids and walkthroughs usable.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The reader, walkthrough, executive and context checks passed. A clean
local export installed its locked dependencies from the offline cache
and prepared a synthetic database. The repository index links the
[setup guide](../../../../GETTING_STARTED.md), the executive artifacts and
the released directory. Existing protected reader tests still expect
setup commands in README and source references under the active plan
path. The commands remain reachable in both guides, and the plan
remains active.

### Resolution directives · 2026-12-16

Apply Section 7.3 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- Regenerate `docs/traceability.md` using `python3 scripts/trace.py matrix` to fix the 4 stale rows (`AR-05`, `AR-20`, `AR-21`, `AR-22`) reported by `python3 scripts/check_docs.py reader`.
- Refresh the 5 stale source excerpts reported by `python3 scripts/check_docs.py walkthrough`: `docs/walkthrough/03-a-deadline-dl01.md` (`src/los/calendars.py` and `src/los/deadlines/engine.py`), `docs/walkthrough/04-a-gate-g05.md` (`src/los/workflow/gates/g05_g07.py`), `docs/walkthrough/05-a-notice-n01.md` (`src/los/notices/render.py`), and `docs/walkthrough/07-a-change-in-the-law.md` (`src/los/rules/ar05_hpml.py`).
- Make `tests/tools/test_rdd_crosswalk.py` archive-safe by reading `suite_data/inventory/issues.csv` and recognizing both `plans/rdd-origination/steps` and `plans/archive/rdd-origination/steps` (preserving all 63 seed and step-owner checks).
- Preserve existing protected checks in `tests/tools/test_check_docs.py` and `tests/tools/test_reader_contract.py` (keeping quick-start commands reachable where protected tests require them while keeping full setup in `GETTING_STARTED.md`). Rebuild indexes (`python3 scripts/build_indexes.py`), run the unchanged header gate, and mark `23-readers` `done`.

## Closure evidence

The unchanged reader gate passed. The generated matrix and five excerpts match the current code. All 12 protected reader tests passed. Three additional crosswalk tests passed in each of the active and simulated archived layouts.
