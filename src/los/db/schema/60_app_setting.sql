-- Settings of the application (not business data).
-- The key `demo_now` holds the moment of the demonstration clock, as ISO text with a UTC offset.
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS app_setting (
    key TEXT PRIMARY KEY CHECK (key <> ''),
    value TEXT NOT NULL
) STRICT;
