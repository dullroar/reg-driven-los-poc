---
id: b17-ar17-fcra-adverse-action
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar17_fcra_adverse_action.py
  - tests/rules/test_ar17.py
  - data/reference/attributes.d/b17-ar17-fcra-adverse-action.csv
  - data/reference/parameters/b17-ar17-fcra-adverse-action.csv
  - docs/spec/issues/b17-ar17-fcra-adverse-action-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-17 && python3 scripts/check_rule_reads.py src/los/rules/ar17_fcra_adverse_action.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b17-ar17-fcra-adverse-action && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:56:06Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-17: FCRA adverse action content

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-17; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-17.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar17_fcra_adverse_action.py`: the function `fcra_adverse_action(ctx, application_id)` with `@rule("AR-17", subject="application", depends_on=())` and `@implements("AR-17", "171", "172", "173")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `content_required`, `not_required`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `credit_report_ids` (sorted list of the reports used in the decision); `party_ids` (sorted list); `score_disclosure_ids` (sorted list of `credit_score` IDs of those reports). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): each `application_party` and its party; the `credit_report` children of the party: `used_in_decision`; the `credit_score` children of a used report.
- Logic: `content_required` when one or more credit reports of a party of the application have `used_in_decision` true. The notice step prints the agency, the statement that the agency did not decide, the right to a free report within 60 days, the right to dispute, and each score with its factors, range, date and source.
- Logic: `not_required` when the parties have no report, or no report was used. A report whose `used_in_decision` fact is absent gives `indeterminate`.
- Logic: The rule runs for every application. Gate G-04 uses it only when the action is adverse. The paragraph is 15 U.S.C. 1681m(a); the specification marks this rule **[U]** (unverified): repeat that mark in the module docstring.
- `Result.cites`: 15 U.S.C. 1681m(a). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar17.py`: `pytestmark = pytest.mark.spec("AR-17")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-17", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) One used report with two scores. (2) A report that was pulled and not used. (3) No report. (4) Two parties, one used report: only that party is listed. (5) `used_in_decision` absent: indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b17-ar17-fcra-adverse-action.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b17-ar17-fcra-adverse-action-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-17` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
