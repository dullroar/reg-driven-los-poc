---
id: s01-spec
status: done
depends_on: [o00-setup]
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/CHANGELOG.md
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/institution
  - data/reference
  - tests
  - docs/data-dictionary.md
  - docs/glossary.md
  - plans/archive/demo-correctness/records
lane: none
gate: python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_issues.py && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T18:38:55Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Correct the rule text and the claims the demo makes

## Read first

- `plans/archive/demo-correctness/plan.md`: the review baseline and each finding.
- `plans/archive/demo-correctness/reference/consumer-rule-corrections.md` and `plans/archive/demo-correctness/reference/fca-duties-flood-territory-rights.md`: the text of each regulation that the findings name. You have no web access. These two notes are your source. Record the paragraph and the source address from them.
- `plans/archive/role-pilot/reference/reg-v-1022-72-74.txt`: the text of 12 CFR 1022.72 to 1022.74.
- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-1.

## Change

Use the review in plan.md. Check the effective text for the date of each case. Record the paragraph, source URL, effective date or edition, demo fact, expected result and current evidence. Amend AR-08, DL-32, DL-14/14a, AR-16, AR-17/18 and section 7.5 where the source or the scope label is wrong. § 1022.74(f) has prerequisites. A missing score alone does not qualify. Distinguish § 1022.74(b) adverse action from withdrawal without a grant. An institutional zero-day target is a policy warning, not a finding that federal law was violated. Retain the unresolved facts and the recorded owner decisions beside the correction.

## Added by the owner decisions of 2026-12-09

- Decision D-1: requirements 077 and 177 are marked `done` in `docs/traceability.md`, and each has only a catalog row as evidence. Record both in the source review. Say that step `t04-tolerance` builds the calculation of 077, and that step `a01-spec-decisions` records 177 as not built.
- A note of the reference folder can disagree with a finding of `plan.md`. Then the regulation text in the note decides. Record the difference in the source review.
- Write this revision as revision 4 in `docs/spec/CHANGELOG.md`. The later specification steps of this plan add to the same entry.
- If section 3 or 4 of the specification changes, `python3 scripts/check_catalog.py` demands the same change in the catalog files. Make it in your own files `data/reference/attributes.d/s01-spec.csv` and `data/reference/code_sets.d/s01-spec.csv`.

## Done when

Each of the findings below has a named test case and an expected result. The source record identifies gaps that need a policy decision. No product code and no gist changes in this step. A catalog file changes only when section 3 or 4 of the specification changes.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

- Use the [source audit for this step](../records/s01-source-audit.md) where a summary in a reference note conflicts with the primary text. Record what is verified and what remains open.
