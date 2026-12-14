-- Explicit synthetic D13 scope. This is not a legal eligibility determination.
CREATE TABLE IF NOT EXISTS hmda_year_scope (
    institution_id TEXT NOT NULL REFERENCES originating_institution(id),
    reporting_year INTEGER NOT NULL CHECK (reporting_year BETWEEN 1900 AND 9998),
    reporter TEXT NOT NULL CHECK (reporter IN ('reporter', 'nonreporter', 'unknown')),
    evidence TEXT NOT NULL CHECK (length(trim(evidence)) > 0),
    recorded_at TEXT NOT NULL,
    recorded_by TEXT NOT NULL,
    PRIMARY KEY (institution_id, reporting_year)
) STRICT;

CREATE TABLE IF NOT EXISTS hmda_year_event (
    institution_id TEXT NOT NULL,
    reporting_year INTEGER NOT NULL,
    event_type TEXT NOT NULL CHECK (event_type = 'reporting_year_ended'),
    effective_date TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    PRIMARY KEY (institution_id, reporting_year),
    FOREIGN KEY (institution_id, reporting_year) REFERENCES hmda_year_scope(institution_id, reporting_year)
) STRICT;

CREATE TABLE IF NOT EXISTS hmda_year_submission (
    institution_id TEXT NOT NULL,
    reporting_year INTEGER NOT NULL,
    submitted_at TEXT NOT NULL,
    issuing_agency TEXT NOT NULL,
    acknowledgment TEXT NOT NULL,
    certifier TEXT NOT NULL,
    supporting_document TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    recorded_by TEXT NOT NULL,
    PRIMARY KEY (institution_id, reporting_year),
    FOREIGN KEY (institution_id, reporting_year) REFERENCES hmda_year_event(institution_id, reporting_year)
) STRICT;

CREATE TRIGGER IF NOT EXISTS hmda_year_scope_no_update BEFORE UPDATE ON hmda_year_scope BEGIN SELECT RAISE(ABORT, 'immutable scope'); END;
CREATE TRIGGER IF NOT EXISTS hmda_year_scope_no_delete BEFORE DELETE ON hmda_year_scope BEGIN SELECT RAISE(ABORT, 'immutable scope'); END;
CREATE TRIGGER IF NOT EXISTS hmda_year_event_no_update BEFORE UPDATE ON hmda_year_event BEGIN SELECT RAISE(ABORT, 'immutable event'); END;
CREATE TRIGGER IF NOT EXISTS hmda_year_event_no_delete BEFORE DELETE ON hmda_year_event BEGIN SELECT RAISE(ABORT, 'immutable event'); END;
CREATE TRIGGER IF NOT EXISTS hmda_year_submission_no_update BEFORE UPDATE ON hmda_year_submission BEGIN SELECT RAISE(ABORT, 'immutable submission'); END;
CREATE TRIGGER IF NOT EXISTS hmda_year_submission_no_delete BEFORE DELETE ON hmda_year_submission BEGIN SELECT RAISE(ABORT, 'immutable submission'); END;
