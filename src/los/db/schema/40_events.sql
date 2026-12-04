-- Events and tasks (specification 3.10, 021, architecture sections 6 and 11).
-- An event is a fact of the workflow. Event rows are never changed and never deleted.
-- `occurred_at` is when it happened in the world. `recorded_at` is when the system learned of it.
-- `payload` and `evidence_document_ids` hold JSON.
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS event_type (
    event_type TEXT PRIMARY KEY CHECK (event_type <> ''),
    spec_id TEXT NOT NULL DEFAULT '',
    definition TEXT NOT NULL DEFAULT ''
) STRICT;

CREATE TABLE IF NOT EXISTS event (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id TEXT NOT NULL REFERENCES application (id),
    event_type TEXT NOT NULL CHECK (event_type <> ''),
    occurred_at TEXT NOT NULL CHECK (occurred_at <> ''),
    recorded_at TEXT NOT NULL CHECK (recorded_at <> ''),
    recorded_by TEXT NOT NULL CHECK (recorded_by <> ''),
    payload TEXT NOT NULL DEFAULT '{}',
    evidence_document_ids TEXT NOT NULL DEFAULT '[]'
) STRICT;

CREATE INDEX IF NOT EXISTS event_by_application ON event (application_id, event_type, occurred_at);

CREATE TRIGGER IF NOT EXISTS event_refuse_update
BEFORE UPDATE ON event
BEGIN
    SELECT RAISE(ABORT, 'event rows are never changed (021)');
END;

CREATE TRIGGER IF NOT EXISTS event_refuse_delete
BEFORE DELETE ON event
BEGIN
    SELECT RAISE(ABORT, 'event rows are never deleted (021)');
END;

CREATE TABLE IF NOT EXISTS task (
    task_id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id TEXT NOT NULL REFERENCES application (id),
    kind TEXT NOT NULL CHECK (kind <> ''),
    title TEXT NOT NULL DEFAULT '',
    spec_id TEXT NOT NULL DEFAULT '',
    ref TEXT NOT NULL DEFAULT '',
    due_at TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done')),
    created_at TEXT NOT NULL CHECK (created_at <> ''),
    closed_at TEXT,
    closed_by TEXT
) STRICT;

CREATE INDEX IF NOT EXISTS task_by_application ON task (application_id, status, kind, ref);
