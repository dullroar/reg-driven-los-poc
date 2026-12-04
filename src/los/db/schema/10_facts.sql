-- The fact table. `init_db` runs the files of this folder in name order.
-- Every statement can run again with no effect (IF NOT EXISTS).

-- Specification Part II section 0.4 (F-1 to F-4) and architecture section 7.
-- One row is one version of one value. The current version has `superseded_at IS NULL`.
-- `value` is the text form of the value (architecture section 5).
-- `supporting_document_id` points to the key table `document`, which `init_db` creates from the catalog.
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

-- F-2: facts are never overwritten. Only a current row can change, and only by supersession:
-- the columns `superseded_at`, `changed_by` and `change_reason`.
CREATE TRIGGER IF NOT EXISTS fact_refuse_overwrite
BEFORE UPDATE ON fact
WHEN OLD.superseded_at IS NOT NULL
    OR NEW.superseded_at IS NULL
    OR NEW.fact_id IS NOT OLD.fact_id
    OR NEW.entity IS NOT OLD.entity
    OR NEW.entity_id IS NOT OLD.entity_id
    OR NEW.attribute IS NOT OLD.attribute
    OR NEW.value IS NOT OLD.value
    OR NEW.as_of_date IS NOT OLD.as_of_date
    OR NEW.source IS NOT OLD.source
    OR NEW.collected_at IS NOT OLD.collected_at
    OR NEW.collected_by IS NOT OLD.collected_by
    OR NEW.verification_status IS NOT OLD.verification_status
    OR NEW.supporting_document_id IS NOT OLD.supporting_document_id
BEGIN
    SELECT RAISE(ABORT, 'a fact is never overwritten: only a current row can be superseded (F-2)');
END;
