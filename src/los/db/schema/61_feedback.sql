-- Feedback from a tester (plan role-pilot, step h02-feedback). It is not data of a loan.
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS feedback (
    feedback_id INTEGER PRIMARY KEY,
    recorded_at TEXT NOT NULL CHECK (recorded_at <> ''),
    demo_at TEXT NOT NULL CHECK (demo_at <> ''),
    user_id TEXT NOT NULL CHECK (user_id <> ''),
    roles TEXT NOT NULL CHECK (json_valid(roles) AND json_type(roles) = 'array'),
    page TEXT NOT NULL CHECK (page <> ''),
    application_id TEXT CHECK (application_id <> ''),
    kind TEXT NOT NULL CHECK (kind IN ('problem', 'not clear', 'idea')),
    did TEXT NOT NULL DEFAULT '',
    expected TEXT NOT NULL DEFAULT '',
    happened TEXT NOT NULL DEFAULT ''
) STRICT;
