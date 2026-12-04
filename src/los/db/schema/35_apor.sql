-- The APOR table, loaded from `data/reference/apor.csv` (specification 3.7, requirements 051 and 052).
-- `apor` is a decimal in text form with 3 places. Every statement can run again with no effect.

CREATE TABLE IF NOT EXISTS apor (
    table_date TEXT NOT NULL CHECK (table_date <> ''),
    rate_type TEXT NOT NULL CHECK (rate_type <> ''),
    term_years INTEGER NOT NULL CHECK (term_years > 0),
    apor TEXT NOT NULL CHECK (apor <> ''),
    PRIMARY KEY (table_date, rate_type, term_years)
);
