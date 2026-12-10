-- Immutable planned simultaneous-closing evidence and its complete allocation snapshot.
CREATE TABLE IF NOT EXISTS eir_closing_group (
    group_id TEXT PRIMARY KEY CHECK (group_id <> ''),
    application_id TEXT NOT NULL REFERENCES application(id),
    borrower_party_id TEXT NOT NULL REFERENCES party(id),
    closing_date TEXT NOT NULL,
    closing_evidence TEXT NOT NULL CHECK (closing_evidence <> ''),
    policy_version_id INTEGER NOT NULL REFERENCES parameter(parameter_version_id),
    replaces_group_id TEXT UNIQUE REFERENCES eir_closing_group(group_id),
    snapshot TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    recorded_by TEXT NOT NULL
) STRICT;
CREATE INDEX IF NOT EXISTS eir_closing_group_application ON eir_closing_group(application_id);
CREATE TRIGGER IF NOT EXISTS eir_closing_group_no_update BEFORE UPDATE ON eir_closing_group
BEGIN SELECT RAISE(ABORT, 'closing group evidence is immutable'); END;
CREATE TRIGGER IF NOT EXISTS eir_closing_group_no_delete BEFORE DELETE ON eir_closing_group
BEGIN SELECT RAISE(ABORT, 'closing group evidence is immutable'); END;
