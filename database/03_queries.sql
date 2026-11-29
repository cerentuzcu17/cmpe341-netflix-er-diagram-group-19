 -- Netflix ER Diagram - Group 19
-- Run after creating and loading the database:
-- docker compose exec db psql -U netflix -d netflix -f /database/03_queries.sql

-- Query 1: List titles with their genres (JOIN).
SELECT t.title_id, t.title_name, t.content_type, g.genre_name
FROM content_title AS t
JOIN genre_assignment AS ga ON ga.title_id = t.title_id
JOIN genre AS g ON g.genre_id = ga.genre_id
ORDER BY t.title_id, g.genre_name;

-- Query 2: Count active subscriptions per plan (GROUP BY and ORDER BY).
-- LEFT JOIN includes plans with no active subscriptions.
SELECT p.plan_id, p.plan_name, p.monthly_price,
       COUNT(s.subscription_id) AS active_subscriptions
FROM subscription_plan AS p
LEFT JOIN subscription AS s ON s.plan_id = p.plan_id AND s.status = 'active'
GROUP BY p.plan_id, p.plan_name, p.monthly_price
ORDER BY active_subscriptions DESC, p.monthly_price DESC, p.plan_id;

-- Query 3: Find titles with above-average viewing records (subquery).
-- The average includes titles with no viewing records.
SELECT t.title_id, t.title_name, t.content_type,
       COUNT(v.history_id) AS viewing_records
FROM content_title AS t
LEFT JOIN viewing_history AS v ON v.title_id = t.title_id
GROUP BY t.title_id, t.title_name, t.content_type
HAVING COUNT(v.history_id) > (
    SELECT AVG(records)
    FROM (
        SELECT COUNT(v2.history_id) AS records
        FROM content_title AS t2
        LEFT JOIN viewing_history AS v2 ON v2.title_id = t2.title_id
        GROUP BY t2.title_id
    ) AS title_counts
)
ORDER BY viewing_records DESC, t.title_id;
