---
id: t09-entry-forms
status: done
depends_on: [d02-credit-report-screens, t08-screens-reports-admin, d04-scorecard]
touches:
  - data/reference/form_groups.csv
  - src/los/catalog.py
  - src/los/operations/catalog.py
  - src/los/web/forms.py
  - src/los/web/templates/forms
  - src/los/web/templates/applications/form.html
  - src/los/web/routes/applications.py
  - src/los/web/routes/facts.py
  - tests/api/test_catalog.py
  - tests/test_catalog.py
  - tests/web/test_forms.py
  - tests/web/test_applications.py
  - data/reference/system_tables.d/t09-entry-forms.csv
  - tests/api/operation_roles.d/t09-entry-forms.csv
lane: app-screens
gate: python3 scripts/dev.py test tests/web tests/api tests/test_catalog.py && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_api_parity.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T12:25:53Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Show on an entry form the fields that the user needs now, and put the other fields in a second part

## The finding (F-14, medium)

Read `plans/archive/role-pilot/reference/findings.md`, row F-14. The form "Add a party" has 52 fields. The form "Add a credit request" has 66 fields, with the approved amount, the commitment amount, the note amount and an ID that the user types. A customer service representative cannot see which fields the work needs.

This step is useful and not necessary (decision D-8).

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`.
- `src/los/catalog.py` and `src/los/operations/catalog.py` (`catalog.entity`): what the form reads.
- `src/los/web/forms.py`, `src/los/web/templates/forms/`, and the routes of `src/los/web/routes/applications.py` that make the groups of a form.
- Specification section 0.2 (the obligation classes) and section 3 for the entities `party`, `credit_request` and `collateral`.

## Change

- Write the tests first.
- Add `data/reference/form_groups.csv` with the columns `entity,attribute,group`. The group is `first` (asked when the row is made), `later` (asked at a later stage) or `system` (the product sets it; a form never asks for it). An attribute with no row is `later`.
- Fill the file for `party`, `application_party`, `credit_request`, `purpose_allocation`, `collateral` and `collateral_link`. Use the specification: an attribute that a rule needs for its first run is `first`. The amounts of the approval, the commitment and the note are `later`. An ID is `system`: the product makes it.
- `catalog.entity` gives the group of each attribute.
- An entry form shows the `first` fields. A part "More fields" that opens holds the `later` fields. A `system` field does not show. The obligation class shows in words beside the field.
- No value is lost: a `later` field that has a value shows its value when the part opens, and a post with errors keeps each value.
- The product makes the ID of a new party and of a new credit request. If an operation needs a change for that, write the need under "Resume notes" and keep the field in the part "More fields".

## Do not change

- Which attributes exist. What a rule reads. Files outside `touches`. The `gate` command.

## Done when

- The form "Add a party" and the form "Add a credit request" each show 15 fields or fewer before the part "More fields" opens.
- The system test passes.
- The gate passes.

## Record

Date: 2026-12-08.

Results of the gate:

- `python3 scripts/dev.py check`: lint passes; 3042 tests pass. This run includes `tests/web`, `tests/api` and `tests/test_catalog.py`.
- `python3 scripts/dev.py test tests/web tests/test_catalog.py tests/api/test_catalog.py`: passes.
- `python3 scripts/check_catalog.py`, `check_parameters.py`, `check_api_parity.py`: 0 problems.
- `python3 test-cases/run.py`: 23 of 23 cases pass.
- The part `dev.py test tests/web tests/api tests/test_catalog.py` did not run alone to its end. It exceeded the time limit of one command. The full check covers the same tests.

Decisions that later steps need:

- `data/reference/form_groups.csv` gives the group of each attribute. `catalog.entity` gives it as `group`.
- "Add a party" and "Add a credit request" each show 15 fields before "More fields". The count includes "Source of the values". Do not add a `first` field to `party`, `application_party`, `credit_request` or `purpose_allocation` without removing one.
- The part is a closed `<details>` with the summary "More fields". It opens when one of its fields has a value or an error. A job aid walk must open it before it fills a `later` field.
- The three purpose rows show their `first` fields before "More fields".
- A form of an entity with no `first` attribute (for example an address) shows each field, as before.
- The edit page of the facts uses the same groups. It shows the obligation class in words.
- `system` is only for the ID that the product makes: `party_id`, `credit_request_id`, `collateral_id`. The operations already make these IDs, so no operation changed.
- `signing_authority_evidence` and `property_improved_or_acquired` are IDs that a person selects. They stay `later`, so that a person can record them on the edit page.
- "Add a party" no longer shows `signing_authority_evidence` and `required_by_creditor`. `applications.add_party` did not store them, so a typed value was lost. Record them on the edit page of the party on the application.
- `templates/applications/macros.html` is not in `touches`. It shows no obligation class beside a yes or no field. The route puts the class in the label of such a field.
- The docstring of `catalog.entity` changed. Step `v02-sync-and-walk` must make `docs/openapi.json` and `docs/api.md` current.

## Resume notes

(none)
