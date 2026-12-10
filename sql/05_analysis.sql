-- 05_analysis.sql
-- The questions asked of the clean base. Each query can be run on its own.

-- Q1. How many lines came in, and how many clients are left?
SELECT step, lines FROM row_counts ORDER BY step_no;

-- Q2. Which defects were in the export, and are they gone?
SELECT check_name, raw_lines, clean_lines FROM quality_checks ORDER BY raw_lines DESC;

-- Q3. Share of clients with a usable e-mail address and a usable phone number
SELECT
    ROUND(100.0 * SUM(email_valid) / COUNT(*), 1)                 AS pct_email_usable,
    ROUND(100.0 * SUM(phone_valid) / COUNT(*), 1)                 AS pct_phone_usable,
    ROUND(100.0 * SUM(email_valid = 1 OR phone_valid = 1) / COUNT(*), 1) AS pct_reachable
FROM clients_clean;

-- Q4. What can marketing do with each client?
SELECT segment, clients, pct_of_base FROM v_segment_summary;

-- Q5. Clients by region and language
SELECT region, language, COUNT(*) AS clients
FROM clients_clean
GROUP BY region, language
ORDER BY region, clients DESC;

-- Q6. Where do clients come from, and how many can receive an e-mail?
SELECT
    source,
    COUNT(*)                                                         AS clients,
    SUM(segment = '1 Email ready')                                   AS email_ready,
    ROUND(100.0 * SUM(segment = '1 Email ready') / COUNT(*), 1)      AS pct_email_ready
FROM clients_clean
GROUP BY source
ORDER BY clients DESC;

-- Q7. What are clients interested in?
SELECT interest, COUNT(*) AS clients, SUM(segment = '1 Email ready') AS email_ready
FROM clients_clean
GROUP BY interest
ORDER BY clients DESC;

-- Q8. How long since the last contact?
SELECT contact_recency, COUNT(*) AS clients, SUM(segment = '1 Email ready') AS email_ready
FROM clients_clean
GROUP BY contact_recency
ORDER BY contact_recency;

-- Q9. The first campaign: consent given, no contact for a year or never, by language and interest
SELECT language, interest, clients FROM v_relaunch_priority;

-- Q10. Sign-ups per year
SELECT SUBSTR(signup_date, 1, 4) AS year, COUNT(*) AS clients
FROM clients_clean
WHERE signup_date IS NOT NULL
GROUP BY year
ORDER BY year;
