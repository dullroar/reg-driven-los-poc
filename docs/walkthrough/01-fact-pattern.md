# One fact: from the form to the fact table, a change, the history, the view

This page follows one value through the product. The value is the legal name of a party. You start at the form and end at the view that reports read. After this page you can find where a fact is stored, how the product records its source, why a change never overwrites the old value, and which test proves each point. You can also predict which test fails when you remove one of these guards.

The rules behind this page are in the specification, `docs/spec/regulation-driven-loan-origination-requirements.md`, Part II section 0.4 ("Fact pattern"). The section has four rules, F-1 to F-4. This page covers F-1, F-2 and F-3. F-4 (re-evaluation when a fact changes) is in the page about one rule.

## The thread

1. **F-1: one table holds every value (Part II §0.4).** F-1 says: "Every collected value is stored as a fact with: `value`, `as_of_date`, `source` ..., `collected_at`, `collected_by`, `verification_status`, `supporting_document_id`." The product does not give each attribute a column in an entity table. It writes one row for each version of each value in the table `fact`. The key tables (`party`, `application` and the others) hold only the key, the parent keys and who made the row. This design keeps the source of each value next to the value. The database refuses a row with no source or no collector.

Source: `src/los/db/schema/10_facts.sql`

```sql
CREATE TABLE IF NOT EXISTS fact (
    fact_id INTEGER PRIMARY KEY,
    entity TEXT NOT NULL CHECK (entity <> ''),
    entity_id TEXT NOT NULL CHECK (entity_id <> ''),
    attribute TEXT NOT NULL CHECK (attribute <> ''),
    value TEXT NOT NULL,
    as_of_date TEXT CHECK (as_of_date IS NULL OR as_of_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    source TEXT NOT NULL CHECK (
        source IN ('applicant_stated', 'document', 'third_party', 'system_derived', 'staff_observed', 'seed')
    ),
    collected_at TEXT NOT NULL CHECK (collected_at <> ''),
    collected_by TEXT NOT NULL CHECK (collected_by <> ''),
    verification_status TEXT NOT NULL CHECK (verification_status <> ''),
    supporting_document_id TEXT REFERENCES document (id),
    superseded_at TEXT,
    changed_by TEXT,
    change_reason TEXT,
    -- F-2: a version that is superseded says who did it. A current version has no such data.
    CHECK ((superseded_at IS NULL) = (changed_by IS NULL)),
    CHECK (superseded_at IS NOT NULL OR change_reason IS NULL)
) STRICT;
```

   The column `value` is text. The text form of each value type (money with exactly 2 places, a date as `2027-03-01`, `Unknown` for a `Tri`) is in `src/los/types.py`. The specification says in §0.3 that `Unknown` "is a legal state and is never defaulted to `N`". The table stores `Unknown` as it is.

2. **The form: a person chooses the source (Part II §0.2 and F-3).** The form for an entity is built from the catalog in `data/reference/attributes.csv`. Each field shows its obligation class and its requirement IDs. The person must also say where the value came from. The list of sources on the form does not contain `system_derived`. F-3 says that "no regulatory classification is keyed in directly". So the form does not offer the source that only a rule may use, and a field of class D is not editable.

Source: `src/los/web/forms.py`

```python
# The sources that a person may choose. `system_derived` is only for rules.
SOURCE_CHOICES = [
    ("applicant_stated", "Stated by the applicant"),
    ("document", "From a document"),
    ("third_party", "From a third party"),
    ("staff_observed", "Observed by staff"),
]
```

   The form posts each field as text, with the name `v_<attribute>`. The module does not decode a value. The operation in the next step decodes it. So a screen and an API client go through the same checks.

3. **The operation: one way in (F-1).** The screen calls the operation `facts.record`. An API client calls the same operation with `POST /api/v1/entities/{entity}/{entity_id}/facts`. The body must name a `source`. A change must give a `change_reason`. The operation names the roles that may call it. It refuses some entities and attributes that a dedicated operation sets, for example the result of a valuation (IC-2). Then it decodes the text and calls `record_facts` in `src/los/services/facts.py`. For a change of the amount or the payment of a fee, it also derives the fee flags and the pricing again. That service writes all values of one form in one transaction: when one value is refused, nothing is kept. The service also records the TRID element events (requirement 056) when a value is one of the six elements.

Source: `src/los/operations/facts.py`

```python
@operation(
    "facts.record",
    "POST",
    "/entities/{entity}/{entity_id}/facts",
    summary="Record facts of one entity row with their source",
    roles=("loan_officer", "customer_service_rep", "underwriter", "compliance"),
    body={
        "values": "Object",
        "source": "Code",
        "as_of_date": "Date?",
        "verification_status": "Code?",
        "supporting_document_id": "Id?",
        "change_reason": "Text?",
    },
)
def record_facts(call: Call) -> dict:
```

4. **The store: a change closes the old row (F-2).** F-2 says: "Facts are never overwritten. A change creates a new version with `superseded_at`, `changed_by`, `change_reason`." The class `FactStore` carries this out. In one transaction it finds the current row. When the value is equal, it writes nothing. When the value is different, it requires a reason, closes the old row and then inserts the new row. Before this point, `set` checks the attribute against the catalog and calls `_derived_rule`, which refuses a class D attribute with any source other than `system_derived` (F-3). The time comes from the clock of the runtime, so tests can set it.

Source: `src/los/facts.py`

```text
        now = self.clock.now().isoformat()
        old: Fact | None
        with transaction(self.conn):
            old_row = self.conn.execute(
                f"SELECT {_COLUMNS} FROM fact WHERE entity = ? AND entity_id = ? AND attribute = ? "
                "AND superseded_at IS NULL",
                (entity, entity_id, attribute),
            ).fetchone()
            old = self._row_to_fact(old_row) if old_row else None
            if old_row is not None and old_row["value"] == text:
                return old  # type: ignore[return-value]
            if old_row is not None:
                if not change_reason:
                    raise FactError(f"{entity}.{attribute} has a value: give a reason for the change.")
                self.conn.execute(
                    "UPDATE fact SET superseded_at = ?, changed_by = ?, change_reason = ? WHERE fact_id = ?",
                    (now, collected_by, change_reason, old_row["fact_id"]),
                )
```

   After the commit, the store calls each function in `listeners` with the old and the new fact. The store knows nothing about rules. The rule engine adds a listener to carry out F-4.

5. **The database guards F-2 too.** Python code can have errors. So the database also enforces F-2. A unique partial index allows only one current row for each entity row and attribute. A trigger refuses each `DELETE`. A second trigger, `fact_refuse_overwrite`, in the same file, refuses a change to any column except the three columns of supersession, and refuses a change to a row that is already superseded.

Source: `src/los/db/schema/10_facts.sql`

```sql
-- F-2: one current version for each (entity, entity_id, attribute).
CREATE UNIQUE INDEX IF NOT EXISTS fact_current_unique
    ON fact (entity, entity_id, attribute)
    WHERE superseded_at IS NULL;

-- Reads of the history and of the generated views.
CREATE INDEX IF NOT EXISTS fact_by_entity ON fact (entity, entity_id, attribute, fact_id);

-- F-2: facts are never deleted.
CREATE TRIGGER IF NOT EXISTS fact_refuse_delete
BEFORE DELETE ON fact
BEGIN
    SELECT RAISE(ABORT, 'fact rows are never deleted (F-2)');
END;
```

6. **The history: the test proves the change (F-2, requirement 212).** Requirement 212 asks for "data changes, authorization and audit history". The test below sets a name, moves the clock one day, and changes the name with a reason. It then reads the history oldest first. The old row has a time of supersession, the user who changed it and the reason. The new row is the current one. The file carries `pytest.mark.spec("F-1", "F-2", "F-3")`, so `scripts/trace.py` counts it. The operation `facts.history` gives the same list to a screen or an API client.

Source: `tests/test_facts.py`

```python
def test_change_closes_old_row_and_history_is_oldest_first(store, clock):
    _set(store, "legal_name", "Ada Farm LLC")
    clock.advance(days=1)
    new = _set(store, "legal_name", "Ada Farms LLC", change_reason="correction")
    history = store.history("party", "P1", "legal_name")
    assert [f.value for f in history] == ["Ada Farm LLC", "Ada Farms LLC"]
    assert history[0].superseded_at is not None
    assert history[0].changed_by == "u-officer"
    assert history[0].change_reason == "correction"
    assert history[1].superseded_at is None
    assert store.get("party", "P1", "legal_name") == new
    assert set(store.current("party", "P1")) == {"legal_name"}
```

   Other tests in the same file prove the rest of the thread. `test_change_needs_reason` proves that a change with no reason is refused. `test_equal_value_writes_nothing` proves that an equal value adds no version. `test_derived_attribute_refuses_staff_source` proves F-3.

7. **The view: one column for each attribute.** A person or a report does not want to read one row for each value. For each entity the product generates a view `<entity>_current`, for example `party_current`. The view has the key columns and one column for each attribute of the catalog. Each column holds the current fact, or NULL when no fact exists. The SQL comes from the catalog, so a new attribute row in the catalog gives a new column with no hand-written SQL. A restricted entity (`monitoring_information`) gets no view (MI-2).

Source: `src/los/db/views.py`

```python
def view_sql(catalog: Catalog, entity: Entity) -> str:
    """Return the `CREATE VIEW` statement for one entity.

    An attribute whose name is the name of a key column is not repeated: the key column has the value.
    """
    keys = key_columns(entity)
    selected = [f"k.{quote_identifier(column)} AS {quote_identifier(column)}" for column in keys]
    for attribute in catalog.attributes(entity.entity):
        if attribute.attribute in keys:
            continue
        name = quote_identifier(attribute.attribute)
        selected.append(f"MAX(CASE WHEN f.attribute = {quote_literal(attribute.attribute)} THEN f.value END) AS {name}")
    columns = ",\n    ".join(selected)
    return (
        f"CREATE VIEW {quote_identifier(view_name(entity.entity))} AS\n"
        f"SELECT\n    {columns}\n"
        f"FROM {quote_identifier(entity.entity)} AS k\n"
        f"LEFT JOIN fact AS f\n"
        f"    ON f.entity = {quote_literal(entity.entity)} AND f.entity_id = k.id AND f.superseded_at IS NULL\n"
        f"GROUP BY k.id"
    )
```

   The view shows the text form of each value. An absent fact is NULL. A fact with the value `Unknown` shows `Unknown`. These are two different states: "not collected" and "collected, but not known".

## What the proof of concept does not do

The product does not check that a value is true. It records who said it, where it came from and the verification status that the person chose. The specification says in §3.1 that `tax_id` is "Encrypted; masked in all displays", but the proof of concept has no encryption of data at rest. The user in `collected_by` and `changed_by` is a claim from a cookie or the header `X-LOS-User`, not a proven identity. The store does not check `verification_status` against the code set `VerificationStatus`; the database only refuses an empty value.

## Exercise

Open `src/los/facts.py`. In the method `set`, remove the two lines that raise `FactError` when `change_reason` is empty. Then run `python3 scripts/dev.py test tests/test_facts.py`.

Predict the result before you run it. `test_change_needs_reason` fails: the store now accepts the change from "A" to "B" with no reason, so the current value is "B". The database does not stop it, because the check `superseded_at IS NOT NULL OR change_reason IS NULL` allows a superseded row with no reason. The other tests in the file pass. This shows that the rule "give a reason for a change" lives in Python only, and the rule "never overwrite" lives in Python and in the database. Put the two lines back when you are done.
