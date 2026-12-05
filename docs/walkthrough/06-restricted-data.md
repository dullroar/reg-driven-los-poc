# Restricted data: monitoring information (MI-2)

This page follows one kind of data that the system keeps apart: monitoring information. After this page you can say why the data is apart. You can find the five places in the code that keep it apart. You can also find the test that proves a refused read is logged and shows no value.

Read page 01 (the fact pattern) first. This page uses the catalog and the fact store from that page.

## The thread

1. **The requirement (MI-2, Part II, section 3.8).**
The specification holds monitoring information (ethnicity, race, sex, marital status, age) in a separate store. The reason is that a decision about credit must not use these values. The specification rule MI-2 has the class **[E]** (enforced by the system). It has two parts: no underwriting, pricing or decision rule, screen or report reads the store, and only compliance roles read it, with a log of each read.

Source: `docs/spec/regulation-driven-loan-origination-requirements.md`

```markdown
- **MI-1 (M).** Whether to request is decided by AR-07 and AR-08, never by staff discretion.
- **MI-2 (E).** No underwriting, pricing or decision rule, screen or report may read this store. Read access is limited to compliance reporting roles, and every read is logged. Supports 127.
```

The role name `compliance` is a working choice of this proof of concept. The specification says "compliance reporting roles".

2. **The catalog marks the entity as restricted (MI-2).**
One column of the catalog decides the rest. The entity `monitoring_information` has `Y` in the column `restricted`. The code reads this column in each place below. No place has its own list of restricted entities.

Source: `data/reference/entities.csv`

```csv
entity,parents,spec_section,restricted,description
party,,3.1,N,"A person or an entity. One row for each real-world party across all applications."
address,party_id,3.1,N,"A typed address of a party."
```

The header shows the column. The row for the restricted entity is in the same file, in the section 3.8 group:

Source: `data/reference/entities.csv`

```csv
monitoring_information,application_id party_id,3.8,Y,"Voluntary monitoring information. It is in a restricted store and no decision rule reads it."
flood_determination,collateral_id,3.12,N,"The standard flood hazard determination of a collateral."
insurance_policy,collateral_id,3.12,N,"A flood insurance policy on a collateral."
```

3. **The fact store refuses a read (MI-2).**
Each method of the fact store (`get`, `current`, `history` and `set`) calls one check first. Code that does not say `restricted_ok=True` gets `RestrictedError`. Only the monitoring module sets that flag.

Source: `src/los/facts.py`

```python
    def _check_entity(self, entity: str, restricted_ok: bool) -> None:
        try:
            definition = self.catalog.entity(entity)
        except KeyError:
            raise FactError(f"The entity '{entity}' does not exist.") from None
        if definition.restricted and not restricted_ok:
            raise RestrictedError(f"The entity '{entity}' holds restricted data.")
```

4. **The rules cannot read it (MI-2).**
A rule reads facts only through its source. The database source checks the catalog on each read, on facts and on parent and child links. A rule that tries to read the entity gets `RestrictedError`. So no determination can depend on monitoring information.

Source: `src/los/rules/sources.py`

```python
    def _check(self, entity: str) -> None:
        if self.catalog.entity(entity).restricted:
            raise RestrictedError(f"The entity '{entity}' holds restricted data. No rule reads it (MI-2).")

    def fact(self, entity: str, entity_id: str, attribute: str) -> tuple[Any, str] | None:
        self._check(entity)
        found = self.facts.get(entity, entity_id, attribute)
        return (found.value, str(found.fact_id)) if found else None
```

The same rule applies to the database views. The function `view_entities` in `src/los/db/views.py` leaves out each restricted entity, so no view of it exists for a report or a screen.

5. **The one allowed read: compliance, with a log (MI-2, requirement 127).**
The operation `monitoring.get` has no role in its decorator, on purpose. If a role check came first, a refused call would leave no log row. So the store decides. It writes the log row first. It then raises `RestrictedError` for a user without the role `compliance`. The route turns the error into a 403 response with no value.

Source: `src/los/monitoring.py`

```python
    roles = tuple(user_roles)
    if READ_ROLE not in roles:
        _log(
            rt,
            action="read",
            application_id=application_id,
            party_id=party_id,
            by=by,
            user_roles=roles,
            allowed=False,
            reason=f"the role '{READ_ROLE}' is required",
        )
        raise RestrictedError(
            f"Only the role '{READ_ROLE}' reads monitoring information. The attempt is logged.", spec_ids=("MI-2",)
        )
```

A call that is allowed writes a row too, with `allowed=True`. Then the store reads the values with `restricted_ok=True`.

6. **The tests prove the refusal, the log and the read (MI-2).**
One test records a value, reads it as an underwriter, and reads it as compliance. It checks the status code, that the value is not in the text of the refusal, and the access log after each step.

Source: `tests/api/test_monitoring.py`

```python
    refused = api.get(APP, UNDERWRITER, party_id=PARTY)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "restricted"
    assert "female" not in refused.text
    assert "married" not in refused.text

    log = api.get(f"{APP}/access-log", COMPLIANCE).json()["items"]
    attempts = [row for row in log if row["action"] == "read"]
    assert [(row["user_id"], row["allowed"]) for row in attempts] == [(UNDERWRITER, False)]
    count = len(log)
```

A second test proves that a rule cannot read the entity:

Source: `tests/rules/test_sources.py`

```python
@pytest.mark.spec("MI-2")
def test_a_restricted_entity_cannot_be_read(source):
    with pytest.raises(RestrictedError):
        source.fact("monitoring_information", "M1", "voluntary_notice_given_at")
    with pytest.raises(RestrictedError):
        source.children("application", "A1", "monitoring_information")
    with pytest.raises(RestrictedError):
        source.parent("monitoring_information", "M1", "application")
```

## What the proof of concept does not do

The system does not encrypt the store. The restriction is in the code, not in the database. A person with direct access to the database file can read the values. The role `compliance` is one role in a demonstration user list, and the proof of concept has no real sign-in. No lawyer reviewed the rule MI-2.

## Exercise

Open `data/reference/entities.csv`. Change `Y` to `N` in the row of `monitoring_information`. Run `python3 scripts/dev.py test tests/rules/test_sources.py tests/api/test_monitoring.py`.

Predict the result before you run it. The test `test_a_restricted_entity_cannot_be_read` fails, because the source no longer raises `RestrictedError`. The test of the refused read in `tests/api/test_monitoring.py` can also fail, because the entity now has a view and a route. Other tests of the catalog may fail too. Read each failure and name the code path that stopped refusing.

Then undo the change. Ask yourself: which single column decided all of these results?
