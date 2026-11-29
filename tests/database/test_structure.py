
import pytest

from app.security import verify_password
from tests.conftest import scalar


EXPECTED_COLUMNS = {
    "account": {
        "account_id": "integer",
        "username": "text",
        "email": "text",
        "password_hash": "text",
        "role": "text",
        "created_at": "timestamp with time zone",
    },
    "profile": {
        "profile_id": "integer",
        "account_id": "integer",
        "profile_name": "text",
        "max_age_restriction": "smallint",
    },
    "subscription_plan": {
        "plan_id": "integer",
        "plan_name": "text",
        "monthly_price": "numeric",
        "video_quality": "text",
        "max_streams": "smallint",
    },
    "subscription": {
        "subscription_id": "integer",
        "account_id": "integer",
        "plan_id": "integer",
        "start_date": "date",
        "end_date": "date",
        "status": "text",
    },
    "content_title": {
        "title_id": "integer",
        "title_name": "text",
        "description": "text",
        "content_type": "text",
        "release_year": "smallint",
        "age_restriction": "smallint",
        "movie_duration_seconds": "integer",
    },
    "episode": {
        "episode_id": "integer",
        "series_title_id": "integer",
        "episode_title": "text",
        "season_number": "integer",
        "episode_number": "integer",
        "duration_seconds": "integer",
    },
    "genre": {
        "genre_id": "integer",
        "genre_name": "text",
    },
    "genre_assignment": {
        "title_id": "integer",
        "genre_id": "integer",
    },
    "watchlist_item": {
        "profile_id": "integer",
        "title_id": "integer",
        "date_added": "date",
    },
    "viewing_history": {
        "history_id": "integer",
        "profile_id": "integer",
        "title_id": "integer",
        "episode_id": "integer",
        "progress_seconds": "integer",
        "viewed_at": "timestamp with time zone",
    },
}

NULLABLE = {
    ("subscription", "end_date"),
    ("content_title", "movie_duration_seconds"),
    ("viewing_history", "episode_id"),
}


def columns(db):
    return db.execute(
        """
        SELECT table_name, column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
        """
    ).fetchall()


def test_exactly_ten_tables_and_47_columns(db):
    tables = {
        row[0] for row in db.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            """
        )
    }

    assert tables == set(EXPECTED_COLUMNS)

    rows = columns(db)
    assert len(rows) == 47

    actual = {}
    for table, column, data_type, _ in rows:
        actual.setdefault(table, {})[column] = data_type

    assert actual == EXPECTED_COLUMNS


def test_only_specified_columns_are_nullable(db):
    nullable = {
        (table, column)
        for table, column, _, is_nullable in columns(db)
        if is_nullable == "YES"
    }

    assert nullable == NULLABLE


def test_composite_primary_keys(db):
    rows = db.execute(
        """
        SELECT tc.table_name,
               string_agg(kcu.column_name, ',' ORDER BY kcu.ordinal_position)
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
          ON kcu.constraint_name = tc.constraint_name
         AND kcu.table_name = tc.table_name
        WHERE tc.constraint_type = 'PRIMARY KEY'
          AND tc.table_name IN ('genre_assignment', 'watchlist_item')
        GROUP BY tc.table_name
        """
    ).fetchall()

    assert dict(rows) == {
        "genre_assignment": "title_id,genre_id",
        "watchlist_item": "profile_id,title_id",
    }


def test_composite_episode_foreign_key_is_match_simple(db):
    match_option, delete_rule = db.execute(
        """
        SELECT rc.match_option, rc.delete_rule
        FROM information_schema.referential_constraints rc
        JOIN information_schema.table_constraints tc
          ON tc.constraint_name = rc.constraint_name
        JOIN information_schema.key_column_usage kcu
          ON kcu.constraint_name = tc.constraint_name
        WHERE tc.table_name = 'viewing_history'
          AND kcu.column_name = 'episode_id'
        """
    ).fetchone()

    # PostgreSQL reports MATCH SIMPLE as NONE.
    assert (match_option, delete_rule) == ("NONE", "CASCADE")


@pytest.mark.parametrize("table", sorted(EXPECTED_COLUMNS))
def test_every_table_has_at_least_three_rows(db, table):
    assert scalar(db, f"SELECT count(*) FROM {table}") >= 3


def test_seed_row_counts(db):
    counts = {
        table: scalar(db, f"SELECT count(*) FROM {table}")
        for table in EXPECTED_COLUMNS
    }

    assert counts == {
        "account": 7,
        "profile": 9,
        "subscription_plan": 4,
        "subscription": 9,
        "content_title": 38,
        "episode": 49,
        "genre": 10,
        "genre_assignment": 90,
        "watchlist_item": 17,
        "viewing_history": 41,
    }


def test_demo_passwords_match_argon2id_hashes(db):
    hashes = dict(
        db.execute("SELECT username, password_hash FROM account").fetchall()
    )

    assert all(value.startswith("$argon2id$") for value in hashes.values())

    assert verify_password(hashes["admin_demo"], "AdminDemo#2026")
    assert verify_password(hashes["user_demo"], "UserDemo#2026")
    assert not verify_password(hashes["user_demo"], "AdminDemo#2026")

    for name in ("ece_demo", "mert_demo", "zeynep_demo", "can_demo", "elif_demo"):
        assert verify_password(hashes[name], "ViewerDemo#2026")

    assert len(set(hashes.values())) == len(hashes)


def test_seed_covers_required_cases(db):
    roles = {row[0] for row in db.execute("SELECT DISTINCT role FROM account")}
    assert roles == {"admin", "user"}

    assert scalar(
        db,
        """
        SELECT max(n)
        FROM (
            SELECT count(*) AS n
            FROM profile
            GROUP BY account_id
        ) x
        """
    ) >= 3

    statuses = {
        row[0] for row in db.execute("SELECT DISTINCT status FROM subscription")
    }
    assert statuses == {"active", "cancelled", "expired"}

    types = {
        row[0] for row in db.execute("SELECT DISTINCT content_type FROM content_title")
    }
    assert types == {"movie", "series"}

    assert scalar(
        db,
        """
        SELECT count(*)
        FROM (
            SELECT title_id
            FROM genre_assignment
            GROUP BY title_id
            HAVING count(*) > 1
        ) x
        """
    ) > 0

    # Check for titles without viewing records.
    assert scalar(
        db,
        """
        SELECT count(*)
        FROM content_title t
        WHERE NOT EXISTS (
            SELECT 1 FROM viewing_history v
            WHERE v.title_id = t.title_id
        )
        """
    ) > 0

    # Check for both completed and incomplete viewing records.
    progress = db.execute(
        """
        SELECT v.progress_seconds =
               coalesce(e.duration_seconds, t.movie_duration_seconds)
        FROM viewing_history v
        JOIN content_title t ON t.title_id = v.title_id
        LEFT JOIN episode e ON e.episode_id = v.episode_id
        """
    ).fetchall()

    assert {row[0] for row in progress} == {True, False}

    assert "Şahmaran" in {
        row[0] for row in db.execute("SELECT title_name FROM content_title")
    }


def test_seed_respects_profile_age_restrictions(db):
    violations = scalar(
        db,
        """
        SELECT count(*)
        FROM (
            SELECT profile_id, title_id FROM watchlist_item
            UNION ALL
            SELECT profile_id, title_id FROM viewing_history
        ) x
        JOIN profile p USING (profile_id)
        JOIN content_title t USING (title_id)
        WHERE t.age_restriction > p.max_age_restriction
        """
    )

    assert violations == 0


def test_identity_sequences_continue_after_seed(db):
    statements = {
        "account": """
            INSERT INTO account (username, email, password_hash, role)
            VALUES ('new_user', 'new@example.com', 'x', 'user')
            RETURNING account_id
        """,
        "profile": """
            INSERT INTO profile (account_id, profile_name, max_age_restriction)
            VALUES (7, 'New', 13)
            RETURNING profile_id
        """,
        "subscription_plan": """
            INSERT INTO subscription_plan
                (plan_name, monthly_price, video_quality, max_streams)
            VALUES ('Family', 349.99, 'Ultra HD', 6)
            RETURNING plan_id
        """,
        "subscription": """
            INSERT INTO subscription (account_id, plan_id, start_date, status)
            VALUES (1, 1, '2026-11-01', 'active')
            RETURNING subscription_id
        """,
        "content_title": """
            INSERT INTO content_title
                (title_name, description, content_type, release_year, age_restriction)
            VALUES ('New Series', 'A new series.', 'series', 2026, 13)
            RETURNING title_id
        """,
        "genre": """
            INSERT INTO genre (genre_name)
            VALUES ('Documentary')
            RETURNING genre_id
        """,
        "episode": """
            INSERT INTO episode
                (series_title_id, episode_title, season_number,
                 episode_number, duration_seconds)
            VALUES (9, 'Episode 5', 1, 5, 3000)
            RETURNING episode_id
        """,
        "viewing_history": """
            INSERT INTO viewing_history (profile_id, title_id, progress_seconds)
            VALUES (1, 36, 60)
            RETURNING history_id
        """,
    }

    max_ids = {
        "account": 7,
        "profile": 9,
        "subscription_plan": 4,
        "subscription": 9,
        "content_title": 38,
        "genre": 10,
        "episode": 49,
        "viewing_history": 41,
    }

    for table, statement in statements.items():
        assert scalar(db, statement) == max_ids[table] + 1, table


def test_default_isolation_is_read_committed(db):
    # Required by the concurrency checks in the database triggers.
    assert scalar(db, "SHOW default_transaction_isolation") == "read committed"
    assert scalar(db, "SHOW transaction_isolation") == "read committed"


def test_turkish_characters_are_stored_as_utf8(db):
    assert scalar(db, "SELECT current_setting('server_encoding')") == "UTF8"

    assert scalar(
        db,
        "SELECT title_name FROM content_title WHERE title_id = 8"
    ) == "İstanbul İçin Son Çağrı"
