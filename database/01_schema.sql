-- Netflix ER Diagram - Group 19
-- Durations and progress are stored in seconds.
-- Trigger locking assumes READ COMMITTED isolation (PostgreSQL default).
-- \S requires non-whitespace text; NaN is not a valid price.

SET client_encoding = 'UTF8';

-- Tables

CREATE TABLE account (
    account_id    SERIAL PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE CHECK (username ~ '\S'),
    email         TEXT NOT NULL UNIQUE CHECK (email ~ '\S'),
    password_hash TEXT NOT NULL CHECK (password_hash ~ '\S'),
    role          TEXT NOT NULL CHECK (role IN ('admin', 'user')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE profile (
    profile_id          SERIAL PRIMARY KEY,
    account_id          INTEGER NOT NULL REFERENCES account (account_id) ON DELETE CASCADE,
    profile_name        TEXT NOT NULL CHECK (profile_name ~ '\S'),
    max_age_restriction SMALLINT NOT NULL CHECK (max_age_restriction IN (0, 7, 13, 16, 18))
);

CREATE TABLE subscription_plan (
    plan_id       SERIAL PRIMARY KEY,
    plan_name     TEXT NOT NULL UNIQUE CHECK (plan_name ~ '\S'),
    monthly_price NUMERIC(8, 2) NOT NULL CHECK (monthly_price >= 0 AND monthly_price <> 'NaN'),
    video_quality TEXT NOT NULL CHECK (video_quality ~ '\S'),
    max_streams   SMALLINT NOT NULL CHECK (max_streams > 0)
);

CREATE TABLE subscription (
    subscription_id SERIAL PRIMARY KEY,
    account_id      INTEGER NOT NULL REFERENCES account (account_id) ON DELETE CASCADE,
    plan_id         INTEGER NOT NULL REFERENCES subscription_plan (plan_id) ON DELETE RESTRICT,
    start_date      DATE NOT NULL,
    end_date        DATE CHECK (end_date > start_date),
    status          TEXT NOT NULL CHECK (status IN ('active', 'cancelled', 'expired'))
);

CREATE TABLE content_title (
    title_id               SERIAL PRIMARY KEY,
    title_name             TEXT NOT NULL CHECK (title_name ~ '\S'),
    description            TEXT NOT NULL CHECK (description ~ '\S'),
    content_type           TEXT NOT NULL CHECK (content_type IN ('movie', 'series')),
    release_year           SMALLINT NOT NULL CHECK (release_year > 0),
    age_restriction        SMALLINT NOT NULL CHECK (age_restriction IN (0, 7, 13, 16, 18)),
    movie_duration_seconds INTEGER,
    -- CHECK accepts UNKNOWN, so movies need an explicit NOT NULL check.
    CHECK (
        (content_type = 'movie' AND movie_duration_seconds IS NOT NULL AND movie_duration_seconds > 0)
        OR (content_type = 'series' AND movie_duration_seconds IS NULL)
    )
);

CREATE TABLE episode (
    episode_id       SERIAL PRIMARY KEY,
    series_title_id  INTEGER NOT NULL REFERENCES content_title (title_id) ON DELETE CASCADE,
    episode_title    TEXT NOT NULL CHECK (episode_title ~ '\S'),
    season_number    INTEGER NOT NULL CHECK (season_number > 0),
    episode_number   INTEGER NOT NULL CHECK (episode_number > 0),
    duration_seconds INTEGER NOT NULL CHECK (duration_seconds > 0),
    UNIQUE (series_title_id, season_number, episode_number),
    -- Required by the composite foreign key in viewing_history.
    UNIQUE (series_title_id, episode_id)
);

CREATE TABLE genre (
    genre_id   SERIAL PRIMARY KEY,
    genre_name TEXT NOT NULL UNIQUE CHECK (genre_name ~ '\S')
);

CREATE TABLE genre_assignment (
    title_id INTEGER NOT NULL REFERENCES content_title (title_id) ON DELETE CASCADE,
    genre_id INTEGER NOT NULL REFERENCES genre (genre_id) ON DELETE CASCADE,
    PRIMARY KEY (title_id, genre_id)
);

CREATE TABLE watchlist_item (
    profile_id INTEGER NOT NULL REFERENCES profile (profile_id) ON DELETE CASCADE,
    title_id   INTEGER NOT NULL REFERENCES content_title (title_id) ON DELETE CASCADE,
    date_added DATE NOT NULL DEFAULT CURRENT_DATE,
    PRIMARY KEY (profile_id, title_id)
);

CREATE TABLE viewing_history (
    history_id       SERIAL PRIMARY KEY,
    profile_id       INTEGER NOT NULL REFERENCES profile (profile_id) ON DELETE CASCADE,
    title_id         INTEGER NOT NULL REFERENCES content_title (title_id) ON DELETE CASCADE,
    episode_id       INTEGER,
    progress_seconds INTEGER NOT NULL CHECK (progress_seconds >= 0),
    viewed_at        TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- MATCH SIMPLE allows NULL episode_id for movies.
    FOREIGN KEY (title_id, episode_id) REFERENCES episode (series_title_id, episode_id) ON DELETE CASCADE
);

-- Indexes

-- At most one active subscription per account.
CREATE UNIQUE INDEX subscription_one_active_per_account ON subscription (account_id) WHERE status = 'active';

-- Indexes for foreign keys and viewing history queries.
CREATE INDEX profile_account_id_idx ON profile (account_id);
CREATE INDEX subscription_account_id_idx ON subscription (account_id);
CREATE INDEX subscription_plan_id_idx ON subscription (plan_id);
CREATE INDEX genre_assignment_genre_id_idx ON genre_assignment (genre_id);
CREATE INDEX watchlist_item_title_id_idx ON watchlist_item (title_id);
CREATE INDEX viewing_history_profile_viewed_idx ON viewing_history (profile_id, viewed_at DESC);
CREATE INDEX viewing_history_title_episode_idx ON viewing_history (title_id, episode_id);

-- Triggers

-- Limit profiles to five per account, including concurrent inserts and moves.
CREATE FUNCTION check_profile_limit() RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'UPDATE' AND NEW.account_id = OLD.account_id THEN
        RETURN NEW;
    END IF;

    -- Lock the account before counting profiles.
    PERFORM 1 FROM account WHERE account_id = NEW.account_id FOR NO KEY UPDATE;

    IF (SELECT count(*) FROM profile WHERE account_id = NEW.account_id) >= 5 THEN
        RAISE EXCEPTION 'An account can have at most 5 profiles.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER profile_limit
    BEFORE INSERT OR UPDATE OF account_id ON profile
    FOR EACH ROW EXECUTE FUNCTION check_profile_limit();

-- Episodes must belong to a series; updates must preserve viewing records.
CREATE FUNCTION check_episode() RETURNS TRIGGER AS $$
DECLARE
    parent_type TEXT;
BEGIN
    SELECT content_type INTO parent_type
    FROM content_title WHERE title_id = NEW.series_title_id
    FOR SHARE;

    IF parent_type IS DISTINCT FROM 'series' THEN
        RAISE EXCEPTION 'Episodes can only be added to a series.';
    END IF;

    IF TG_OP = 'UPDATE' THEN
        IF NEW.series_title_id <> OLD.series_title_id
           AND EXISTS (SELECT 1 FROM viewing_history WHERE episode_id = OLD.episode_id) THEN
            RAISE EXCEPTION 'This episode has viewing records and cannot be moved to another series.';
        END IF;

        IF NEW.duration_seconds < OLD.duration_seconds
           AND EXISTS (SELECT 1 FROM viewing_history
                       WHERE episode_id = OLD.episode_id
                         AND progress_seconds > NEW.duration_seconds) THEN
            RAISE EXCEPTION 'The duration is shorter than recorded viewing progress for this episode.';
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER episode_rules
    BEFORE INSERT OR UPDATE ON episode
    FOR EACH ROW EXECUTE FUNCTION check_episode();

-- Prevent type and duration changes that invalidate existing records.
CREATE FUNCTION check_content_title_update() RETURNS TRIGGER AS $$
BEGIN
    IF NEW.content_type <> OLD.content_type
       AND (EXISTS (SELECT 1 FROM episode WHERE series_title_id = OLD.title_id)
            OR EXISTS (SELECT 1 FROM viewing_history WHERE title_id = OLD.title_id)) THEN
        RAISE EXCEPTION 'The content type cannot change while the title has episodes or viewing records.';
    END IF;

    IF NEW.movie_duration_seconds < OLD.movie_duration_seconds
       AND EXISTS (SELECT 1 FROM viewing_history
                   WHERE title_id = OLD.title_id
                     AND progress_seconds > NEW.movie_duration_seconds) THEN
        RAISE EXCEPTION 'The duration is shorter than recorded viewing progress for this movie.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER content_title_rules
    BEFORE UPDATE ON content_title
    FOR EACH ROW EXECUTE FUNCTION check_content_title_update();

-- Check episode ownership and progress; lock rows against concurrent updates.
CREATE FUNCTION check_viewing_history() RETURNS TRIGGER AS $$
DECLARE
    title_type     TEXT;
    movie_duration INTEGER;
    episode_series INTEGER;
    episode_length INTEGER;
BEGIN
    SELECT content_type, movie_duration_seconds INTO title_type, movie_duration
    FROM content_title WHERE title_id = NEW.title_id
    FOR SHARE;

    IF NOT FOUND THEN
        RETURN NEW;  -- Let the foreign key report a missing title.
    END IF;

    IF title_type = 'movie' THEN
        IF NEW.episode_id IS NOT NULL THEN
            RAISE EXCEPTION 'A movie viewing record cannot refer to an episode.';
        ELSIF NEW.progress_seconds > movie_duration THEN
            RAISE EXCEPTION 'Progress cannot exceed the movie duration.';
        END IF;
    ELSIF NEW.episode_id IS NULL THEN
        RAISE EXCEPTION 'A series viewing record must refer to an episode.';
    ELSE
        SELECT series_title_id, duration_seconds INTO episode_series, episode_length
        FROM episode WHERE episode_id = NEW.episode_id
        FOR SHARE;

        IF episode_series IS DISTINCT FROM NEW.title_id THEN
            RAISE EXCEPTION 'The episode does not belong to this series.';
        ELSIF NEW.progress_seconds > episode_length THEN
            RAISE EXCEPTION 'Progress cannot exceed the episode duration.';
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER viewing_history_rules
    BEFORE INSERT OR UPDATE ON viewing_history
    FOR EACH ROW EXECUTE FUNCTION check_viewing_history();
