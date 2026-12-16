---
id: 07a-revisions
status: done
depends_on: [07a-hpml-close]
touches:
  - src/los/operations/valuations.py
  - src/los/operations/valuation_completion.py
  - src/los/services/valuation.py
  - src/los/services/facts.py
  - src/los/web/routes/appraiser.py
  - src/los/web/templates/appraiser/item.html
  - src/los/deadlines/valuation_evidence.py
  - src/los/workflow/gates/**
  - tests/api/test_rdd_revision.py
  - tests/web/test_rdd_revision.py
  - docs/spec/issues/a16-valuation-revision-authoring.md
  - src/los/api/openapi.py
  - src/los/api/app.py
  - docs/api.md
  - docs/openapi.json
  - tests/api/test_operation_roles.py
  - tests/api/operation_roles.d/rdd-acts.csv
  - src/los/db/**
  - data/reference/system_tables.d/rdd.csv
  - docs/data-dictionary.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_rdd_revision.py tests/web/test_rdd_revision.py tests/api/test_valuations.py tests/api/test_appraiser.py tests/api/test_operation_roles.py && python3 scripts/check_api_parity.py --docs && python3 scripts/gen_data_dictionary.py --check
requirements: [R5]
claimed_by: codex cli-default
claimed_at: "2026-12-14T02:16:17Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Let the assigned appraiser issue an evidenced revision

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Implement D08 through an explicit revision act next to the existing completion on the assigned desk. Link both immutable EV-08 versions, source, reason, timestamp, actor and affected request. Reject blind overwrite, stale predecessor or identical replay as new evidence. Guard current valuation content at the shared fact writer while preserving separate authorized workflow actions. Reopen affected checks. Keep delivery, waiver, HPML and Reg B determinations separate. Require authorized independent treatment for any clerical exception. Use the operation registry, preserve all existing permissions and regenerate affected API and data dictionary files. Include populated database upgrade and replay tests for any schema changes.

## Acceptance

Prove two real versions through HTTP. Refuse wrong assignee, missing reason and racing successor. An amount change of one cent defeats a clerical claim. First-copy evidence alone leaves a material successor unresolved. Verify the original remains retrievable and the new delivery cures only the right duty.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The assigned evaluator now records an immutable sourced successor against the prior EV-08 and affected requests. Completed valuation content is guarded at the shared transactional writer. A revision resets reliance, requires independent underwriting review and reopens the version-specific copy checks. Typed successors cannot use a caller's clerical assertion; the independent clerical classification remains held. Historical unversioned completions remain readable and require review before revision.

Validation: the host diagnostic passed the initial three HTTP and web tests; the updated tests add a two-thread race, other-appraiser refusal and a submitted web revision and require a fresh host run. The offline valuation service baseline passed 11 tests; generated API and dictionary checks were refreshed. Next: run the exact gate in the header on the host, including all updated tests, before promotion. Source hashes are recorded metadata; document bytes are not ingested or authenticated.
