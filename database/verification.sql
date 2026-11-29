-- Netflix ER Diagram - Group 19
-- Run with psql on the freshly seeded local database.
-- Invalid operations should give an ERROR. ROLLBACK undoes row changes,
-- but SERIAL sequences may advance.
-- docker compose exec db psql -U netflix -d netflix -f /database/verification.sql

\set ON_ERROR_STOP off

-- Database structure
SELECT version();
\dt
SELECT COUNT(*) AS total_columns FROM information_schema.columns
WHERE table_schema = 'public';
\d account
\d viewing_history
\d subscription

-- Number of records in each table
SELECT 'account' AS table_name, COUNT(*) AS rows FROM account
UNION ALL SELECT 'profile', COUNT(*) FROM profile
UNION ALL SELECT 'subscription_plan', COUNT(*) FROM subscription_plan
UNION ALL SELECT 'subscription', COUNT(*) FROM subscription
UNION ALL SELECT 'content_title', COUNT(*) FROM content_title
UNION ALL SELECT 'episode', COUNT(*) FROM episode
UNION ALL SELECT 'genre', COUNT(*) FROM genre
UNION ALL SELECT 'genre_assignment', COUNT(*) FROM genre_assignment
UNION ALL SELECT 'watchlist_item', COUNT(*) FROM watchlist_item
UNION ALL SELECT 'viewing_history', COUNT(*) FROM viewing_history;

-- Password hash format (not a password verification test)
SELECT username, role, password_hash LIKE '$argon2id$%' AS argon2id
FROM account ORDER BY account_id;

-- Automatic ID generation (expected success)
BEGIN;
INSERT INTO genre (genre_name) VALUES ('Documentary') RETURNING genre_id;
ROLLBACK;

-- Duplicate username
BEGIN;
INSERT INTO account (username, email, password_hash, role)
VALUES ('user_demo', 'other@example.com', 'x', 'user');
ROLLBACK;

-- Invalid foreign key
BEGIN;
INSERT INTO profile (account_id, profile_name, max_age_restriction)
VALUES (999999, 'Test', 13);
ROLLBACK;

-- Movie without a duration
BEGIN;
INSERT INTO content_title (title_name, description, content_type, release_year, age_restriction)
VALUES ('Test Movie', 'A movie.', 'movie', 2026, 13);
ROLLBACK;

-- Invalid subscription dates
BEGIN;
INSERT INTO subscription (account_id, plan_id, start_date, end_date, status)
VALUES (1, 1, '2026-05-01', '2026-04-01', 'expired');
ROLLBACK;

-- Duplicate genre assignment
BEGIN;
INSERT INTO genre_assignment (title_id, genre_id) VALUES (9, 5);
ROLLBACK;

-- Duplicate watchlist item
BEGIN;
INSERT INTO watchlist_item (profile_id, title_id) VALUES (1, 2);
ROLLBACK;

-- Second active subscription
BEGIN;
INSERT INTO subscription (account_id, plan_id, start_date, status)
VALUES (2, 1, '2026-11-27', 'active');
ROLLBACK;

-- Sixth profile (account 2 starts with three)
BEGIN;
INSERT INTO profile (account_id, profile_name, max_age_restriction)
VALUES (2, 'Four', 13), (2, 'Five', 13);
INSERT INTO profile (account_id, profile_name, max_age_restriction) VALUES (2, 'Six', 13);
ROLLBACK;

-- Episode belonging to a different series
BEGIN;
INSERT INTO viewing_history (profile_id, title_id, episode_id, progress_seconds)
VALUES (1, 9, 26, 10);
ROLLBACK;

-- Progress above movie duration
BEGIN;
INSERT INTO viewing_history (profile_id, title_id, progress_seconds) VALUES (1, 36, 10141);
ROLLBACK;

-- Shorten an episode below existing viewing progress
BEGIN;
UPDATE episode SET duration_seconds = 3000 WHERE episode_id = 14;
ROLLBACK;

-- ON DELETE RESTRICT: subscription plan in use
BEGIN;
DELETE FROM subscription_plan WHERE plan_id = 1;
ROLLBACK;

-- ON DELETE CASCADE: account and its profiles
BEGIN;
SELECT COUNT(*) AS profiles_before FROM profile WHERE account_id = 2;
DELETE FROM account WHERE account_id = 2;
SELECT COUNT(*) AS profiles_after FROM profile WHERE account_id = 2;
ROLLBACK;
