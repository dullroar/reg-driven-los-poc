---
id: s06-party-relationship-operation
status: pending
depends_on: []
touches:
  - src/los/operations/relationships.py
  - src/los/services/relationships.py
  - tests/api/test_relationships.py
  - tests/services/test_relationships.py
  - docs/api.md
lane: api
gate: python3 scripts/dev.py test tests/api/test_relationships.py tests/services/test_relationships.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Add an operation that records a relationship between two parties

## The finding (SYS-D06, medium)

`party_relationship` has two parents (`from_party_id`, `to_party_id`), so `applications.add_child` refuses it ("party_relationship is not a child entity of party"), and no other operation makes one. The ownership look-through of AR-14, the attribution of AR-15 (AT-13) and the control tests can get their data only from the seed files. Case HP-02 found it: an officer can not record that Karl and Brenda Hartwig own Hartwig Prairie Grain, LLC.

## Read first

- Specification section 3.2 (party relationship; requirements 006, 044, 098) and AR-14, AR-15.
- `data/reference/entities.csv` and the `party_relationship` rows of `data/reference/attributes.csv`.
- `src/los/operations/applications.py`, function of `applications.add_child` (the pattern: a service makes the row, then records the first facts with their source).
- `docs/api.md` and `plans/los-poc/architecture.md` section 13 (one operation, one route, one API test).

## Change

- Write tests first, in `tests/api/test_relationships.py` with `pytest.mark.operation(...)`: a loan officer records `owns` from an owner to an entity with `ownership_pct`, `voting_pct` and `material_influence`; the facts carry the source; AR-14 and AR-15 then read the relationship (for example AT-13: 30 percent of voting stock and a control condition attribute B's loans to A). Also: an unknown party gives 404; the same party at both ends gives 422; a role that is not `loan_officer` gives 403; an unknown relationship type gives 422.
- Add the operation `parties.add_relationship`, `POST /parties/{party_id}/relationships`, role `loan_officer`, body `to_party_id`: Id, `values`: Object, `source`: Code?. It calls a new service function in `src/los/services/relationships.py`. A change of the facts later uses `facts.record` as for any entity.
- Run `python3 scripts/check_api_parity.py table` and put the table in `docs/api.md`.

## Do not change

- The screens. An operation that no screen uses is allowed.
- The specification. Files outside `touches`. The `gate` command.

## Done when

- An API client can record each relationship type of the code set, and the rules read it.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
