-- 03_quality_checks.sql
-- The same controls counted on the raw export and on the clean base. A clean base must show 0 everywhere.

DROP TABLE IF EXISTS quality_checks;
CREATE TABLE quality_checks (check_no INTEGER PRIMARY KEY, check_name TEXT NOT NULL, raw_lines INTEGER NOT NULL, clean_lines INTEGER NOT NULL);

INSERT INTO quality_checks VALUES
 (1, 'Duplicate lines',
     (SELECT COUNT(*) FROM stg_flagged WHERE is_test = 0 AND is_empty = 0 AND line_rank > 1),
     (SELECT COUNT(*) - COUNT(DISTINCT COALESCE(email, phone, client_id)) FROM clients_clean)),
 (2, 'Test or empty lines',
     (SELECT COUNT(*) FROM stg_flagged WHERE is_test = 1 OR is_empty = 1),
     (SELECT COUNT(*) FROM clients_clean WHERE LOWER(first_name) IN ('test', 'xxx', 'asdf', 'demo', 'essai') OR first_name = '')),
 (3, 'E-mail: capitals or spaces',
     (SELECT COUNT(*) FROM raw_clients WHERE TRIM(email) <> '' AND email <> LOWER(REPLACE(email, ' ', ''))),
     (SELECT COUNT(*) FROM clients_clean WHERE email <> LOWER(REPLACE(email, ' ', '')))),
 (4, 'E-mail: unusable',
     (SELECT COUNT(*) FROM stg_clients WHERE email IS NOT NULL AND email_valid = 0),
     (SELECT COUNT(*) FROM clients_clean WHERE email IS NOT NULL AND email NOT LIKE '_%@_%._%')),
 (5, 'Phone: mixed formats',
     (SELECT COUNT(*) FROM raw_clients WHERE TRIM(phone) <> '' AND NOT (phone LIKE '+324%' AND LENGTH(phone) = 12)),
     (SELECT COUNT(*) FROM clients_clean WHERE phone IS NOT NULL AND NOT (phone LIKE '+324%' AND LENGTH(phone) = 12))),
 (6, 'Date: mixed formats',
     (SELECT COUNT(*) FROM raw_clients WHERE (TRIM(signup_date) <> '' AND signup_date NOT LIKE '____-__-__') OR (TRIM(last_contact_date) <> '' AND last_contact_date NOT LIKE '____-__-__')),
     (SELECT COUNT(*) FROM clients_clean WHERE signup_date NOT LIKE '____-__-__' OR last_contact_date NOT LIKE '____-__-__')),
 (7, 'Sign-up date in the future',
     (SELECT COUNT(*) FROM stg_clients WHERE signup_in_future = 1),
     (SELECT COUNT(*) FROM clients_clean WHERE signup_date > (SELECT extract_date FROM params))),
 (8, 'Language: label variants',
     (SELECT COUNT(*) FROM raw_clients WHERE TRIM(language) <> '' AND language NOT IN ('FR', 'NL', 'EN')),
     (SELECT COUNT(*) FROM clients_clean WHERE language NOT IN ('FR', 'NL', 'EN', 'Unknown'))),
 (9, 'Source: label variants',
     (SELECT COUNT(*) FROM raw_clients WHERE source NOT IN ('Webinar', 'Event', 'Phone line', 'Website form', 'Newsletter')),
     (SELECT COUNT(*) FROM clients_clean WHERE source NOT IN ('Webinar', 'Event', 'Phone line', 'Website form', 'Newsletter', 'Unknown'))),
 (10, 'Consent: label variants',
     (SELECT COUNT(*) FROM raw_clients WHERE TRIM(newsletter_consent) <> '' AND newsletter_consent NOT IN ('Yes', 'No')),
     (SELECT COUNT(*) FROM clients_clean WHERE consent NOT IN ('Yes', 'No', 'Unknown'))),
 (11, 'City: spelling variants',
     (SELECT COUNT(*) FROM raw_clients r JOIN ref_postcode p ON p.postcode = REPLACE(TRIM(r.postcode), 'B-', '') WHERE TRIM(r.city) <> '' AND r.city <> p.city),
     (SELECT COUNT(*) FROM clients_clean c JOIN ref_postcode p USING (postcode) WHERE c.city <> p.city)),
 (12, 'Name: capitals or spaces',
     (SELECT COUNT(*) FROM raw_clients r JOIN stg_clients s USING (client_id) WHERE r.first_name <> s.first_name OR r.last_name <> s.last_name),
     (SELECT COUNT(*) FROM clients_clean WHERE first_name <> TRIM(first_name) OR last_name <> UPPER(TRIM(last_name))));

-- Lines in, lines out
DROP TABLE IF EXISTS row_counts;
CREATE TABLE row_counts (step_no INTEGER PRIMARY KEY, step TEXT NOT NULL, lines INTEGER NOT NULL);
INSERT INTO row_counts VALUES
 (1, 'Lines in the raw export',       (SELECT COUNT(*) FROM raw_clients)),
 (2, 'Test entries removed',          (SELECT COUNT(*) FROM stg_flagged WHERE is_test = 1)),
 (3, 'Empty lines removed',           (SELECT COUNT(*) FROM stg_flagged WHERE is_empty = 1 AND is_test = 0)),
 (4, 'Duplicate lines merged',        (SELECT COUNT(*) FROM stg_flagged WHERE is_test = 0 AND is_empty = 0 AND line_rank > 1)),
 (5, 'Clients in the clean base',     (SELECT COUNT(*) FROM clients_clean));
