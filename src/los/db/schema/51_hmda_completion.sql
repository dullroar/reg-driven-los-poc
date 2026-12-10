-- Durable local evidence; no transmission is performed.
CREATE TABLE IF NOT EXISTS hmda_row_completion (
    deadline_id INTEGER PRIMARY KEY REFERENCES deadline(deadline_id),
    quarter TEXT NOT NULL,
    credit_request_id TEXT NOT NULL,
    row_snapshot TEXT NOT NULL CHECK(json_valid(row_snapshot)),
    lineage_snapshot TEXT NOT NULL CHECK(json_valid(lineage_snapshot)),
    built_at TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    recorded_by TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS hmda_external_submission (
    reporting_year INTEGER PRIMARY KEY,
    submitted_at TEXT NOT NULL,
    issuing_agency TEXT NOT NULL,
    acknowledgment TEXT NOT NULL,
    certifier TEXT NOT NULL,
    supporting_document TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    recorded_by TEXT NOT NULL
) STRICT;
CREATE TRIGGER IF NOT EXISTS hmda_row_completion_no_update BEFORE UPDATE ON hmda_row_completion
BEGIN SELECT RAISE(ABORT, 'HMDA row evidence is immutable'); END;
CREATE TRIGGER IF NOT EXISTS hmda_row_completion_no_delete BEFORE DELETE ON hmda_row_completion
BEGIN SELECT RAISE(ABORT, 'HMDA row evidence is immutable'); END;
CREATE TRIGGER IF NOT EXISTS hmda_submission_no_update BEFORE UPDATE ON hmda_external_submission
BEGIN SELECT RAISE(ABORT, 'HMDA submission evidence is immutable'); END;
CREATE TRIGGER IF NOT EXISTS hmda_submission_no_delete BEFORE DELETE ON hmda_external_submission
BEGIN SELECT RAISE(ABORT, 'HMDA submission evidence is immutable'); END;
