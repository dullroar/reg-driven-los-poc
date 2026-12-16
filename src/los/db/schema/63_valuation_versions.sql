-- Immutable snapshots for actual EV-08 valuation versions.
CREATE TABLE IF NOT EXISTS valuation_version (
    event_id INTEGER PRIMARY KEY REFERENCES event(event_id),
    valuation_id TEXT NOT NULL,
    application_id TEXT NOT NULL,
    predecessor_event_id INTEGER REFERENCES valuation_version(event_id),
    request_ids TEXT NOT NULL CHECK (json_valid(request_ids) AND json_type(request_ids) = 'array'),
    facts_json TEXT NOT NULL CHECK (json_valid(facts_json) AND json_type(facts_json) = 'object'),
    fact_versions_json TEXT NOT NULL CHECK (json_valid(fact_versions_json) AND json_type(fact_versions_json) = 'object'),
    document_id TEXT,
    document_versions_json TEXT NOT NULL CHECK (json_valid(document_versions_json)),
    reason TEXT NOT NULL,
    author TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    materiality TEXT NOT NULL CHECK (materiality IN ('original', 'material', 'review')),
    UNIQUE (application_id, valuation_id, predecessor_event_id)
) STRICT;

CREATE INDEX IF NOT EXISTS valuation_version_order ON valuation_version(application_id, valuation_id, event_id);
CREATE TRIGGER IF NOT EXISTS valuation_version_no_update BEFORE UPDATE ON valuation_version
BEGIN SELECT RAISE(ABORT, 'valuation versions are immutable'); END;
CREATE TRIGGER IF NOT EXISTS valuation_version_no_delete BEFORE DELETE ON valuation_version
BEGIN SELECT RAISE(ABORT, 'valuation versions are immutable'); END;

CREATE TABLE IF NOT EXISTS valuation_revision_review (
    event_id INTEGER PRIMARY KEY REFERENCES valuation_version(event_id),
    reviewer TEXT NOT NULL,
    reviewed_at TEXT NOT NULL
) STRICT;
CREATE TRIGGER IF NOT EXISTS valuation_revision_review_no_update BEFORE UPDATE ON valuation_revision_review
BEGIN SELECT RAISE(ABORT, 'valuation revision reviews are immutable'); END;
CREATE TRIGGER IF NOT EXISTS valuation_revision_review_no_delete BEFORE DELETE ON valuation_revision_review
BEGIN SELECT RAISE(ABORT, 'valuation revision reviews are immutable'); END;
