-- 04_marketing_views.sql
-- What the marketing team can do with the clean base.

-- Who can be contacted, and how
DROP VIEW IF EXISTS v_segment_summary;
CREATE VIEW v_segment_summary AS
SELECT
    segment,
    COUNT(*)                                                          AS clients,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM clients_clean), 1) AS pct_of_base
FROM clients_clean
GROUP BY segment
ORDER BY segment;

-- The list an e-mail campaign can use straight away: valid address and consent given
DROP VIEW IF EXISTS v_mailing_list;
CREATE VIEW v_mailing_list AS
SELECT client_id, first_name, last_name, email, language, region, interest, last_contact_date, contact_recency
FROM clients_clean
WHERE segment = '1 Email ready'
ORDER BY language, interest, last_name;

-- First campaign to send: people who agreed to be contacted and have heard nothing for a year, or never
DROP VIEW IF EXISTS v_relaunch_priority;
CREATE VIEW v_relaunch_priority AS
SELECT language, interest, COUNT(*) AS clients
FROM clients_clean
WHERE segment = '1 Email ready' AND contact_recency IN ('3 Over 12 months', '4 Never contacted')
GROUP BY language, interest
ORDER BY clients DESC;

-- Clients to call because no usable e-mail address is known
DROP VIEW IF EXISTS v_phone_list;
CREATE VIEW v_phone_list AS
SELECT client_id, first_name, last_name, phone, language, region, interest
FROM clients_clean
WHERE segment = '3 Phone follow-up'
ORDER BY language, last_name;
