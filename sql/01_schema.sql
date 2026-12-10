-- 01_schema.sql
-- Raw layer (everything is text, exactly as exported) and the three reference tables used to clean it.

DROP TABLE IF EXISTS raw_clients;
CREATE TABLE raw_clients (
    client_id          TEXT PRIMARY KEY,
    first_name         TEXT,
    last_name          TEXT,
    email              TEXT,
    phone              TEXT,
    postcode           TEXT,
    city               TEXT,
    language           TEXT,
    signup_date        TEXT,
    source             TEXT,
    interest           TEXT,
    newsletter_consent TEXT,
    last_contact_date  TEXT
);

DROP TABLE IF EXISTS ref_postcode;
CREATE TABLE ref_postcode (
    postcode TEXT PRIMARY KEY,
    city     TEXT NOT NULL,
    region   TEXT NOT NULL CHECK (region IN ('Brussels', 'Wallonia', 'Flanders'))
);

-- City names typed by hand (Bruxelles, Brussel, Bxl...) and the postcode they stand for.
DROP TABLE IF EXISTS ref_city_alias;
CREATE TABLE ref_city_alias (
    city_alias TEXT PRIMARY KEY,
    postcode   TEXT NOT NULL REFERENCES ref_postcode (postcode)
);

-- One line per label found in the export (lower case) and the single value it becomes.
DROP TABLE IF EXISTS ref_label;
CREATE TABLE ref_label (
    field       TEXT NOT NULL CHECK (field IN ('language', 'source', 'interest', 'consent')),
    raw_label   TEXT NOT NULL,
    clean_label TEXT NOT NULL,
    PRIMARY KEY (field, raw_label)
);
