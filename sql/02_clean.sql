-- 02_clean.sql
-- From the raw export to one clean line per client.
-- Step 1 standardises every field. Step 2 flags test rows, empty rows and duplicates.
-- Step 3 writes the clean table with its rules. The extraction date comes from the params table.

-- ---------------------------------------------------------------- step 1: one standard format per field
DROP VIEW IF EXISTS stg_clients;
CREATE VIEW stg_clients AS
WITH trimmed AS (
    SELECT
        client_id,
        -- LOWER and UPPER leave accented letters untouched in SQLite, so they are handled one by one
        REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(LOWER(TRIM(first_name)), 'É', 'é'), 'È', 'è'), 'Ê', 'ê'), 'Ë', 'ë'), 'À', 'à'), 'Î', 'î'), 'Ï', 'ï'), 'Ô', 'ô'), 'Ç', 'ç') AS first_name_lower,
        REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(UPPER(TRIM(last_name)), 'é', 'É'), 'è', 'È'), 'ê', 'Ê'), 'ë', 'Ë'), 'à', 'À'), 'î', 'Î'), 'ï', 'Ï'), 'ô', 'Ô'), 'ç', 'Ç') AS last_name_upper,
        LOWER(REPLACE(TRIM(email), ' ', ''))    AS email,
        REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(TRIM(phone),
            ' ', ''), '/', ''), '.', ''), '-', ''), '(', ''), ')', '') AS phone_digits,
        REPLACE(TRIM(postcode), 'B-', '')       AS postcode,
        LOWER(TRIM(city))                       AS city_typed,
        LOWER(TRIM(language))                   AS language_typed,
        LOWER(TRIM(source))                     AS source_typed,
        LOWER(TRIM(interest))                   AS interest_typed,
        LOWER(TRIM(newsletter_consent))         AS consent_typed,
        TRIM(signup_date)                       AS signup_typed,
        TRIM(last_contact_date)                 AS last_contact_typed
    FROM raw_clients
),
formatted AS (
    SELECT
        t.*,
        -- Belgian mobile numbers to one format: +32 followed by nine digits
        CASE
            WHEN phone_digits LIKE '+320%'  THEN '+32' || SUBSTR(phone_digits, 5)
            WHEN phone_digits LIKE '+32%'   THEN phone_digits
            WHEN phone_digits LIKE '00320%' THEN '+32' || SUBSTR(phone_digits, 6)
            WHEN phone_digits LIKE '0032%'  THEN '+32' || SUBSTR(phone_digits, 5)
            WHEN phone_digits LIKE '0%'     THEN '+32' || SUBSTR(phone_digits, 2)
            WHEN phone_digits LIKE '4%'     THEN '+32' || phone_digits
            ELSE phone_digits
        END AS phone_std,
        -- four date formats to ISO (yyyy-mm-dd)
        CASE
            WHEN signup_typed LIKE '____-__-__' THEN signup_typed
            WHEN signup_typed LIKE '____/__/__' THEN REPLACE(signup_typed, '/', '-')
            WHEN signup_typed LIKE '__/__/____' OR signup_typed LIKE '__-__-____'
                THEN SUBSTR(signup_typed, 7, 4) || '-' || SUBSTR(signup_typed, 4, 2) || '-' || SUBSTR(signup_typed, 1, 2)
        END AS signup_iso,
        CASE
            WHEN last_contact_typed LIKE '____-__-__' THEN last_contact_typed
            WHEN last_contact_typed LIKE '____/__/__' THEN REPLACE(last_contact_typed, '/', '-')
            WHEN last_contact_typed LIKE '__/__/____' OR last_contact_typed LIKE '__-__-____'
                THEN SUBSTR(last_contact_typed, 7, 4) || '-' || SUBSTR(last_contact_typed, 4, 2) || '-' || SUBSTR(last_contact_typed, 1, 2)
        END AS last_contact_iso
    FROM trimmed AS t
)
SELECT
    f.client_id,
    UPPER(SUBSTR(f.first_name_lower, 1, 1)) || SUBSTR(f.first_name_lower, 2) AS first_name,
    f.last_name_upper                                                    AS last_name,
    NULLIF(f.email, '')                                                  AS email,
    CASE WHEN f.email LIKE '_%@_%._%'
          AND f.email NOT LIKE '%@%@%'
          AND f.email NOT LIKE '%,%' THEN 1 ELSE 0 END                   AS email_valid,
    NULLIF(f.phone_std, '')                                              AS phone,
    CASE WHEN f.phone_std LIKE '+324%' AND LENGTH(f.phone_std) = 12 THEN 1 ELSE 0 END AS phone_valid,
    COALESCE(p.postcode, a.postcode)                                     AS postcode,
    COALESCE(p.city, pa.city)                                            AS city,
    COALESCE(p.region, pa.region, 'Unknown')                             AS region,
    COALESCE(l.clean_label, 'Unknown')                                   AS language,
    COALESCE(s.clean_label, 'Unknown')                                   AS source,
    COALESCE(i.clean_label, 'Unknown')                                   AS interest,
    COALESCE(c.clean_label, 'Unknown')                                   AS consent,
    CASE WHEN f.signup_iso <= (SELECT extract_date FROM params) THEN f.signup_iso END             AS signup_date,
    CASE WHEN f.last_contact_iso <= (SELECT extract_date FROM params) THEN f.last_contact_iso END AS last_contact_date,
    CASE WHEN f.signup_iso > (SELECT extract_date FROM params) THEN 1 ELSE 0 END                  AS signup_in_future
FROM formatted AS f
LEFT JOIN ref_postcode   AS p  ON p.postcode = f.postcode
LEFT JOIN ref_city_alias AS a  ON a.city_alias = f.city_typed AND p.postcode IS NULL
LEFT JOIN ref_postcode   AS pa ON pa.postcode = a.postcode
LEFT JOIN ref_label      AS l  ON l.field = 'language' AND l.raw_label = f.language_typed
LEFT JOIN ref_label      AS s  ON s.field = 'source'   AND s.raw_label = f.source_typed
LEFT JOIN ref_label      AS i  ON i.field = 'interest' AND i.raw_label = f.interest_typed
LEFT JOIN ref_label      AS c  ON c.field = 'consent'  AND c.raw_label = f.consent_typed;

-- ---------------------------------------------------------------- step 2: what must leave the base
DROP TABLE IF EXISTS stg_flagged;
CREATE TABLE stg_flagged AS
WITH flagged AS (
    SELECT
        s.*,
        CASE WHEN LOWER(s.first_name) IN ('test', 'test2', 'xxx', 'asdf', 'demo', 'essai')
               OR s.email LIKE 'test@%' THEN 1 ELSE 0 END                       AS is_test,
        CASE WHEN COALESCE(s.first_name, '') = '' AND COALESCE(s.last_name, '') = ''
              AND s.email IS NULL AND s.phone IS NULL THEN 1 ELSE 0 END         AS is_empty,
        -- a person is recognised by a valid e-mail, otherwise by a valid phone number
        CASE WHEN s.email_valid = 1 THEN 'mail:' || s.email
             WHEN s.phone_valid = 1 THEN 'tel:'  || s.phone
             ELSE 'id:' || s.client_id END                                      AS person_key,
        -- how many of the eight useful fields are filled in
        s.email_valid + s.phone_valid
            + (s.postcode IS NOT NULL) + (s.language <> 'Unknown') + (s.interest <> 'Unknown')
            + (s.consent <> 'Unknown') + (s.signup_date IS NOT NULL) + (s.last_contact_date IS NOT NULL) AS filled_fields
    FROM stg_clients AS s
)
SELECT
    f.*,
    -- among the lines of one person, keep the most complete one; if equal, the most recently contacted
    ROW_NUMBER() OVER (
        PARTITION BY f.person_key
        ORDER BY f.filled_fields DESC, COALESCE(f.last_contact_date, '') DESC, f.client_id
    ) AS line_rank
FROM flagged AS f;

-- ---------------------------------------------------------------- step 3: the clean base
DROP TABLE IF EXISTS clients_clean;
CREATE TABLE clients_clean (
    client_id         TEXT PRIMARY KEY,
    first_name        TEXT NOT NULL,
    last_name         TEXT NOT NULL,
    email             TEXT,
    email_valid       INTEGER NOT NULL CHECK (email_valid IN (0, 1)),
    phone             TEXT,
    phone_valid       INTEGER NOT NULL CHECK (phone_valid IN (0, 1)),
    postcode          TEXT REFERENCES ref_postcode (postcode),
    city              TEXT,
    region            TEXT NOT NULL CHECK (region IN ('Brussels', 'Wallonia', 'Flanders', 'Unknown')),
    language          TEXT NOT NULL CHECK (language IN ('FR', 'NL', 'EN', 'Unknown')),
    source            TEXT NOT NULL,
    interest          TEXT NOT NULL,
    consent           TEXT NOT NULL CHECK (consent IN ('Yes', 'No', 'Unknown')),
    signup_date       TEXT CHECK (signup_date IS NULL OR signup_date LIKE '____-__-__'),
    signup_month      TEXT,
    signup_quarter    TEXT,
    last_contact_date TEXT CHECK (last_contact_date IS NULL OR last_contact_date LIKE '____-__-__'),
    months_since_contact INTEGER,
    contact_recency   TEXT NOT NULL,
    filled_fields     INTEGER NOT NULL CHECK (filled_fields BETWEEN 0 AND 8),
    duplicate_lines_merged INTEGER NOT NULL,
    segment           TEXT NOT NULL CHECK (segment IN
                        ('1 Email ready', '2 Ask for consent', '3 Phone follow-up', '4 To complete', '5 Do not contact')),
    -- an invalid address is never kept as if it could be used
    CHECK (email_valid = 1 OR email IS NULL),
    CHECK (phone_valid = 1 OR phone IS NULL),
    UNIQUE (email),
    UNIQUE (phone)
);

INSERT INTO clients_clean
SELECT
    f.client_id,
    f.first_name,
    f.last_name,
    CASE WHEN f.email_valid = 1 THEN f.email END,
    f.email_valid,
    CASE WHEN f.phone_valid = 1 THEN f.phone END,
    f.phone_valid,
    f.postcode,
    f.city,
    f.region,
    f.language,
    f.source,
    f.interest,
    f.consent,
    f.signup_date,
    SUBSTR(f.signup_date, 1, 7),
    SUBSTR(f.signup_date, 1, 4) || ' Q' || ((CAST(SUBSTR(f.signup_date, 6, 2) AS INTEGER) + 2) / 3),
    f.last_contact_date,
    CAST((JULIANDAY((SELECT extract_date FROM params)) - JULIANDAY(f.last_contact_date)) / 30.44 AS INTEGER),
    CASE
        WHEN f.last_contact_date IS NULL THEN '4 Never contacted'
        WHEN JULIANDAY((SELECT extract_date FROM params)) - JULIANDAY(f.last_contact_date) <= 183 THEN '1 Under 6 months'
        WHEN JULIANDAY((SELECT extract_date FROM params)) - JULIANDAY(f.last_contact_date) <= 365 THEN '2 6 to 12 months'
        ELSE '3 Over 12 months'
    END,
    f.filled_fields,
    (SELECT COUNT(*) FROM stg_flagged AS d WHERE d.person_key = f.person_key AND d.is_test = 0 AND d.is_empty = 0) - 1,
    -- what marketing may do with this client
    CASE
        WHEN f.consent = 'No'                              THEN '5 Do not contact'
        WHEN f.email_valid = 1 AND f.consent = 'Yes'       THEN '1 Email ready'
        WHEN f.email_valid = 1                             THEN '2 Ask for consent'
        WHEN f.phone_valid = 1                             THEN '3 Phone follow-up'
        ELSE '4 To complete'
    END
FROM stg_flagged AS f
WHERE f.is_test = 0 AND f.is_empty = 0 AND f.line_rank = 1;

-- ---------------------------------------------------------------- what the cleaning did, rule by rule
DROP TABLE IF EXISTS cleaning_log;
CREATE TABLE cleaning_log (step INTEGER PRIMARY KEY, rule TEXT NOT NULL, lines_affected INTEGER NOT NULL, action TEXT NOT NULL);
INSERT INTO cleaning_log VALUES
 (1, 'Test entries',            (SELECT COUNT(*) FROM stg_flagged WHERE is_test = 1), 'Removed'),
 (2, 'Empty lines',             (SELECT COUNT(*) FROM stg_flagged WHERE is_empty = 1 AND is_test = 0), 'Removed'),
 (3, 'Duplicate lines',         (SELECT COUNT(*) FROM stg_flagged WHERE is_test = 0 AND is_empty = 0 AND line_rank > 1), 'Merged into the most complete line'),
 (4, 'Names',                   (SELECT COUNT(*) FROM raw_clients r JOIN stg_clients s USING (client_id) WHERE r.first_name <> s.first_name OR r.last_name <> s.last_name), 'Spaces removed, one way of writing capitals'),
 (5, 'E-mail addresses',        (SELECT COUNT(*) FROM raw_clients r JOIN stg_clients s USING (client_id) WHERE s.email_valid = 1 AND r.email <> s.email), 'Lower case, spaces removed'),
 (6, 'Unusable e-mail addresses', (SELECT COUNT(*) FROM stg_clients WHERE email IS NOT NULL AND email_valid = 0), 'Set aside, client flagged'),
 (7, 'Phone numbers',           (SELECT COUNT(*) FROM raw_clients r JOIN stg_clients s USING (client_id) WHERE s.phone_valid = 1 AND r.phone <> s.phone), 'One format: +32 and nine digits'),
 (8, 'Unusable phone numbers',  (SELECT COUNT(*) FROM stg_clients WHERE phone IS NOT NULL AND phone_valid = 0), 'Set aside, client flagged'),
 (9, 'Dates',                   (SELECT COUNT(*) FROM raw_clients WHERE (TRIM(signup_date) <> '' AND signup_date NOT LIKE '____-__-__') OR (TRIM(last_contact_date) <> '' AND last_contact_date NOT LIKE '____-__-__')), 'Four formats brought to yyyy-mm-dd'),
 (10, 'Sign-up dates in the future', (SELECT COUNT(*) FROM stg_clients WHERE signup_in_future = 1), 'Emptied, impossible value'),
 (11, 'Language, source, interest, consent', (SELECT COUNT(*) FROM raw_clients r JOIN stg_clients s USING (client_id) WHERE TRIM(r.language) NOT IN ('', s.language) OR TRIM(r.source) NOT IN ('', s.source) OR TRIM(r.interest) NOT IN ('', s.interest) OR TRIM(r.newsletter_consent) NOT IN ('', s.consent)), 'Label variants mapped to one value'),
 (12, 'Cities',                 (SELECT COUNT(*) FROM raw_clients r JOIN stg_clients s USING (client_id) WHERE TRIM(r.city) <> '' AND s.city IS NOT NULL AND r.city <> s.city), 'Reference city taken from the postcode');
