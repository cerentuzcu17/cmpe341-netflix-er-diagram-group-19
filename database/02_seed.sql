-- Netflix ER Diagram - Group 19
-- Educational sample catalog; not current Netflix availability.
-- Accounts and prices are fictional. Episode details and age ratings are sample values.
-- Demo logins: admin_demo / AdminDemo#2026, user_demo / UserDemo#2026
-- Other demo users: ViewerDemo#2026

SET client_encoding = 'UTF8';

BEGIN;

-- account

INSERT INTO account (account_id, username, email, password_hash, role, created_at) VALUES
    (1, 'admin_demo', 'admin_demo@example.com',
     '$argon2id$v=19$m=65536,t=3,p=4$acIgZMgqWetmgFu7ypOPOw$9bEzoP9Gl+NRDJN5n1HIXeqlBM8g08EvTNOXemzsLTM',
     'admin', '2025-09-01 10:00:00+03'),
    (2, 'user_demo', 'user_demo@example.com',
     '$argon2id$v=19$m=65536,t=3,p=4$xbjbydxOMnP6zCAnp2+8Qw$k92dgQbdUOmzQwlU2P5zBH4cNkf1BNO/rxOdVHXpj/E',
     'user', '2025-09-03 18:25:00+03'),
    (3, 'ece_demo', 'ece_demo@example.com',
     '$argon2id$v=19$m=65536,t=3,p=4$a+s6g/Tq7dL9lIYMU50SuA$X9sT2UYLlvzJ95ybFF8DT1NUoPA/12FZrpSLzVc7Qbs',
     'user', '2025-10-12 21:04:00+03'),
    (4, 'mert_demo', 'mert_demo@example.com',
     '$argon2id$v=19$m=65536,t=3,p=4$XxGUUDgY5dgd20AXeeeMYA$hxykvBV6W7lcxvY1KY+CaK1I1KSS+o6I/UNmjKgdXsg',
     'user', '2025-11-01 09:40:00+03'),
    (5, 'zeynep_demo', 'zeynep_demo@example.com',
     '$argon2id$v=19$m=65536,t=3,p=4$SjlXyOW/jt0WdYgJBiy1Yw$Y3MOvZbaXAKNA7HJmC9388fkPekuVVHQ+jC8jM9b/z0',
     'user', '2026-01-15 20:10:00+03'),
    (6, 'can_demo', 'can_demo@example.com',
     '$argon2id$v=19$m=65536,t=3,p=4$EO24bEGm9qrv0CXqDrnkiQ$CujR/emoRaKyvT/+DcYHzSu5tZ2UyPnQBnv5tDfl2Og',
     'user', '2025-12-01 12:30:00+03'),
    (7, 'elif_demo', 'elif_demo@example.com',
     '$argon2id$v=19$m=65536,t=3,p=4$nJ/h3O/dRaMtTQlOcnV5IQ$ulm7Vucr4AiYVYv8RmLnspMFNWmMAAmnhCfrooQkaDo',
     'user', '2026-04-08 17:45:00+03');

-- profile

INSERT INTO profile (profile_id, account_id, profile_name, max_age_restriction) VALUES
    (1, 2, 'Deniz', 18),
    (2, 2, 'Selin', 16),
    (3, 2, 'Kids', 7),
    (4, 3, 'Ece', 18),
    (5, 3, 'Aile', 13),
    (6, 4, 'Mert', 16),
    (7, 5, 'Zeynep', 18),
    (8, 6, 'Can', 16),
    (9, 7, 'Elif', 13);

-- subscription_plan (fictional prices in TRY)

INSERT INTO subscription_plan (plan_id, plan_name, monthly_price, video_quality, max_streams) VALUES
    (1, 'Mobile', 99.99, 'SD (480p)', 1),
    (2, 'Basic', 149.99, 'HD (720p)', 1),
    (3, 'Standard', 229.99, 'Full HD (1080p)', 2),
    (4, 'Premium', 299.99, 'Ultra HD (4K)', 4);

-- subscription

INSERT INTO subscription (subscription_id, account_id, plan_id, start_date, end_date, status) VALUES
    (1, 2, 2, '2025-09-03', '2026-03-03', 'expired'),
    (2, 2, 4, '2026-03-03', NULL, 'active'),
    (3, 3, 3, '2025-10-12', NULL, 'active'),
    (4, 4, 3, '2025-11-01', '2026-05-01', 'cancelled'),
    (5, 4, 2, '2026-06-01', NULL, 'active'),
    (6, 5, 1, '2026-01-15', '2026-04-15', 'cancelled'),
    (7, 5, 4, '2026-04-15', NULL, 'active'),
    (8, 6, 3, '2025-12-01', '2026-11-01', 'expired'),
    (9, 7, 3, '2026-04-08', NULL, 'active');

-- content_title

INSERT INTO content_title (title_id, title_name, description, content_type, release_year, age_restriction, movie_duration_seconds) VALUES
    (1, 'Aşk 101',
     'A group of misfit students in 1990s Türkiye plan a matchmaking scheme to keep their favourite teacher at school.',
     'series', 2020, 13, NULL),
    (2, 'Şahmaran',
     'A lecturer travels to Adana looking for answers about her family and is drawn into the legend of the serpent queen.',
     'series', 2023, 16, NULL),
    (3, 'Zeytin Ağacı',
     'Three close friends facing hard news spend time in an Aegean town and try an unusual kind of family therapy.',
     'series', 2022, 16, NULL),
    (4, 'Pera Palas''ta Gece Yarısı',
     'A journalist at Istanbul''s Pera Palace Hotel finds herself in 1919, in the middle of a plot that could change history.',
     'series', 2022, 13, NULL),
    (5, 'Kuş Uçuşu',
     'A young woman joins a television news channel, determined to work alongside the anchor she has admired for years.',
     'series', 2023, 16, NULL),
    (6, 'Terzi',
     'A celebrated Istanbul tailor guards a dangerous family secret while sewing a wedding dress for his best friend''s fiancée.',
     'series', 2023, 16, NULL),
    (7, 'Aşk Taktikleri',
     'A fashion blogger and an advertising executive bet on which of them can make the other fall in love first.',
     'movie', 2022, 13, 5940),
    (8, 'İstanbul İçin Son Çağrı',
     'Two strangers meet after a luggage mix-up at a New York airport and spend an unexpected night in the city.',
     'movie', 2023, 16, 5460),
    (9, 'Dark',
     'A child''s disappearance in a small German town exposes connections between four families across several generations.',
     'series', 2017, 16, NULL),
    (10, 'Maxton Hall',
     'A scholarship student at an elite British school clashes with the heir of a wealthy family.',
     'series', 2024, 13, NULL),
    (11, 'How to Sell Drugs Online (Fast)',
     'A high-school student starts an online business from his bedroom to win back his girlfriend.',
     'series', 2019, 16, NULL),
    (12, 'Kleo',
     'A former East German agent is released from prison after the fall of the Wall and goes after the people who betrayed her.',
     'series', 2022, 18, NULL),
    (13, 'The Empress',
     'Young Elisabeth marries Emperor Franz Joseph and pushes back against the strict rules of the Viennese court.',
     'series', 2022, 16, NULL),
    (14, 'Emily in Paris',
     'A marketing executive from Chicago moves to Paris for work and has to learn a new city, language and office.',
     'series', 2020, 13, NULL),
    (15, 'Bridgerton',
     'The siblings of a large family in Regency-era London navigate the marriage season and its gossip.',
     'series', 2020, 16, NULL),
    (16, 'Gossip Girl',
     'An anonymous blogger follows the private lives of privileged teenagers on Manhattan''s Upper East Side.',
     'series', 2007, 16, NULL),
    (17, 'Gilmore Girls',
     'A young mother and her studious daughter share coffee, quick conversation and small-town life in Connecticut.',
     'series', 2000, 7, NULL),
    (18, 'Sex and the City',
     'A columnist and her three closest friends talk about relationships, careers and fashion in New York.',
     'series', 1998, 18, NULL),
    (19, 'The Devil Wears Prada',
     'A recent graduate becomes the assistant of a powerful and demanding fashion magazine editor.',
     'movie', 2006, 13, 6540),
    (20, 'Legally Blonde',
     'A sorority president follows her ex-boyfriend to Harvard Law School and discovers she belongs there.',
     'movie', 2001, 7, 5760),
    (21, 'The Princess Diaries',
     'A shy San Francisco teenager learns that she is heir to the throne of a small European country.',
     'movie', 2001, 0, 6900),
    (22, 'The Bold Type',
     'Three friends build their careers at a women''s magazine in New York.',
     'series', 2017, 16, NULL),
    (23, 'To All the Boys I''ve Loved Before',
     'A teenager''s secret love letters are mailed to every boy she has ever had a crush on.',
     'movie', 2018, 13, 5940),
    (24, 'Nobody Wants This',
     'An outspoken podcast host and a newly single rabbi fall for each other despite their very different worlds.',
     'series', 2024, 16, NULL),
    (25, 'Love Is Blind',
     'Singles date through a wall and decide whether to get engaged before they ever meet in person.',
     'series', 2020, 16, NULL),
    (26, 'Too Hot to Handle',
     'Singles at a beach retreat lose prize money every time they break a strict no-touching rule.',
     'series', 2020, 18, NULL),
    (27, 'Selling Sunset',
     'Agents at a Los Angeles brokerage sell luxury homes while handling office rivalries.',
     'series', 2019, 13, NULL),
    (28, 'The Parisian Agency',
     'A family-run agency sells exceptional properties in Paris and along the French coast.',
     'series', 2021, 7, NULL),
    (29, 'Next in Fashion',
     'Designers compete in themed challenges for the chance to launch their own collection.',
     'series', 2020, 7, NULL),
    (30, 'Dubai Bling',
     'A circle of wealthy friends in Dubai shows off its businesses, parties and disagreements.',
     'series', 2022, 13, NULL),
    (31, 'The Ultimatum: Marry or Move On',
     'Couples at a turning point swap partners for a trial period before deciding whether to marry.',
     'series', 2022, 16, NULL),
    (32, 'Stranger Things',
     'A boy''s disappearance in a small Indiana town leads his friends to secret experiments and a mysterious girl.',
     'series', 2016, 16, NULL),
    (33, 'Wednesday',
     'Wednesday Addams investigates a series of murders while settling in at Nevermore Academy.',
     'series', 2022, 13, NULL),
    (34, 'The Queen''s Gambit',
     'An orphan with a gift for chess rises through the competitive world of the game in the 1950s and 60s.',
     'series', 2020, 16, NULL),
    (35, 'Black Mirror',
     'Standalone stories about technology and the unexpected ways it changes people''s lives.',
     'series', 2011, 18, NULL),
    (36, 'Interstellar',
     'A former pilot joins a mission through a wormhole to find a new home for humanity.',
     'movie', 2014, 13, 10140),
    (37, 'Inception',
     'A thief who steals secrets from dreams is hired to plant an idea instead.',
     'movie', 2010, 13, 8880),
    (38, 'The Crown',
     'The reign of Queen Elizabeth II, from the first years of her rule to modern times.',
     'series', 2016, 16, NULL);

-- episode

INSERT INTO episode (episode_id, series_title_id, episode_title, season_number, episode_number, duration_seconds) VALUES
    (1, 1, 'Episode 1', 1, 1, 2880),  -- Aşk 101
    (2, 1, 'Episode 2', 1, 2, 3060),  -- Aşk 101
    (3, 1, 'Episode 3', 1, 3, 2700),  -- Aşk 101
    (4, 1, 'Episode 4', 1, 4, 2880),  -- Aşk 101
    (5, 1, 'Episode 1', 2, 1, 2880),  -- Aşk 101
    (6, 1, 'Episode 2', 2, 2, 3060),  -- Aşk 101
    (7, 1, 'Episode 3', 2, 3, 2700),  -- Aşk 101
    (8, 2, 'Episode 1', 1, 1, 2700),  -- Şahmaran
    (9, 2, 'Episode 2', 1, 2, 2880),  -- Şahmaran
    (10, 2, 'Episode 3', 1, 3, 2520),  -- Şahmaran
    (11, 4, 'Episode 1', 1, 1, 2820),  -- Pera Palas'ta Gece Yarısı
    (12, 4, 'Episode 2', 1, 2, 3000),  -- Pera Palas'ta Gece Yarısı
    (13, 4, 'Episode 3', 1, 3, 2640),  -- Pera Palas'ta Gece Yarısı
    (14, 9, 'Episode 1', 1, 1, 3300),  -- Dark
    (15, 9, 'Episode 2', 1, 2, 3480),  -- Dark
    (16, 9, 'Episode 3', 1, 3, 3120),  -- Dark
    (17, 9, 'Episode 4', 1, 4, 3300),  -- Dark
    (18, 9, 'Episode 1', 2, 1, 3300),  -- Dark
    (19, 9, 'Episode 2', 2, 2, 3480),  -- Dark
    (20, 9, 'Episode 3', 2, 3, 3120),  -- Dark
    (21, 9, 'Episode 1', 3, 1, 3300),  -- Dark
    (22, 9, 'Episode 2', 3, 2, 3480),  -- Dark
    (23, 13, 'Episode 1', 1, 1, 3480),  -- The Empress
    (24, 13, 'Episode 2', 1, 2, 3660),  -- The Empress
    (25, 13, 'Episode 3', 1, 3, 3300),  -- The Empress
    (26, 14, 'Episode 1', 1, 1, 1980),  -- Emily in Paris
    (27, 14, 'Episode 2', 1, 2, 2160),  -- Emily in Paris
    (28, 14, 'Episode 3', 1, 3, 1800),  -- Emily in Paris
    (29, 14, 'Episode 4', 1, 4, 1980),  -- Emily in Paris
    (30, 14, 'Episode 1', 2, 1, 1980),  -- Emily in Paris
    (31, 14, 'Episode 2', 2, 2, 2160),  -- Emily in Paris
    (32, 14, 'Episode 3', 2, 3, 1800),  -- Emily in Paris
    (33, 15, 'Episode 1', 1, 1, 3780),  -- Bridgerton
    (34, 15, 'Episode 2', 1, 2, 3960),  -- Bridgerton
    (35, 15, 'Episode 3', 1, 3, 3600),  -- Bridgerton
    (36, 15, 'Episode 1', 2, 1, 3780),  -- Bridgerton
    (37, 15, 'Episode 2', 2, 2, 3960),  -- Bridgerton
    (38, 15, 'Episode 3', 2, 3, 3600),  -- Bridgerton
    (39, 25, 'Episode 1', 1, 1, 3060),  -- Love Is Blind
    (40, 25, 'Episode 2', 1, 2, 3240),  -- Love Is Blind
    (41, 25, 'Episode 3', 1, 3, 2880),  -- Love Is Blind
    (42, 32, 'Episode 1', 1, 1, 3180),  -- Stranger Things
    (43, 32, 'Episode 2', 1, 2, 3360),  -- Stranger Things
    (44, 32, 'Episode 3', 1, 3, 3000),  -- Stranger Things
    (45, 32, 'Episode 4', 1, 4, 3180),  -- Stranger Things
    (46, 33, 'Episode 1', 1, 1, 3060),  -- Wednesday
    (47, 33, 'Episode 2', 1, 2, 3240),  -- Wednesday
    (48, 33, 'Episode 3', 1, 3, 2880),  -- Wednesday
    (49, 33, 'Episode 4', 1, 4, 3060);  -- Wednesday

-- genre

INSERT INTO genre (genre_id, genre_name) VALUES
    (1, 'Drama'),
    (2, 'Romance'),
    (3, 'Comedy'),
    (4, 'Reality TV'),
    (5, 'Sci-Fi & Fantasy'),
    (6, 'Thriller'),
    (7, 'Historical'),
    (8, 'Teen'),
    (9, 'Fashion & Lifestyle'),
    (10, 'Mystery');

-- genre_assignment

INSERT INTO genre_assignment (title_id, genre_id) VALUES
    (1, 1), (1, 2), (1, 8),  -- Aşk 101
    (2, 1), (2, 2), (2, 5),  -- Şahmaran
    (3, 1),  -- Zeytin Ağacı
    (4, 5), (4, 7), (4, 10),  -- Pera Palas'ta Gece Yarısı
    (5, 1),  -- Kuş Uçuşu
    (6, 1), (6, 6),  -- Terzi
    (7, 2), (7, 3), (7, 9),  -- Aşk Taktikleri
    (8, 1), (8, 2),  -- İstanbul İçin Son Çağrı
    (9, 5), (9, 6), (9, 10),  -- Dark
    (10, 1), (10, 2), (10, 8),  -- Maxton Hall
    (11, 3), (11, 8),  -- How to Sell Drugs Online (Fast)
    (12, 6), (12, 7),  -- Kleo
    (13, 1), (13, 2), (13, 7),  -- The Empress
    (14, 2), (14, 3), (14, 9),  -- Emily in Paris
    (15, 1), (15, 2), (15, 7),  -- Bridgerton
    (16, 1), (16, 8), (16, 9),  -- Gossip Girl
    (17, 1), (17, 3),  -- Gilmore Girls
    (18, 2), (18, 3), (18, 9),  -- Sex and the City
    (19, 1), (19, 3), (19, 9),  -- The Devil Wears Prada
    (20, 2), (20, 3),  -- Legally Blonde
    (21, 2), (21, 3), (21, 8),  -- The Princess Diaries
    (22, 1), (22, 3), (22, 9),  -- The Bold Type
    (23, 2), (23, 3), (23, 8),  -- To All the Boys I've Loved Before
    (24, 2), (24, 3),  -- Nobody Wants This
    (25, 2), (25, 4),  -- Love Is Blind
    (26, 2), (26, 4),  -- Too Hot to Handle
    (27, 4), (27, 9),  -- Selling Sunset
    (28, 4), (28, 9),  -- The Parisian Agency
    (29, 4), (29, 9),  -- Next in Fashion
    (30, 4), (30, 9),  -- Dubai Bling
    (31, 2), (31, 4),  -- The Ultimatum: Marry or Move On
    (32, 5), (32, 6), (32, 8),  -- Stranger Things
    (33, 3), (33, 8), (33, 10),  -- Wednesday
    (34, 1),  -- The Queen's Gambit
    (35, 5), (35, 6),  -- Black Mirror
    (36, 1), (36, 5),  -- Interstellar
    (37, 5), (37, 6),  -- Inception
    (38, 1), (38, 7);  -- The Crown

-- watchlist_item

INSERT INTO watchlist_item (profile_id, title_id, date_added) VALUES
    (1, 2, '2026-11-02'),  -- Şahmaran
    (1, 12, '2026-10-28'),  -- Kleo
    (1, 27, '2026-10-15'),  -- Selling Sunset
    (1, 19, '2026-09-30'),  -- The Devil Wears Prada
    (1, 15, '2026-09-21'),  -- Bridgerton
    (2, 25, '2026-11-10'),  -- Love Is Blind
    (2, 10, '2026-11-05'),  -- Maxton Hall
    (3, 21, '2026-10-01'),  -- The Princess Diaries
    (3, 17, '2026-10-01'),  -- Gilmore Girls
    (4, 24, '2026-11-20'),  -- Nobody Wants This
    (4, 6, '2026-11-11'),  -- Terzi
    (5, 29, '2026-11-03'),  -- Next in Fashion
    (6, 34, '2026-10-19'),  -- The Queen's Gambit
    (7, 30, '2026-11-14'),  -- Dubai Bling
    (7, 3, '2026-11-01'),  -- Zeytin Ağacı
    (9, 10, '2026-11-21'),  -- Maxton Hall
    (9, 27, '2026-11-22');  -- Selling Sunset

-- viewing_history (progress in seconds; equal to the duration when finished)

INSERT INTO viewing_history (history_id, profile_id, title_id, episode_id, progress_seconds, viewed_at) VALUES
    (1, 1, 9, 14, 3300, '2026-11-20 21:05:00+03'),  -- Deniz: Dark S1E1
    (2, 1, 9, 15, 1260, '2026-11-21 22:10:00+03'),  -- Deniz: Dark S1E2
    (3, 1, 14, 26, 1980, '2026-11-18 19:30:00+03'),  -- Deniz: Emily in Paris S1E1
    (4, 1, 14, 27, 2160, '2026-11-18 20:05:00+03'),  -- Deniz: Emily in Paris S1E2
    (5, 1, 14, 28, 900, '2026-11-18 20:45:00+03'),  -- Deniz: Emily in Paris S1E3
    (6, 1, 19, NULL, 3900, '2026-11-24 23:00:00+03'),  -- Deniz: The Devil Wears Prada
    (7, 1, 2, 8, 1500, '2026-11-25 20:45:00+03'),  -- Deniz: Şahmaran S1E1
    (8, 1, 36, NULL, 10140, '2026-11-02 20:00:00+03'),  -- Deniz: Interstellar
    (9, 1, 36, NULL, 2400, '2026-11-22 21:00:00+03'),  -- Deniz: Interstellar
    (10, 1, 25, 39, 3060, '2026-11-10 21:00:00+03'),  -- Deniz: Love Is Blind S1E1
    (11, 2, 25, 39, 3060, '2026-11-22 21:00:00+03'),  -- Selin: Love Is Blind S1E1
    (12, 2, 25, 40, 900, '2026-11-23 21:30:00+03'),  -- Selin: Love Is Blind S1E2
    (13, 2, 7, NULL, 5940, '2026-11-15 22:00:00+03'),  -- Selin: Aşk Taktikleri
    (14, 2, 14, 26, 1200, '2026-11-26 18:10:00+03'),  -- Selin: Emily in Paris S1E1
    (15, 2, 1, 1, 2880, '2026-11-12 20:00:00+03'),  -- Selin: Aşk 101 S1E1
    (16, 2, 1, 2, 3060, '2026-11-13 20:00:00+03'),  -- Selin: Aşk 101 S1E2
    (17, 2, 1, 3, 1800, '2026-11-14 20:30:00+03'),  -- Selin: Aşk 101 S1E3
    (18, 3, 21, NULL, 2400, '2026-11-23 16:00:00+03'),  -- Kids: The Princess Diaries
    (19, 3, 20, NULL, 5760, '2026-11-16 15:00:00+03'),  -- Kids: Legally Blonde
    (20, 4, 33, 46, 3060, '2026-11-19 20:00:00+03'),  -- Ece: Wednesday S1E1
    (21, 4, 33, 47, 3240, '2026-11-20 20:00:00+03'),  -- Ece: Wednesday S1E2
    (22, 4, 15, 33, 2100, '2026-11-25 22:15:00+03'),  -- Ece: Bridgerton S1E1
    (23, 4, 9, 14, 3300, '2026-11-12 22:40:00+03'),  -- Ece: Dark S1E1
    (24, 4, 8, NULL, 5460, '2026-11-08 21:00:00+03'),  -- Ece: İstanbul İçin Son Çağrı
    (25, 5, 21, NULL, 6900, '2026-11-10 17:00:00+03'),  -- Aile: The Princess Diaries
    (26, 6, 32, 42, 3180, '2026-11-14 21:00:00+03'),  -- Mert: Stranger Things S1E1
    (27, 6, 32, 43, 1700, '2026-11-15 21:00:00+03'),  -- Mert: Stranger Things S1E2
    (28, 6, 37, NULL, 4200, '2026-11-26 22:30:00+03'),  -- Mert: Inception
    (29, 6, 9, 14, 3300, '2026-11-03 22:00:00+03'),  -- Mert: Dark S1E1
    (30, 7, 14, 26, 1980, '2026-11-01 19:00:00+03'),  -- Zeynep: Emily in Paris S1E1
    (31, 7, 15, 33, 3780, '2026-11-05 21:00:00+03'),  -- Zeynep: Bridgerton S1E1
    (32, 7, 15, 34, 2000, '2026-11-06 21:00:00+03'),  -- Zeynep: Bridgerton S1E2
    (33, 7, 4, 11, 2820, '2026-11-09 20:00:00+03'),  -- Zeynep: Pera Palas'ta Gece Yarısı S1E1
    (34, 7, 13, 23, 1600, '2026-11-11 22:00:00+03'),  -- Zeynep: The Empress S1E1
    (35, 7, 36, NULL, 10140, '2026-10-25 20:00:00+03'),  -- Zeynep: Interstellar
    (36, 8, 9, 14, 3300, '2026-10-20 21:00:00+03'),  -- Can: Dark S1E1
    (37, 8, 9, 15, 3480, '2026-10-21 21:00:00+03'),  -- Can: Dark S1E2
    (38, 8, 9, 16, 1500, '2026-10-22 21:00:00+03'),  -- Can: Dark S1E3
    (39, 9, 33, 46, 3060, '2026-11-21 19:00:00+03'),  -- Elif: Wednesday S1E1
    (40, 9, 14, 26, 1980, '2026-11-22 19:30:00+03'),  -- Elif: Emily in Paris S1E1
    (41, 9, 23, NULL, 5940, '2026-11-18 20:00:00+03');  -- Elif: To All the Boys I've Loved Before

-- Reset SERIAL sequences after inserting explicit IDs.
SELECT setval(pg_get_serial_sequence('account', 'account_id'), MAX(account_id)) FROM account;
SELECT setval(pg_get_serial_sequence('profile', 'profile_id'), MAX(profile_id)) FROM profile;
SELECT setval(pg_get_serial_sequence('subscription_plan', 'plan_id'), MAX(plan_id)) FROM subscription_plan;
SELECT setval(pg_get_serial_sequence('subscription', 'subscription_id'), MAX(subscription_id)) FROM subscription;
SELECT setval(pg_get_serial_sequence('content_title', 'title_id'), MAX(title_id)) FROM content_title;
SELECT setval(pg_get_serial_sequence('episode', 'episode_id'), MAX(episode_id)) FROM episode;
SELECT setval(pg_get_serial_sequence('genre', 'genre_id'), MAX(genre_id)) FROM genre;
SELECT setval(pg_get_serial_sequence('viewing_history', 'history_id'), MAX(history_id)) FROM viewing_history;

COMMIT;
