-- Determinations: the stored result of a rule for a subject (specification 3.9, DT-1, F-3).
-- One row for each evaluation. The current row has `superseded_at IS NULL`.
-- `details`, `missing_facts`, `facts_read`, `params_read`, `outcomes_read` and `cites` hold JSON.
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS determination (
    determination_id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id TEXT NOT NULL CHECK (rule_id <> ''),
    rule_version TEXT NOT NULL CHECK (rule_version <> ''),
    subject_entity TEXT NOT NULL CHECK (subject_entity <> ''),
    subject_id TEXT NOT NULL CHECK (subject_id <> ''),
    outcome TEXT NOT NULL CHECK (outcome <> ''),
    details TEXT NOT NULL DEFAULT '{}',
    missing_facts TEXT NOT NULL DEFAULT '[]',
    facts_read TEXT NOT NULL DEFAULT '{}',
    params_read TEXT NOT NULL DEFAULT '{}',
    outcomes_read TEXT NOT NULL DEFAULT '{}',
    rationale TEXT NOT NULL DEFAULT '',
    cites TEXT NOT NULL DEFAULT '[]',
    evaluated_at TEXT NOT NULL CHECK (evaluated_at <> ''),
    superseded_at TEXT
) STRICT;

-- One current row for each rule and subject.
CREATE UNIQUE INDEX IF NOT EXISTS determination_current_unique
    ON determination (rule_id, subject_id)
    WHERE superseded_at IS NULL;

CREATE INDEX IF NOT EXISTS determination_by_subject ON determination (subject_entity, subject_id, rule_id);

-- Determinations are never deleted.
CREATE TRIGGER IF NOT EXISTS determination_refuse_delete
BEFORE DELETE ON determination
BEGIN
    SELECT RAISE(ABORT, 'determination rows are never deleted (DT-1)');
END;

-- An override is a separate record. It is never an edit of the determination (F-3).
-- `approved_by` and `approved_at` are empty until a second user approves.
CREATE TABLE IF NOT EXISTS determination_override (
    override_id INTEGER PRIMARY KEY AUTOINCREMENT,
    determination_id INTEGER NOT NULL REFERENCES determination (determination_id),
    outcome TEXT NOT NULL CHECK (outcome <> ''),
    reason TEXT NOT NULL CHECK (reason <> ''),
    requested_by TEXT NOT NULL CHECK (requested_by <> ''),
    approved_by TEXT,
    authority TEXT,
    approved_at TEXT,
    requested_at TEXT NOT NULL DEFAULT '',
    CHECK (approved_by IS NULL OR approved_by <> requested_by)
) STRICT;

CREATE INDEX IF NOT EXISTS determination_override_by_determination ON determination_override (determination_id);

CREATE TRIGGER IF NOT EXISTS determination_override_refuse_delete
BEFORE DELETE ON determination_override
BEGIN
    SELECT RAISE(ABORT, 'override rows are never deleted (F-3)');
END;
