-- A reviewed supersession is an attested correction, not registry verification.
CREATE TABLE IF NOT EXISTS hmda_originator_correction (
    correction_id TEXT PRIMARY KEY,
    application_id TEXT NOT NULL REFERENCES application(id),
    credit_request_id TEXT NOT NULL REFERENCES credit_request(id),
    quarter TEXT NOT NULL,
    action_date TEXT NOT NULL,
    action_fact_id INTEGER NOT NULL REFERENCES fact(fact_id),
    prior_involvement_id TEXT NOT NULL REFERENCES mortgage_originator_involvement(id),
    prior_basis_fact_id INTEGER NOT NULL REFERENCES fact(fact_id),
    successor_involvement_id TEXT NOT NULL REFERENCES mortgage_originator_involvement(id),
    successor_basis_fact_id INTEGER NOT NULL REFERENCES fact(fact_id),
    prior_versions TEXT NOT NULL CHECK(json_valid(prior_versions)),
    successor_versions TEXT NOT NULL CHECK(json_valid(successor_versions)),
    source TEXT NOT NULL CHECK(length(trim(source)) > 0),
    reason TEXT NOT NULL CHECK(length(trim(reason)) > 0),
    reviewer TEXT NOT NULL,
    reviewed_at TEXT NOT NULL,
    disposition TEXT NOT NULL CHECK(disposition IN ('applied', 'pending_locked')),
    original_row TEXT NOT NULL CHECK(json_valid(original_row)),
    original_lineage TEXT NOT NULL CHECK(json_valid(original_lineage)),
    UNIQUE(prior_involvement_id, prior_basis_fact_id),
    UNIQUE(successor_involvement_id)
) STRICT;
CREATE TRIGGER IF NOT EXISTS hmda_originator_correction_no_update BEFORE UPDATE ON hmda_originator_correction BEGIN SELECT RAISE(ABORT, 'immutable correction'); END;
CREATE TRIGGER IF NOT EXISTS hmda_originator_correction_no_delete BEFORE DELETE ON hmda_originator_correction BEGIN SELECT RAISE(ABORT, 'immutable correction'); END;
