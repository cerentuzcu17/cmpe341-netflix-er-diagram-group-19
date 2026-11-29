
import secrets
import uuid

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app import database
from tests.conftest import ADMIN_URL


# Create a temporary database user with a special-character password.
@pytest.fixture
def role(database_url):
    name = f"pw_test_{uuid.uuid4().hex[:8]}"
    password = f"p@ss/w#rd%40:?&= {secrets.token_urlsafe(8)}"

    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(
            sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(name), sql.Literal(password)
            )
        )

    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute(
            sql.SQL("GRANT SELECT ON content_title TO {}").format(
                sql.Identifier(name)
            )
        )

    yield name, password

    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute(
            sql.SQL("DROP OWNED BY {}").format(sql.Identifier(name))
        )

    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(
            sql.SQL("DROP ROLE {}").format(sql.Identifier(name))
        )


# Remove credentials from the connection string.
def server_only(database_url: str) -> str:
    params = conninfo_to_dict(database_url)
    params.pop("user", None)
    params.pop("password", None)
    return make_conninfo(**params)


def test_app_connects_with_special_characters_in_the_password(
    role, database_url, monkeypatch
):
    name, password = role

    monkeypatch.setattr(database, "DATABASE_URL", server_only(database_url))
    monkeypatch.setenv("PGUSER", name)
    monkeypatch.setenv("PGPASSWORD", password)

    row = database.fetch_one(
        """
        SELECT current_user AS who,
               (SELECT count(*) FROM content_title) AS titles
        """
    )

    assert row == {"who": name, "titles": 38}


def test_wrong_password_is_rejected(role, database_url, monkeypatch):
    name, password = role

    monkeypatch.setattr(database, "DATABASE_URL", server_only(database_url))
    monkeypatch.setenv("PGUSER", name)
    monkeypatch.setenv("PGPASSWORD", password + "x")

    try:
        database.connect().close()
    except database.DatabaseUnavailable:
        return
    else:
        pytest.skip("Server does not require password authentication")
