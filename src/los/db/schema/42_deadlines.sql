-- Deadlines (specification 3.10, 7.2, architecture section 10).
-- One row for each deadline rule, application and trigger event. `due_at` is a date (YYYY-MM-DD) or null.
-- `class` is M (legal deadline) or O (warning, never shown as the legal deadline).
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS deadline (
    deadline_id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id TEXT NOT NULL REFERENCES application (id),
    deadline_rule_id TEXT NOT NULL CHECK (deadline_rule_id <> ''),
    trigger_event_id INTEGER NOT NULL REFERENCES event (event_id),
    subject_id TEXT NOT NULL CHECK (subject_id <> ''),
    due_at TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'met', 'missed', 'waived', 'not_applicable')),
    satisfied_by_event_id INTEGER REFERENCES event (event_id),
    class TEXT NOT NULL DEFAULT 'M' CHECK (class IN ('M', 'O')),
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL CHECK (created_at <> ''),
    UNIQUE (application_id, deadline_rule_id, trigger_event_id, class)
) STRICT;

CREATE INDEX IF NOT EXISTS deadline_by_application ON deadline (application_id, status, deadline_rule_id);
